"""
BM25召回服务单元测试
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from app.services.recall.bm25_recall import (
    BM25RecallService,
    BM25RecallResult,
    bm25_recall_service
)


@pytest.fixture
async def mock_db():
    """Mock数据库Session"""
    session = AsyncMock()
    
    # Mock查询结果
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [
        Mock(
            document_id=1,
            chunk_index=0,
            content='这是一个关于Python编程的文档',
            metadata={}
        ),
        Mock(
            document_id=1,
            chunk_index=1,
            content='Python是一种流行的编程语言',
            metadata={}
        ),
        Mock(
            document_id=2,
            chunk_index=0,
            content='机器学习和深度学习很重要',
            metadata={}
        )
    ]
    session.execute.return_value = mock_result
    
    yield session


class TestBM25RecallService:
    """BM25召回服务测试"""
    
    @pytest.mark.asyncio
    async def test_build_index(self, mock_db):
        """测试索引构建"""
        service = BM25RecallService()
        
        await service.build_index(mock_db)
        
        # 验证数据库被查询
        mock_db.execute.assert_called_once()
        
        # 验证索引已构建
        stats = service.get_index_stats()
        assert stats['is_indexed'] is True
        assert stats['total_chunks'] == 3
    
    @pytest.mark.asyncio
    async def test_build_index_with_document_ids(self, mock_db):
        """测试指定文档ID构建索引"""
        service = BM25RecallService()
        
        await service.build_index(mock_db, document_ids=[1, 2])
        
        # 验证查询包含文档ID过滤
        call_args = mock_db.execute.call_args
        assert call_args is not None
    
    @pytest.mark.asyncio
    async def test_recall_basic(self, mock_db):
        """测试基础召回功能"""
        service = BM25RecallService()
        
        # 先构建索引
        await service.build_index(mock_db)
        
        # 执行召回
        results = await service.recall(
            query="Python编程",
            db=mock_db,
            top_k=10
        )
        
        assert len(results) > 0
        assert isinstance(results[0], BM25RecallResult)
        assert results[0].document_id in [1, 2]
        assert results[0].score > 0
    
    @pytest.mark.asyncio
    async def test_recall_with_top_k(self, mock_db):
        """测试Top-K控制"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="Python编程",
            db=mock_db,
            top_k=2
        )
        
        assert len(results) <= 2
    
    @pytest.mark.asyncio
    async def test_recall_with_min_score(self, mock_db):
        """测试最小分数阈值"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10,
            min_score=0.5
        )
        
        # 所有结果分数应该 >= min_score
        for result in results:
            assert result.score >= 0.5
    
    @pytest.mark.asyncio
    async def test_recall_chinese_tokenization(self, mock_db):
        """测试中文分词"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        # 使用中文查询
        results = await service.recall(
            query="编程语言",
            db=mock_db,
            top_k=10
        )
        
        assert len(results) > 0
    
    @pytest.mark.asyncio
    async def test_recall_empty_query(self, mock_db):
        """测试空查询"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="",
            db=mock_db,
            top_k=10
        )
        
        # 空查询应该返回空结果
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_recall_no_index(self, mock_db):
        """测试未构建索引时召回"""
        service = BM25RecallService()
        
        # 未构建索引应该先自动构建
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10
        )
        
        # 应该能正常返回结果（自动构建索引）
        assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_recall_with_document_filter(self, mock_db):
        """测试文档ID过滤"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10,
            document_ids=[1]
        )
        
        # 所有结果应该来自指定文档
        for result in results:
            assert result.document_id == 1
    
    @pytest.mark.asyncio
    async def test_batch_recall(self, mock_db):
        """测试批量召回"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        queries = ["Python", "机器学习", "编程"]
        results_list = await service.batch_recall(
            queries=queries,
            db=mock_db,
            top_k=5
        )
        
        assert len(results_list) == 3
        for results in results_list:
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_batch_recall_empty_queries(self, mock_db):
        """测试空查询列表"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results_list = await service.batch_recall(
            queries=[],
            db=mock_db,
            top_k=5
        )
        
        assert len(results_list) == 0
    
    @pytest.mark.asyncio
    async def test_get_index_stats_no_index(self):
        """测试获取未构建索引的统计"""
        service = BM25RecallService()
        
        stats = service.get_index_stats()
        
        assert stats['is_indexed'] is False
        assert stats['total_chunks'] == 0
    
    @pytest.mark.asyncio
    async def test_get_index_stats_with_index(self, mock_db):
        """测试获取索引统计"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        stats = service.get_index_stats()
        
        assert stats['is_indexed'] is True
        assert stats['total_chunks'] > 0
        assert 'index_type' in stats
        assert 'tokenizer' in stats
    
    @pytest.mark.asyncio
    async def test_clear_index(self, mock_db):
        """测试清空索引"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        # 清空索引
        service.clear_index()
        
        stats = service.get_index_stats()
        assert stats['is_indexed'] is False
        assert stats['total_chunks'] == 0
    
    @pytest.mark.asyncio
    async def test_rebuild_index(self, mock_db):
        """测试重建索引"""
        service = BM25RecallService()
        
        # 第一次构建
        await service.build_index(mock_db)
        stats1 = service.get_index_stats()
        
        # 重建索引
        await service.build_index(mock_db)
        stats2 = service.get_index_stats()
        
        # 重建后索引应该存在
        assert stats2['is_indexed'] is True
    
    @pytest.mark.asyncio
    async def test_recall_score_ordering(self, mock_db):
        """测试结果按分数排序"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="Python编程",
            db=mock_db,
            top_k=10
        )
        
        # 验证分数降序排列
        if len(results) > 1:
            for i in range(len(results) - 1):
                assert results[i].score >= results[i + 1].score
    
    @pytest.mark.asyncio
    async def test_recall_result_structure(self, mock_db):
        """测试结果结构完整性"""
        service = BM25RecallService()
        await service.build_index(mock_db)
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10
        )
        
        for result in results:
            assert hasattr(result, 'document_id')
            assert hasattr(result, 'chunk_index')
            assert hasattr(result, 'content')
            assert hasattr(result, 'score')
            assert hasattr(result, 'metadata')
            assert isinstance(result.document_id, int)
            assert isinstance(result.chunk_index, int)
            assert isinstance(result.content, str)
            assert isinstance(result.score, (int, float))
            assert isinstance(result.metadata, dict)
    
    @pytest.mark.asyncio
    async def test_global_service_instance(self):
        """测试全局服务实例"""
        assert bm25_recall_service is not None
        assert isinstance(bm25_recall_service, BM25RecallService)
    
    def test_bm25_recall_result_to_dict(self):
        """测试结果转字典"""
        result = BM25RecallResult(
            document_id=1,
            chunk_index=0,
            content="测试内容",
            score=2.5,
            metadata={'key': 'value'}
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['document_id'] == 1
        assert result_dict['chunk_index'] == 0
        assert result_dict['content'] == "测试内容"
        assert result_dict['score'] == 2.5
        assert result_dict['metadata'] == {'key': 'value'}
