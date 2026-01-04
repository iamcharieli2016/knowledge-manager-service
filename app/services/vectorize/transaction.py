"""
向量化两阶段提交事务管理器
确保PostgreSQL和Milvus的数据一致性
"""
from typing import List, Dict, Optional, Callable, Any
from dataclasses import dataclass
from loguru import logger


@dataclass
class TransactionOperation:
    """事务操作记录"""
    type: str  # 操作类型：milvus_insert, postgres_insert等
    description: str  # 操作描述
    rollback_func: Optional[Callable] = None  # 回滚函数
    rollback_args: Optional[Dict[str, Any]] = None  # 回滚函数参数
    executed: bool = False  # 是否已执行
    success: bool = False  # 是否成功


class VectorizeTransaction:
    """
    向量化事务管理器
    
    使用两阶段提交（2PC）思想保证数据一致性：
    1. 准备阶段：执行所有操作并记录回滚信息
    2. 提交阶段：PostgreSQL提交事务
    3. 失败回滚：按相反顺序执行所有回滚操作
    """
    
    def __init__(self, document_id: int):
        """
        初始化事务管理器
        
        Args:
            document_id: 文档ID
        """
        self.document_id = document_id
        self.operations: List[TransactionOperation] = []
        self.committed = False
        self.rolled_back = False
    
    def record_operation(
        self,
        op_type: str,
        description: str,
        rollback_func: Optional[Callable] = None,
        rollback_args: Optional[Dict[str, Any]] = None
    ):
        """
        记录一个操作
        
        Args:
            op_type: 操作类型
            description: 操作描述
            rollback_func: 回滚函数
            rollback_args: 回滚参数
        """
        operation = TransactionOperation(
            type=op_type,
            description=description,
            rollback_func=rollback_func,
            rollback_args=rollback_args or {},
            executed=True,
            success=True
        )
        self.operations.append(operation)
        logger.debug(f"[TX-{self.document_id}] 记录操作: {description}")
    
    async def rollback(self) -> Dict[str, Any]:
        """
        回滚所有操作（按相反顺序）
        
        Returns:
            回滚结果统计
        """
        if self.rolled_back:
            logger.warning(f"[TX-{self.document_id}] 事务已回滚，跳过")
            return {'already_rolled_back': True}
        
        logger.info(f"[TX-{self.document_id}] 开始回滚，共{len(self.operations)}个操作")
        
        stats = {
            'total_operations': len(self.operations),
            'rollback_success': 0,
            'rollback_failed': 0,
            'rollback_skipped': 0,
            'errors': []
        }
        
        # 按相反顺序执行回滚
        for operation in reversed(self.operations):
            if not operation.rollback_func:
                stats['rollback_skipped'] += 1
                logger.debug(f"[TX-{self.document_id}] 跳过回滚: {operation.description}")
                continue
            
            try:
                logger.info(f"[TX-{self.document_id}] 回滚: {operation.description}")
                
                # 执行回滚函数
                if operation.rollback_args:
                    await operation.rollback_func(**operation.rollback_args)
                else:
                    await operation.rollback_func()
                
                stats['rollback_success'] += 1
                logger.info(f"[TX-{self.document_id}] ✓ 回滚成功: {operation.description}")
                
            except Exception as e:
                stats['rollback_failed'] += 1
                error_msg = f"回滚失败 [{operation.description}]: {str(e)}"
                stats['errors'].append(error_msg)
                logger.error(f"[TX-{self.document_id}] ✗ {error_msg}")
        
        self.rolled_back = True
        
        logger.info(
            f"[TX-{self.document_id}] 回滚完成: "
            f"成功={stats['rollback_success']}, "
            f"失败={stats['rollback_failed']}, "
            f"跳过={stats['rollback_skipped']}"
        )
        
        return stats
    
    def mark_committed(self):
        """标记事务已提交"""
        self.committed = True
        logger.info(f"[TX-{self.document_id}] 事务已提交")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        获取事务摘要
        
        Returns:
            事务摘要信息
        """
        return {
            'document_id': self.document_id,
            'operations_count': len(self.operations),
            'committed': self.committed,
            'rolled_back': self.rolled_back,
            'operations': [
                {
                    'type': op.type,
                    'description': op.description,
                    'executed': op.executed,
                    'success': op.success
                }
                for op in self.operations
            ]
        }
