"""
文档解析器单元测试
"""
import pytest
from app.services.document.parser import DocumentParser, document_parser


class TestDocumentParser:
    """文档解析器测试"""
    
    @pytest.fixture
    def parser(self):
        """获取解析器实例"""
        return DocumentParser()
    
    def test_detect_file_type_pdf(self, parser):
        """测试PDF文件类型检测"""
        assert parser.detect_file_type("test.pdf") == "pdf"
        assert parser.detect_file_type("document.PDF") == "pdf"
    
    def test_detect_file_type_word(self, parser):
        """测试Word文件类型检测"""
        assert parser.detect_file_type("test.docx") == "word"
        assert parser.detect_file_type("document.doc") == "word"
    
    def test_detect_file_type_text(self, parser):
        """测试文本文件类型检测"""
        assert parser.detect_file_type("test.txt") == "text"
    
    def test_detect_file_type_markdown(self, parser):
        """测试Markdown文件类型检测"""
        assert parser.detect_file_type("test.md") == "markdown"
        assert parser.detect_file_type("README.markdown") == "markdown"
    
    def test_detect_unsupported_file_type(self, parser):
        """测试不支持的文件类型"""
        with pytest.raises(ValueError):
            parser.detect_file_type("test.xyz")
    
    @pytest.mark.asyncio
    async def test_parse_text_utf8(self, parser):
        """测试解析UTF-8文本"""
        content = "这是一个测试文档\n包含中文内容".encode('utf-8')
        result = await parser.parse(content, "test.txt")
        
        assert result['text'] == "这是一个测试文档\n包含中文内容"
        assert result['metadata']['file_type'] == "text"
        assert result['metadata']['encoding'] == 'utf-8'
        assert result['char_count'] == len("这是一个测试文档\n包含中文内容")
    
    @pytest.mark.asyncio
    async def test_parse_text_gbk(self, parser):
        """测试解析GBK编码文本"""
        content = "这是GBK编码的文本".encode('gbk')
        result = await parser.parse(content, "test.txt")
        
        assert "这是GBK编码的文本" in result['text']
        assert result['metadata']['file_type'] == "text"
    
    @pytest.mark.asyncio
    async def test_parse_markdown(self, parser):
        """测试解析Markdown"""
        md_content = """# 标题1
## 标题2

这是一段文字。

- 列表项1
- 列表项2

```python
print("hello")
```

[链接](https://example.com)
""".encode('utf-8')
        
        result = await parser.parse(md_content, "test.md", extract_plain_text=True)
        
        assert result['metadata']['file_type'] == "markdown"
        assert result['metadata']['has_markdown'] == True
        assert result['metadata']['heading_count'] >= 2
        assert 'original_markdown' in result
    
    @pytest.mark.asyncio
    async def test_parse_empty_file(self, parser):
        """测试解析空文件"""
        content = b""
        result = await parser.parse(content, "empty.txt")
        
        assert result['text'] == ""
        assert result['char_count'] == 0
    
    def test_singleton_parser(self):
        """测试单例模式"""
        parser1 = document_parser
        parser2 = document_parser
        assert parser1 is parser2


@pytest.mark.asyncio
class TestDocumentParserIntegration:
    """文档解析器集成测试"""
    
    async def test_parse_multiple_formats(self):
        """测试解析多种格式"""
        parser = DocumentParser()
        
        # 测试文本
        text_content = "测试内容".encode('utf-8')
        text_result = await parser.parse(text_content, "test.txt")
        assert text_result['text'] == "测试内容"
        
        # 测试Markdown
        md_content = "# 标题\n内容".encode('utf-8')
        md_result = await parser.parse(md_content, "test.md")
        assert '标题' in md_result['text']
