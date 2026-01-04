"""
文档分块服务
支持多种分块策略：固定长度、语义分块、滑动窗口等
"""
from typing import List, Dict, Optional
from dataclasses import dataclass
from loguru import logger

# Langchain文本分割器
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    CharacterTextSplitter,
    MarkdownTextSplitter,
)

# 中文分词
import jieba


@dataclass
class ChunkConfig:
    """分块配置"""
    chunk_size: int = 512  # 分块大小（字符数）
    chunk_overlap: int = 50  # 重叠大小
    separators: Optional[List[str]] = None  # 分隔符列表
    length_function: callable = len  # 长度计算函数
    is_chinese: bool = True  # 是否为中文文档


@dataclass
class DocumentChunk:
    """文档分块"""
    content: str  # 分块内容
    index: int  # 分块索引（从0开始）
    metadata: Dict  # 元数据
    char_count: int  # 字符数
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'content': self.content,
            'index': self.index,
            'metadata': self.metadata,
            'char_count': self.char_count
        }


class DocumentChunker:
    """文档分块器"""
    
    # 默认中文分隔符（按优先级）
    CHINESE_SEPARATORS = [
        "\n\n",  # 双换行（段落）
        "\n",    # 单换行
        "。",    # 句号
        "！",    # 感叹号
        "？",    # 问号
        "；",    # 分号
        "，",    # 逗号
        " ",     # 空格
        ""       # 最后的fallback
    ]
    
    # 默认英文分隔符
    ENGLISH_SEPARATORS = [
        "\n\n",
        "\n",
        ".",
        "!",
        "?",
        ";",
        ",",
        " ",
        ""
    ]
    
    def __init__(self, config: Optional[ChunkConfig] = None):
        """
        初始化分块器
        
        Args:
            config: 分块配置
        """
        self.config = config or ChunkConfig()
        
        # 如果没有指定分隔符，使用默认的
        if self.config.separators is None:
            self.config.separators = (
                self.CHINESE_SEPARATORS if self.config.is_chinese 
                else self.ENGLISH_SEPARATORS
            )
    
    def chunk_text(
        self, 
        text: str,
        metadata: Optional[Dict] = None,
        strategy: str = "recursive"
    ) -> List[DocumentChunk]:
        """
        分块文本
        
        Args:
            text: 待分块的文本
            metadata: 文档元数据
            strategy: 分块策略
                - "recursive": 递归分块（推荐）
                - "character": 字符分块
                - "markdown": Markdown分块
                - "semantic": 语义分块（基于句子）
            
        Returns:
            文档分块列表
        """
        if not text or not text.strip():
            logger.warning("文本为空，跳过分块")
            return []
        
        metadata = metadata or {}
        
        try:
            # 选择分块策略
            if strategy == "recursive":
                chunks = self._chunk_recursive(text)
            elif strategy == "character":
                chunks = self._chunk_character(text)
            elif strategy == "markdown":
                chunks = self._chunk_markdown(text)
            elif strategy == "semantic":
                chunks = self._chunk_semantic(text)
            else:
                logger.warning(f"未知的分块策略: {strategy}，使用recursive")
                chunks = self._chunk_recursive(text)
            
            # 构建DocumentChunk对象
            result = []
            for idx, chunk_text in enumerate(chunks):
                chunk_metadata = metadata.copy()
                chunk_metadata.update({
                    'chunk_index': idx,
                    'chunk_strategy': strategy,
                    'chunk_size': self.config.chunk_size,
                    'chunk_overlap': self.config.chunk_overlap
                })
                
                result.append(DocumentChunk(
                    content=chunk_text,
                    index=idx,
                    metadata=chunk_metadata,
                    char_count=len(chunk_text)
                ))
            
            logger.info(f"文本分块完成: 策略={strategy}, 分块数={len(result)}")
            return result
            
        except Exception as e:
            logger.error(f"文本分块失败: {str(e)}")
            raise
    
    def _chunk_recursive(self, text: str) -> List[str]:
        """
        递归分块（推荐方法）
        递归地尝试使用不同的分隔符进行分割
        """
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            length_function=self.config.length_function,
            separators=self.config.separators,
            keep_separator=True
        )
        
        chunks = splitter.split_text(text)
        return chunks
    
    def _chunk_character(self, text: str) -> List[str]:
        """
        字符分块
        按字符数固定分割
        """
        splitter = CharacterTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            length_function=self.config.length_function,
            separator="\n\n"
        )
        
        chunks = splitter.split_text(text)
        return chunks
    
    def _chunk_markdown(self, text: str) -> List[str]:
        """
        Markdown分块
        保留Markdown结构
        """
        splitter = MarkdownTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            length_function=self.config.length_function
        )
        
        chunks = splitter.split_text(text)
        return chunks
    
    def _chunk_semantic(self, text: str) -> List[str]:
        """
        语义分块
        基于句子边界进行分块
        """
        # 使用jieba分句（中文）或简单的句子分割（英文）
        if self.config.is_chinese:
            # 中文句子分割
            sentences = self._split_chinese_sentences(text)
        else:
            # 英文句子分割
            sentences = self._split_english_sentences(text)
        
        # 将句子组合成符合大小要求的分块
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            
            # 如果单个句子就超过chunk_size，单独成块
            if sentence_length > self.config.chunk_size:
                if current_chunk:
                    chunks.append(''.join(current_chunk))
                    current_chunk = []
                    current_length = 0
                chunks.append(sentence)
                continue
            
            # 如果加上这个句子会超过大小限制
            if current_length + sentence_length > self.config.chunk_size:
                chunks.append(''.join(current_chunk))
                # 保留overlap
                overlap_text = ''.join(current_chunk[-2:])  # 保留最后2个句子
                current_chunk = [overlap_text, sentence] if len(overlap_text) < self.config.chunk_overlap else [sentence]
                current_length = len(''.join(current_chunk))
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        # 添加最后一个分块
        if current_chunk:
            chunks.append(''.join(current_chunk))
        
        return chunks
    
    def _split_chinese_sentences(self, text: str) -> List[str]:
        """
        中文句子分割
        基于标点符号
        """
        # 中文句子结束符
        end_marks = ['。', '！', '？', '；', '\n']
        
        sentences = []
        current_sentence = []
        
        for char in text:
            current_sentence.append(char)
            if char in end_marks:
                sentence = ''.join(current_sentence).strip()
                if sentence:
                    sentences.append(sentence)
                current_sentence = []
        
        # 添加最后一个句子
        if current_sentence:
            sentence = ''.join(current_sentence).strip()
            if sentence:
                sentences.append(sentence)
        
        return sentences
    
    def _split_english_sentences(self, text: str) -> List[str]:
        """
        英文句子分割
        简单的基于标点符号的分割
        """
        import re
        # 简单的句子分割正则
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def chunk_document(
        self,
        text: str,
        metadata: Dict,
        auto_detect_strategy: bool = True
    ) -> List[DocumentChunk]:
        """
        智能分块文档
        根据文档类型自动选择最佳策略
        
        Args:
            text: 文档文本
            metadata: 文档元数据
            auto_detect_strategy: 是否自动检测最佳策略
            
        Returns:
            文档分块列表
        """
        if auto_detect_strategy:
            # 根据文档类型选择策略
            file_type = metadata.get('file_type', 'text')
            
            if file_type == 'markdown' or metadata.get('has_markdown', False):
                strategy = 'markdown'
            elif file_type == 'pdf' and metadata.get('page_count', 0) > 1:
                # PDF多页文档用递归策略
                strategy = 'recursive'
            else:
                # 默认使用递归策略
                strategy = 'recursive'
            
            logger.info(f"自动选择分块策略: {strategy} (文档类型: {file_type})")
        else:
            strategy = 'recursive'
        
        return self.chunk_text(text, metadata, strategy)


class DocumentChunkerFactory:
    """文档分块器工厂"""
    
    _default_instance: Optional[DocumentChunker] = None
    
    @classmethod
    def get_chunker(cls, config: Optional[ChunkConfig] = None) -> DocumentChunker:
        """
        获取文档分块器
        
        Args:
            config: 分块配置，如果为None则使用默认配置
            
        Returns:
            文档分块器实例
        """
        if config is None:
            if cls._default_instance is None:
                cls._default_instance = DocumentChunker()
            return cls._default_instance
        else:
            # 自定义配置，创建新实例
            return DocumentChunker(config)


# 全局分块器实例
document_chunker = DocumentChunkerFactory.get_chunker()
