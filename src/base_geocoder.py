"""
地理编码器抽象基类

定义地理编码服务的统一接口。
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict


class BaseGeocoder(ABC):
    """地理编码服务抽象基类
    
    所有地理编码服务实现都应该继承此类。
    """
    
    @abstractmethod
    def geocode(self, address: str) -> Optional[Dict]:
        """地理编码方法
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
            字典格式：
            {
                'latitude': float,           # 纬度
                'longitude': float,          # 经度
                'formatted_address': str,    # 格式化地址
                'confidence': float,         # 置信度 (0.0-1.0)
                'coord_system': str          # 坐标系 ('GCJ-02', 'BD-09', 'WGS-84')
            }
        """
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """返回服务名称
        
        Returns:
            服务名称，如 'amap', 'baidu'
        """
        pass
