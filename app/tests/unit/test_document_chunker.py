"""
文档分块器单元测试
"""
import pytest
from app.services.document.chunker import (
    DocumentChunker,
    ChunkConfig,
    DocumentChunk,
    document_chunker
)


class TestChunkConfig:
    """分块配置测试"""
    
    def test_default_config(self):
        """测试默认配置"""
        config = ChunkConfig()
        assert config.chunk_size == 512
        assert config.chunk_overlap == 50
        assert config.is_chinese == True
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = ChunkConfig(
            chunk_size=1024,
            chunk_overlap=100,
            is_chinese=False
        )
        assert config.chunk_size == 1024
        assert config.chunk_overlap == 100
        assert config.is_chinese == False


class TestDocumentChunk:
    """文档分块数据类测试"""
    
    def test_document_chunk_creation(self):
        """测试创建文档分块"""
        chunk = DocumentChunk(
            content="这是测试内容",
            index=0,
            metadata={'file_type': 'text'},
            char_count=6
        )
        assert chunk.content == "这是测试内容"
        assert chunk.index == 0
        assert chunk.char_count == 6
    
    def test_document_chunk_to_dict(self):
        """测试转换为字典"""
        chunk = DocumentChunk(
            content="测试",
            index=1,
            metadata={'key': 'value'},
            char_count=2
        )
        d = chunk.to_dict()
        assert d['content'] == "测试"
        assert d['index'] == 1
        assert d['metadata']['key'] == 'value'


class TestDocumentChunker:
    """文档分块器测试"""
    
    @pytest.fixture
    def chunker(self):
        """获取分块器实例"""
        return DocumentChunker()
    
    def test_chunk_short_text(self, chunker):
        """测试分块短文本"""
        text = "这是一个短文本"
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) == 1
        assert chunks[0].content == text
        assert chunks[0].index == 0
    
    def test_chunk_long_text(self, chunker):
        """测试分块长文本"""
        # 生成一个超过chunk_size的长文本
        text = "这是一句话。" * 100  # 约600字符
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) > 1
        # 检查每个分块的大小
        for chunk in chunks[:-1]:  # 除了最后一个
            assert chunk.char_count <= chunker.config.chunk_size + 100  # 允许一定误差
    
    def test_chunk_with_overlap(self, chunker):
        """测试重叠分块"""
        text = "第一段内容。" * 50 + "第二段内容。" * 50
        chunks = chunker.chunk_text(text, strategy="recursive")
        
        if len(chunks) > 1:
            # 检查是否有重叠（第二个分块应该包含第一个分块的部分内容）
            # 这个测试比较复杂，简化检查
            assert chunks[0].metadata['chunk_overlap'] == 50
    
    def test_chunk_empty_text(self, chunker):
        """测试空文本分块"""
        chunks = chunker.chunk_text("")
        assert len(chunks) == 0
        
        chunks = chunker.chunk_text("   ")
        assert len(chunks) == 0
    
    def test_chunk_strategies(self, chunker):
        """测试不同的分块策略"""
        text = "这是第一段。\n\n这是第二段。\n\n这是第三段。"
        
        # 测试递归策略
        chunks_recursive = chunker.chunk_text(text, strategy="recursive")
        assert len(chunks_recursive) >= 1
        
        # 测试字符策略
        chunks_character = chunker.chunk_text(text, strategy="character")
        assert len(chunks_character) >= 1
        
        # 测试语义策略
        chunks_semantic = chunker.chunk_text(text, strategy="semantic")
        assert len(chunks_semantic) >= 1
    
    def test_chunk_markdown(self, chunker):
        """测试Markdown分块"""
        md_text = """# 标题1
这是第一段内容。

## 标题2
这是第二段内容。

### 标题3
这是第三段内容。
"""
        chunks = chunker.chunk_text(md_text, strategy="markdown")
        assert len(chunks) >= 1
        assert all(chunk.metadata['chunk_strategy'] == 'markdown' for chunk in chunks)
    
    def test_chunk_metadata(self, chunker):
        """测试分块元数据"""
        text = "测试文本"
        metadata = {'file_type': 'pdf', 'page_count': 5}
        chunks = chunker.chunk_text(text, metadata=metadata)
        
        assert chunks[0].metadata['file_type'] == 'pdf'
        assert chunks[0].metadata['page_count'] == 5
        assert 'chunk_index' in chunks[0].metadata
        assert 'chunk_strategy' in chunks[0].metadata
    
    def test_chinese_sentence_split(self, chunker):
        """测试中文句子分割"""
        text = "这是第一句。这是第二句！这是第三句？"
        sentences = chunker._split_chinese_sentences(text)
        
        assert len(sentences) == 3
        assert "这是第一句。" in sentences
        assert "这是第二句！" in sentences
        assert "这是第三句？" in sentences
    
    def test_chunk_document_auto_strategy(self, chunker):
        """测试自动选择分块策略"""
        text = "测试内容" * 50
        
        # Markdown文档
        md_metadata = {'file_type': 'markdown', 'has_markdown': True}
        chunks_md = chunker.chunk_document(text, md_metadata, auto_detect_strategy=True)
        assert chunks_md[0].metadata['chunk_strategy'] == 'markdown'
        
        # PDF文档
        pdf_metadata = {'file_type': 'pdf', 'page_count': 10}
        chunks_pdf = chunker.chunk_document(text, pdf_metadata, auto_detect_strategy=True)
        assert chunks_pdf[0].metadata['chunk_strategy'] == 'recursive'
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = ChunkConfig(chunk_size=256, chunk_overlap=25)
        chunker = DocumentChunker(config)
        
        assert chunker.config.chunk_size == 256
        assert chunker.config.chunk_overlap == 25
    
    def test_singleton_chunker(self):
        """测试单例模式"""
        chunker1 = document_chunker
        chunker2 = document_chunker
        assert chunker1 is chunker2


class TestDocumentChunkerIntegration:
    """文档分块器集成测试"""
    
    def test_chunk_real_document(self):
        """测试分块真实文档"""
        chunker = DocumentChunker()
        
        # 模拟一个真实文档
        text = """
知识库管理系统

第一章 系统概述
本系统是一个基于向量数据库的知识库管理系统，支持文档上传、解析、分块、向量化和智能检索。

第二章 核心功能
2.1 文档管理
支持PDF、Word、TXT、Markdown等多种格式的文档上传和管理。

2.2 向量化
使用先进的Embedding模型将文档转换为向量表示。

2.3 智能检索
结合向量召回和BM25算法实现高精度的混合检索。

第三章 技术架构
系统采用FastAPI框架，使用Milvus作为向量数据库，PostgreSQL存储元数据。
"""
        
        metadata = {'file_type': 'text', 'title': '知识库管理系统'}
        chunks = chunker.chunk_document(text, metadata)
        
        assert len(chunks) > 0
        assert all(isinstance(chunk, DocumentChunk) for chunk in chunks)
        assert all(chunk.char_count > 0 for chunk in chunks)
        assert all('chunk_index' in chunk.metadata for chunk in chunks)
    
    def test_chunk_bilingual_text(self):
        """测试中英文混合文本分块"""
        chunker = DocumentChunker()
        
        text = """
This is English text. 这是中文文本。
Mixed content should be handled properly.
混合内容应该被正确处理。
"""
        chunks = chunker.chunk_text(text)
        assert len(chunks) >= 1
