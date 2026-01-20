"""
数据模型模块

定义系统中使用的数据类
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class Address:
    """地址数据模型
    
    用于存储地址处理过程中的所有相关信息
    """
    original: str                           # 原始地址
    standardized: str = ""                  # 标准化地址
    latitude: Optional[float] = None        # 纬度
    longitude: Optional[float] = None       # 经度
    confidence: float = 0.0                 # 置信度 (0-1)
    formatted: str = ""                     # 格式化地址
    status: str = "pending"                 # 状态: pending/success/failed
    error_message: str = ""                 # 错误信息
    processed_at: Optional[datetime] = None # 处理时间


@dataclass
class ProcessingResult:
    """处理结果统计
    
    用于存储地址处理的统计信息和结果
    """
    total_count: int                        # 总数
    success_count: int                      # 成功数
    failed_count: int                       # 失败数
    success_rate: float                     # 成功率 (0-1)
    failed_addresses: List[Address] = field(default_factory=list)  # 失败的地址列表
    processing_time: float = 0.0            # 总处理时间（秒）
    average_time: float = 0.0               # 平均处理时间（秒）
