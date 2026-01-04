"""
分布式唯一ID生成器（雪花算法）
用于生成双库共享的64位唯一ID
"""
import time
import threading
from typing import Optional


class SnowflakeIDGenerator:
    """
    雪花算法ID生成器
    
    结构：
    - 1位符号位（固定为0）
    - 41位时间戳（毫秒级，可使用69年）
    - 10位机器ID（支持1024台机器）
    - 12位序列号（每毫秒最多4096个ID）
    
    总计：64位整数
    """
    
    # 起始时间戳（2024-01-01 00:00:00）
    EPOCH = 1704067200000  # 毫秒
    
    # 各部分位数
    WORKER_ID_BITS = 10
    SEQUENCE_BITS = 12
    
    # 最大值
    MAX_WORKER_ID = (1 << WORKER_ID_BITS) - 1  # 1023
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1    # 4095
    
    # 位移量
    WORKER_ID_SHIFT = SEQUENCE_BITS
    TIMESTAMP_SHIFT = WORKER_ID_BITS + SEQUENCE_BITS
    
    def __init__(self, worker_id: int = 0, datacenter_id: int = 0):
        """
        初始化ID生成器
        
        Args:
            worker_id: 工作机器ID（0-1023）
            datacenter_id: 数据中心ID（暂未使用，预留）
        """
        if worker_id > self.MAX_WORKER_ID or worker_id < 0:
            raise ValueError(f"worker_id必须在0-{self.MAX_WORKER_ID}之间")
        
        self.worker_id = worker_id
        self.datacenter_id = datacenter_id
        self.sequence = 0
        self.last_timestamp = -1
        self.lock = threading.Lock()
    
    def _get_timestamp(self) -> int:
        """获取当前时间戳（毫秒）"""
        return int(time.time() * 1000)
    
    def _wait_next_millis(self, last_timestamp: int) -> int:
        """等待下一毫秒"""
        timestamp = self._get_timestamp()
        while timestamp <= last_timestamp:
            timestamp = self._get_timestamp()
        return timestamp
    
    def generate_id(self) -> int:
        """
        生成唯一ID
        
        Returns:
            64位整数ID
        """
        with self.lock:
            timestamp = self._get_timestamp()
            
            # 时钟回拨检测
            if timestamp < self.last_timestamp:
                raise Exception(
                    f"时钟回拨！拒绝生成ID，时间差: {self.last_timestamp - timestamp}ms"
                )
            
            # 同一毫秒内
            if timestamp == self.last_timestamp:
                # 序列号自增
                self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
                
                # 序列号溢出，等待下一毫秒
                if self.sequence == 0:
                    timestamp = self._wait_next_millis(self.last_timestamp)
            else:
                # 新的毫秒，序列号重置
                self.sequence = 0
            
            self.last_timestamp = timestamp
            
            # 组装ID
            # 时间戳部分
            id_value = ((timestamp - self.EPOCH) << self.TIMESTAMP_SHIFT)
            # 机器ID部分
            id_value |= (self.worker_id << self.WORKER_ID_SHIFT)
            # 序列号部分
            id_value |= self.sequence
            
            return id_value
    
    def parse_id(self, id_value: int) -> dict:
        """
        解析ID
        
        Args:
            id_value: 雪花ID
            
        Returns:
            包含时间戳、机器ID、序列号的字典
        """
        timestamp = ((id_value >> self.TIMESTAMP_SHIFT) + self.EPOCH)
        worker_id = (id_value >> self.WORKER_ID_SHIFT) & self.MAX_WORKER_ID
        sequence = id_value & self.MAX_SEQUENCE
        
        return {
            'timestamp': timestamp,
            'timestamp_readable': time.strftime(
                '%Y-%m-%d %H:%M:%S', 
                time.localtime(timestamp / 1000)
            ),
            'worker_id': worker_id,
            'sequence': sequence
        }


# 全局ID生成器实例
# worker_id可以从环境变量或配置文件读取
import os
worker_id = int(os.getenv('WORKER_ID', '0'))
id_generator = SnowflakeIDGenerator(worker_id=worker_id)


def generate_chunk_id() -> int:
    """
    生成分块唯一ID
    
    Returns:
        64位整数ID
    """
    return id_generator.generate_id()


def parse_chunk_id(chunk_id: int) -> dict:
    """
    解析分块ID
    
    Args:
        chunk_id: 分块ID
        
    Returns:
        ID信息字典
    """
    return id_generator.parse_id(chunk_id)
