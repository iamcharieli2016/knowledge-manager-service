"""
向量召回服务单元测试
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from app.services.recall.vector_recall import (
    VectorRecallService,
    VectorRecallResult,
    vector_recall_service
)


@pytest.fixture
def mock_embedding_client():
    """Mock Embedding客户端"""
    with patch('app.services.recall.vector_recall.get_embedding_client') as mock:
        client = AsyncMock()
        client.embed_text = AsyncMock(return_value=[0.1] * 768)  # 768维向量
        client.embed_texts = AsyncMock(return_value=[[0.1] * 768])  # 批量embedding
        mock.return_value = client
        yield mock


@pytest.fixture
def mock_milvus_client():
    """Mock Milvus客户端"""
    with patch('app.services.recall.vector_recall.milvus_client') as mock:
        # Mock搜索结果 - 模拟Milvus的返回格式
        hit1 = Mock()
        hit1.distance = 0.95
        hit1.entity = {
            'document_id': 1,
            'chunk_index': 0,
            'content': '这是测试内容1',
            'metadata': {}
        }
        
        hit2 = Mock()
        hit2.distance = 0.85
        hit2.entity = {
            'document_id': 1,
            'chunk_index': 1,
            'content': '这是测试内容2',
            'metadata': {}
        }
        
        # search_vectors返回的是一个列表的列表
        mock.search_vectors = AsyncMock(return_value=[[hit1, hit2]])
        yield mock


class TestVectorRecallService:
    """向量召回服务测试"""
    
    @pytest.mark.asyncio
    async def test_recall_basic(self, mock_embedding_client, mock_milvus_client):
        """测试基础召回功能"""
        service = VectorRecallService()
        
        results = await service.recall(
            query="测试查询",
            top_k=10
        )
        
        assert len(results) == 2
        assert isinstance(results[0], VectorRecallResult)
        assert results[0].document_id == 1
        assert results[0].chunk_index == 0
        assert results[0].content == '这是测试内容1'
        # 分数是通过distance转换而来，不直接等于distance
        assert results[0].score > 0.9  # 分数应该很高
        
        # 验证调用
        mock_embedding_client.return_value.embed_text.assert_called_once()
        mock_milvus_client.search_vectors.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_recall_with_top_k(self, mock_embedding_client, mock_milvus_client):
        """测试Top-K参数"""
        service = VectorRecallService()
        
        await service.recall(query="测试", top_k=5)
        
        # 验证传递了正确的top_k
        call_args = mock_milvus_client.search_vectors.call_args
        assert call_args[1]['limit'] == 5
    
    @pytest.mark.asyncio
    async def test_recall_with_min_score(self, mock_embedding_client, mock_milvus_client):
        """测试最小分数阈值过滤"""
        service = VectorRecallService()
        
        results = await service.recall(
            query="测试",
            top_k=10,
            min_score=0.95  # 只保留>=0.95的结果
        )
        
        # 选择更高的阈值，确保只有一个结果符合条件
        assert len(results) == 1
        assert results[0].score >= 0.95
    
    @pytest.mark.asyncio
    async def test_recall_with_filters(self, mock_embedding_client, mock_milvus_client):
        """测试过滤条件"""
        service = VectorRecallService()
        
        filters = {'document_id': [1, 2, 3]}
        await service.recall(
            query="测试",
            top_k=10,
            filters=filters
        )
        
        # 验证过滤条件被传递
        call_args = mock_milvus_client.search_vectors.call_args
        assert 'filter_expr' in call_args[1]
    
    @pytest.mark.asyncio
    async def test_recall_empty_query(self, mock_embedding_client, mock_milvus_client):
        """测试空查询"""
        # Mock空结果
        mock_milvus_client.search_vectors.return_value = [[]]
        
        service = VectorRecallService()
        results = await service.recall(query="", top_k=10)
        
        # 空查询可能还是会调用API，但返回空结果
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_recall_no_results(self, mock_embedding_client, mock_milvus_client):
        """测试无结果情况"""
        # Mock返回空结果
        mock_milvus_client.search_vectors.return_value = [[]]
        
        service = VectorRecallService()
        results = await service.recall(query="测试", top_k=10)
        
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_recall_embedding_error(self, mock_embedding_client, mock_milvus_client):
        """测试Embedding失败"""
        # Mock Embedding抛出异常
        mock_embedding_client.return_value.embed_text.side_effect = Exception("Embedding失败")
        
        service = VectorRecallService()
        
        with pytest.raises(Exception, match="Embedding失败"):
            await service.recall(query="测试", top_k=10)
    
    @pytest.mark.asyncio
    async def test_recall_milvus_error(self, mock_embedding_client, mock_milvus_client):
        """测试Milvus搜索失败"""
        # Mock Milvus抛出异常
        mock_milvus_client.search_vectors.side_effect = Exception("Milvus搜索失败")
        
        service = VectorRecallService()
        
        with pytest.raises(Exception, match="Milvus搜索失败"):
            await service.recall(query="测试", top_k=10)
    
    @pytest.mark.asyncio
    async def test_batch_recall(self, mock_embedding_client, mock_milvus_client):
        """测试批量召回"""
        service = VectorRecallService()
        
        queries = ["查询1"]
        results_list = await service.batch_recall(queries, top_k=5)
        
        assert len(results_list) == 1
        for results in results_list:
            assert isinstance(results, list)
        
        # 验证批量Embedding调用
        mock_embedding_client.return_value.embed_texts.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_batch_recall_empty_queries(self, mock_embedding_client, mock_milvus_client):
        """测试空查询列表"""
        # 空查询返回空向量列表
        mock_embedding_client.return_value.embed_texts.return_value = []
        # 空向量返回空结果
        mock_milvus_client.search_vectors.return_value = []
        
        service = VectorRecallService()
        results_list = await service.batch_recall([], top_k=5)
        
        assert len(results_list) == 0
    
    @pytest.mark.asyncio
    async def test_distance_to_score_conversion(self, mock_embedding_client, mock_milvus_client):
        """测试距离到分数的转换"""
        # 不同的距离值
        hit1 = Mock()
        hit1.distance = 1.0
        hit1.entity = {'document_id': 1, 'chunk_index': 0, 'content': 'test', 'metadata': {}}
        
        hit2 = Mock()
        hit2.distance = 0.5
        hit2.entity = {'document_id': 1, 'chunk_index': 1, 'content': 'test', 'metadata': {}}
        
        hit3 = Mock()
        hit3.distance = 0.0
        hit3.entity = {'document_id': 1, 'chunk_index': 2, 'content': 'test', 'metadata': {}}
        
        mock_milvus_client.search_vectors.return_value = [[hit1, hit2, hit3]]
        
        service = VectorRecallService()
        results = await service.recall(query="测试", top_k=10)
        
        # 验证分数转换 (L2距离转相似度)
        assert results[0].score >= results[1].score >= results[2].score
    
    @pytest.mark.asyncio
    async def test_recall_with_metadata(self, mock_embedding_client, mock_milvus_client):
        """测试包含元数据的结果"""
        hit = Mock()
        hit.distance = 0.95
        hit.entity = {
            'document_id': 1,
            'chunk_index': 0,
            'content': '测试内容',
            'metadata': {'title': '测试文档', 'author': '张三'}
        }
        mock_milvus_client.search_vectors.return_value = [[hit]]
        
        service = VectorRecallService()
        results = await service.recall(query="测试", top_k=10)
        
        assert len(results) == 1
        assert results[0].metadata == {'title': '测试文档', 'author': '张三'}
    
    @pytest.mark.asyncio
    async def test_recall_large_top_k(self, mock_embedding_client, mock_milvus_client):
        """测试大Top-K值"""
        service = VectorRecallService()
        
        await service.recall(query="测试", top_k=1000)
        
        # 验证大值被正确传递
        call_args = mock_milvus_client.search_vectors.call_args
        assert call_args[1]['limit'] == 1000
    
    @pytest.mark.asyncio
    async def test_recall_zero_top_k(self, mock_embedding_client, mock_milvus_client):
        """测试Top-K为0"""
        # Mock空结果
        mock_milvus_client.search_vectors.return_value = [[]]
        
        service = VectorRecallService()
        results = await service.recall(query="测试", top_k=0)
        
        # Top-K为0应该返回空结果
        assert len(results) == 0
    
    @pytest.mark.asyncio
    async def test_recall_document_filter(self, mock_embedding_client, mock_milvus_client):
        """测试文档ID过滤"""
        service = VectorRecallService()
        
        filters = {'document_id': [1, 2]}
        await service.recall(query="测试", top_k=10, filters=filters)
        
        # 验证过滤表达式
        call_args = mock_milvus_client.search_vectors.call_args
        expr = call_args[1].get('filter_expr', '')
        assert 'document_id in [1, 2]' in expr or 'document_id' in expr
    
    @pytest.mark.asyncio
    async def test_recall_result_structure(self, mock_embedding_client, mock_milvus_client):
        """测试结果结构完整性"""
        service = VectorRecallService()
        
        results = await service.recall(query="测试", top_k=10)
        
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
        assert vector_recall_service is not None
        assert isinstance(vector_recall_service, VectorRecallService)
    
    def test_vector_recall_result_to_dict(self):
        """测试结果转字典"""
        result = VectorRecallResult(
            document_id=1,
            chunk_index=0,
            content="测试内容",
            score=0.95,
            distance=0.05,
            metadata={'key': 'value'}
        )
        
        result_dict = result.to_dict()
        
        assert result_dict['document_id'] == 1
        assert result_dict['chunk_index'] == 0
        assert result_dict['content'] == "测试内容"
        assert result_dict['score'] == 0.95
        assert result_dict['distance'] == 0.05
        assert result_dict['metadata'] == {'key': 'value'}
