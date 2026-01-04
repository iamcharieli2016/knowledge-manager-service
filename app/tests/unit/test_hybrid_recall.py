"""
混合召回服务单元测试
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.services.recall.hybrid_recall import (
    HybridRecallService,
    HybridRecallResult,
    hybrid_recall_service
)
from app.services.recall.vector_recall import VectorRecallResult
from app.services.recall.bm25_recall import BM25RecallResult


@pytest.fixture
def mock_vector_recall():
    """Mock向量召回服务"""
    with patch('app.services.recall.hybrid_recall.vector_recall_service') as mock:
        mock.recall = AsyncMock(return_value=[
            VectorRecallResult(
                document_id=1,
                chunk_index=0,
                content='Python编程入门',
                score=0.95,
                metadata={}
            ),
            VectorRecallResult(
                document_id=1,
                chunk_index=1,
                content='Python高级特性',
                score=0.85,
                metadata={}
            ),
            VectorRecallResult(
                document_id=2,
                chunk_index=0,
                content='机器学习基础',
                score=0.75,
                metadata={}
            )
        ])
        yield mock


@pytest.fixture
def mock_bm25_recall():
    """Mock BM25召回服务"""
    with patch('app.services.recall.hybrid_recall.bm25_recall_service') as mock:
        mock.recall = AsyncMock(return_value=[
            BM25RecallResult(
                document_id=1,
                chunk_index=0,
                content='Python编程入门',
                score=3.5,
                metadata={}
            ),
            BM25RecallResult(
                document_id=2,
                chunk_index=0,
                content='机器学习基础',
                score=2.8,
                metadata={}
            ),
            BM25RecallResult(
                document_id=3,
                chunk_index=0,
                content='深度学习实践',
                score=2.1,
                metadata={}
            )
        ])
        yield mock


@pytest.fixture
async def mock_db():
    """Mock数据库Session"""
    return AsyncMock()


class TestHybridRecallService:
    """混合召回服务测试"""
    
    @pytest.mark.asyncio
    async def test_recall_rrf_fusion(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试RRF融合方法"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python编程",
            db=mock_db,
            top_k=5,
            fusion_method="rrf"
        )
        
        assert len(results) > 0
        assert isinstance(results[0], HybridRecallResult)
        
        # 验证调用了两个召回服务
        mock_vector_recall.recall.assert_called_once()
        mock_bm25_recall.recall.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_recall_weighted_fusion(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试加权融合方法"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=5,
            fusion_method="weighted",
            vector_weight=0.7,
            bm25_weight=0.3
        )
        
        assert len(results) > 0
        
        # 验证final_score在合理范围内
        for result in results:
            assert result.final_score >= 0
            assert result.final_score <= 1
    
    @pytest.mark.asyncio
    async def test_recall_max_fusion(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试最大值融合方法"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=5,
            fusion_method="max"
        )
        
        assert len(results) > 0
        
        # 最大值融合，final_score应该是vector_score和bm25_score的最大值
        for result in results:
            if result.vector_score is not None and result.bm25_score is not None:
                expected_max = max(result.vector_score, result.bm25_score)
                assert result.final_score == pytest.approx(expected_max, 0.01)
    
    @pytest.mark.asyncio
    async def test_recall_with_top_k(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试Top-K限制"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=2
        )
        
        assert len(results) <= 2
    
    @pytest.mark.asyncio
    async def test_recall_with_min_score(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试最小分数阈值"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10,
            min_score=0.5
        )
        
        for result in results:
            assert result.final_score >= 0.5
    
    @pytest.mark.asyncio
    async def test_recall_score_ordering(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试结果按分数排序"""
        service = HybridRecallService()
        
        results = await service.recall(
            query="Python",
            db=mock_db,
            top_k=10
        )
        
        # 验证降序排列
        if len(results) > 1:
            for i in range(len(results) - 1):
                assert results[i].final_score >= results[i + 1].final_score
    
    @pytest.mark.asyncio
    async def test_recall_empty_query(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试空查询"""
        # Mock返回空结果
        mock_vector_recall.recall.return_value = []
        mock_bm25_recall.recall.return_value = []
        
        service = HybridRecallService()
        results = await service.recall(query="", db=mock_db, top_k=10)
        
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_recall_only_vector_results(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试只有向量召回有结果"""
        # BM25返回空结果
        mock_bm25_recall.recall.return_value = []
        
        service = HybridRecallService()
        results = await service.recall(query="Python", db=mock_db, top_k=10)
        
        # 应该返回向量召回的结果
        assert len(results) > 0
        for result in results:
            assert result.vector_score is not None
    
    @pytest.mark.asyncio
    async def test_recall_only_bm25_results(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试只有BM25召回有结果"""
        # 向量召回返回空结果
        mock_vector_recall.recall.return_value = []
        
        service = HybridRecallService()
        results = await service.recall(query="Python", db=mock_db, top_k=10)
        
        # 应该返回BM25召回的结果
        assert len(results) > 0
        for result in results:
            assert result.bm25_score is not None
    
    @pytest.mark.asyncio
    async def test_batch_recall(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试批量混合召回"""
        service = HybridRecallService()
        
        queries = ["Python", "机器学习", "深度学习"]
        results_list = await service.batch_recall(
            queries=queries,
            db=mock_db,
            top_k=5
        )
        
        assert len(results_list) == 3
        for results in results_list:
            assert isinstance(results, list)
    
    @pytest.mark.asyncio
    async def test_batch_recall_empty_queries(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试空查询列表"""
        service = HybridRecallService()
        
        results_list = await service.batch_recall(
            queries=[],
            db=mock_db,
            top_k=5
        )
        
        assert len(results_list) == 0
    
    @pytest.mark.asyncio
    async def test_recall_with_filters(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试过滤条件传递"""
        service = HybridRecallService()
        
        filters = {'document_id': [1, 2]}
        await service.recall(
            query="Python",
            db=mock_db,
            top_k=10,
            filters=filters
        )
        
        # 验证过滤条件被传递给向量召回
        call_args = mock_vector_recall.recall.call_args
        assert call_args[1].get('filters') == filters
    
    @pytest.mark.asyncio
    async def test_recall_result_structure(self, mock_vector_recall, mock_bm25_recall, mock_db):
        """测试结果结构完整性"""
        service = HybridRecallService()
        
        results = await service.recall(query="Python", db=mock_db, top_k=10)
        
        for result in results:
            assert hasattr(result, 'document_id')
            assert hasattr(result, 'chunk_index')
            assert hasattr(result, 'content')
            assert hasattr(result, 'final_score')
            assert hasattr(result, 'vector_score')
            assert hasattr(result, 'bm25_score')
            assert hasattr(result, 'metadata')
    
    @pytest.mark.asyncio
    async def test_global_service_instance(self):
        """测试全局服务实例"""
        assert hybrid_recall_service is not None
        assert isinstance(hybrid_recall_service, HybridRecallService)
    
    def test_hybrid_recall_result_to_dict(self):
        """测试结果转字典"""
        result = HybridRecallResult(
            document_id=1,
            chunk_index=0,
            content="测试内容",
            final_score=0.9,
            vector_score=0.95,
            bm25_score=3.5,
            metadata={'key': 'value'}
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['document_id'] == 1
        assert result_dict['chunk_index'] == 0
        assert result_dict['content'] == "测试内容"
        assert result_dict['final_score'] == 0.9
        assert result_dict['vector_score'] == 0.95
        assert result_dict['bm25_score'] == 3.5
        assert result_dict['metadata'] == {'key': 'value'}
