"""排盘引擎基类 — 所有派系引擎的统一接口"""

from abc import ABC, abstractmethod
from guiren.models import BirthData


class BaseEngine(ABC):
    """
    排盘引擎基类
    
    每个派系是对同一份"磁场哈希"的不同解码算法。
    所有引擎接收 BirthData，输出各自的解码向量。
    """
    
    @abstractmethod
    def compute(self, birth_data: BirthData) -> dict:
        """执行排盘计算，返回该派系的解码向量"""
        ...
    
    @property
    @abstractmethod
    def school_name(self) -> str:
        """派系名称"""
        ...
