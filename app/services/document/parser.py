"""
文档解析服务
支持多种文档格式：PDF、Word、TXT、Markdown等
"""
import io
import os
from typing import Dict, Optional, List
from pathlib import Path
import chardet
from loguru import logger

# PDF解析
import pypdf
import pdfplumber

# Word解析
from docx import Document as DocxDocument

# Markdown解析
import markdown
from bs4 import BeautifulSoup


class DocumentParser:
    """文档解析器基类"""
    
    SUPPORTED_FORMATS = {
        'pdf': ['pdf'],
        'word': ['doc', 'docx'],
        'text': ['txt', 'md', 'markdown'],
        'markdown': ['md', 'markdown']
    }
    
    def __init__(self):
        self.parsers = {
            'pdf': self._parse_pdf,
            'word': self._parse_word,
            'text': self._parse_text,
            'markdown': self._parse_markdown
        }
    
    def detect_file_type(self, filename: str) -> str:
        """
        检测文件类型
        
        Args:
            filename: 文件名
            
        Returns:
            文件类型
        """
        ext = Path(filename).suffix.lower().lstrip('.')
        
        for file_type, extensions in self.SUPPORTED_FORMATS.items():
            if ext in extensions:
                return file_type
        
        raise ValueError(f"不支持的文件类型: {ext}")
    
    async def parse(
        self, 
        file_content: bytes, 
        filename: str,
        **kwargs
    ) -> Dict[str, any]:
        """
        解析文档
        
        Args:
            file_content: 文件内容（字节）
            filename: 文件名
            **kwargs: 额外参数
            
        Returns:
            解析结果字典
            {
                'text': str,              # 提取的文本
                'metadata': dict,         # 元数据
                'page_count': int,        # 页数（如果适用）
                'char_count': int,        # 字符数
                'structure': list         # 结构信息（可选）
            }
        """
        try:
            file_type = self.detect_file_type(filename)
            parser_func = self.parsers.get(file_type)
            
            if not parser_func:
                raise ValueError(f"未找到对应的解析器: {file_type}")
            
            logger.info(f"开始解析文档: {filename}, 类型: {file_type}")
            result = await parser_func(file_content, filename, **kwargs)
            
            # 添加基本元数据
            result['metadata']['file_type'] = file_type
            result['metadata']['filename'] = filename
            result['char_count'] = len(result['text'])
            
            logger.info(f"文档解析完成: {filename}, 字符数: {result['char_count']}")
            return result
            
        except Exception as e:
            logger.error(f"文档解析失败: {filename}, 错误: {str(e)}")
            raise
    
    async def _parse_pdf(
        self, 
        file_content: bytes, 
        filename: str,
        use_pdfplumber: bool = True,
        **kwargs
    ) -> Dict:
        """
        解析PDF文档
        
        Args:
            file_content: PDF文件内容
            filename: 文件名
            use_pdfplumber: 是否使用pdfplumber（更准确但较慢）
            
        Returns:
            解析结果
        """
        try:
            if use_pdfplumber:
                # 使用pdfplumber（推荐，更准确）
                return await self._parse_pdf_with_pdfplumber(file_content, filename)
            else:
                # 使用pypdf（更快但可能不准确）
                return await self._parse_pdf_with_pypdf(file_content, filename)
        except Exception as e:
            logger.warning(f"pdfplumber解析失败，尝试pypdf: {str(e)}")
            # 降级到pypdf
            return await self._parse_pdf_with_pypdf(file_content, filename)
    
    async def _parse_pdf_with_pdfplumber(
        self, 
        file_content: bytes, 
        filename: str
    ) -> Dict:
        """使用pdfplumber解析PDF"""
        text_parts = []
        metadata = {}
        
        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            page_count = len(pdf.pages)
            metadata['page_count'] = page_count
            
            for i, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)
                
                logger.debug(f"处理PDF页面 {i}/{page_count}")
            
            # 提取PDF元数据
            if pdf.metadata:
                metadata.update({
                    'title': pdf.metadata.get('Title', ''),
                    'author': pdf.metadata.get('Author', ''),
                    'subject': pdf.metadata.get('Subject', ''),
                    'creator': pdf.metadata.get('Creator', ''),
                })
        
        text = '\n\n'.join(text_parts)
        
        return {
            'text': text,
            'metadata': metadata,
            'page_count': page_count
        }
    
    async def _parse_pdf_with_pypdf(
        self, 
        file_content: bytes, 
        filename: str
    ) -> Dict:
        """使用pypdf解析PDF（备用方案）"""
        text_parts = []
        metadata = {}
        
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_content))
        page_count = len(pdf_reader.pages)
        metadata['page_count'] = page_count
        
        for i, page in enumerate(pdf_reader.pages, 1):
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text)
            
            logger.debug(f"处理PDF页面 {i}/{page_count}")
        
        # 提取PDF元数据
        if pdf_reader.metadata:
            metadata.update({
                'title': pdf_reader.metadata.get('/Title', ''),
                'author': pdf_reader.metadata.get('/Author', ''),
                'subject': pdf_reader.metadata.get('/Subject', ''),
                'creator': pdf_reader.metadata.get('/Creator', ''),
            })
        
        text = '\n\n'.join(text_parts)
        
        return {
            'text': text,
            'metadata': metadata,
            'page_count': page_count
        }
    
    async def _parse_word(
        self, 
        file_content: bytes, 
        filename: str,
        **kwargs
    ) -> Dict:
        """
        解析Word文档
        
        Args:
            file_content: Word文件内容
            filename: 文件名
            
        Returns:
            解析结果
        """
        text_parts = []
        metadata = {}
        
        doc = DocxDocument(io.BytesIO(file_content))
        
        # 提取段落文本
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        # 提取表格文本
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join(cell.text for cell in row.cells)
                if row_text.strip():
                    text_parts.append(row_text)
        
        # 提取元数据
        core_properties = doc.core_properties
        metadata.update({
            'title': core_properties.title or '',
            'author': core_properties.author or '',
            'subject': core_properties.subject or '',
            'created': str(core_properties.created) if core_properties.created else '',
            'modified': str(core_properties.modified) if core_properties.modified else '',
            'paragraph_count': len(doc.paragraphs),
            'table_count': len(doc.tables)
        })
        
        text = '\n\n'.join(text_parts)
        
        return {
            'text': text,
            'metadata': metadata,
            'page_count': 1  # Word没有明确的页数概念
        }
    
    async def _parse_text(
        self, 
        file_content: bytes, 
        filename: str,
        **kwargs
    ) -> Dict:
        """
        解析纯文本文档
        
        Args:
            file_content: 文本文件内容
            filename: 文件名
            
        Returns:
            解析结果
        """
        # 自动检测编码
        detected = chardet.detect(file_content)
        encoding = detected['encoding'] or 'utf-8'
        confidence = detected['confidence']
        
        logger.debug(f"检测到编码: {encoding}, 置信度: {confidence}")
        
        try:
            text = file_content.decode(encoding)
        except UnicodeDecodeError:
            # 尝试常见编码
            for enc in ['utf-8', 'gbk', 'gb2312', 'latin1']:
                try:
                    text = file_content.decode(enc)
                    encoding = enc
                    logger.info(f"使用备用编码: {enc}")
                    break
                except UnicodeDecodeError:
                    continue
            else:
                # 最后尝试忽略错误
                text = file_content.decode('utf-8', errors='ignore')
                logger.warning("使用UTF-8解码并忽略错误")
        
        metadata = {
            'encoding': encoding,
            'encoding_confidence': confidence,
            'line_count': text.count('\n') + 1
        }
        
        return {
            'text': text,
            'metadata': metadata,
            'page_count': 1
        }
    
    async def _parse_markdown(
        self, 
        file_content: bytes, 
        filename: str,
        extract_plain_text: bool = True,
        **kwargs
    ) -> Dict:
        """
        解析Markdown文档
        
        Args:
            file_content: Markdown文件内容
            filename: 文件名
            extract_plain_text: 是否提取纯文本（去除Markdown标记）
            
        Returns:
            解析结果
        """
        # 先按文本解析获取原始内容
        text_result = await self._parse_text(file_content, filename)
        md_text = text_result['text']
        
        if extract_plain_text:
            # 转换为HTML
            html = markdown.markdown(md_text, extensions=['extra', 'codehilite'])
            
            # 从HTML提取纯文本
            soup = BeautifulSoup(html, 'html.parser')
            plain_text = soup.get_text(separator='\n', strip=True)
            
            # 统计Markdown结构
            heading_count = len(soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']))
            code_block_count = md_text.count('```')
            link_count = len(soup.find_all('a'))
            
            metadata = text_result['metadata']
            metadata.update({
                'heading_count': heading_count,
                'code_block_count': code_block_count // 2,  # 每个代码块有开始和结束
                'link_count': link_count,
                'has_markdown': True
            })
            
            return {
                'text': plain_text,
                'metadata': metadata,
                'page_count': 1,
                'original_markdown': md_text  # 保留原始Markdown
            }
        else:
            # 保留Markdown格式
            return {
                'text': md_text,
                'metadata': text_result['metadata'],
                'page_count': 1
            }


class DocumentParserFactory:
    """文档解析器工厂"""
    
    _instance: Optional[DocumentParser] = None
    
    @classmethod
    def get_parser(cls) -> DocumentParser:
        """获取文档解析器单例"""
        if cls._instance is None:
            cls._instance = DocumentParser()
        return cls._instance


# 全局解析器实例
document_parser = DocumentParserFactory.get_parser()
