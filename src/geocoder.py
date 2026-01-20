"""
地理编码器模块

负责将地址转换为地理坐标（经纬度）。
支持高德地图API（GCJ-02坐标系）。
"""

import time
import requests
from typing import Tuple, Optional, Dict
import pandas as pd
from datetime import datetime

try:
    from geopy.exc import GeocoderTimedOut, GeocoderServiceError, GeocoderAuthenticationFailure
except ImportError:
    # 定义自定义异常类
    class GeocoderTimedOut(Exception):
        pass
    
    class GeocoderServiceError(Exception):
        pass
    
    class GeocoderAuthenticationFailure(Exception):
        pass

from src.models import Address
from src.base_geocoder import BaseGeocoder


class AmapGeocoder(BaseGeocoder):
    """地理编码器类
    
    使用高德地图API将地址转换为地理坐标。
    支持单个和批量地理编码，包含重试机制和错误处理。
    """
    
    # 高德地图API端点
    AMAP_GEOCODE_URL = "https://restapi.amap.com/v3/geocode/geo"
    
    def __init__(self, config: dict):
        """初始化地理编码器
        
        Args:
            config: 配置字典，包含地理编码相关配置
            
        Raises:
            ValueError: 当API密钥缺失或无效时
        """
        self.config = config
        geocoding_config = config.get('geocoding', {})
        
        # 支持两种配置方式：
        # 1. 新格式：services列表中的amap配置
        # 2. 旧格式：直接在geocoding下的api_key
        services = geocoding_config.get('services', [])
        amap_service = next((s for s in services if s.get('name') == 'amap'), None)
        
        if amap_service:
            self.api_key = amap_service.get('api_key')
            self.timeout = amap_service.get('timeout', 10)
            self.retry_attempts = amap_service.get('retry_attempts', 3)
        else:
            # 回退到旧格式
            self.api_key = geocoding_config.get('api_key')
            self.timeout = geocoding_config.get('timeout', 10)
            self.retry_attempts = geocoding_config.get('retry_attempts', 3)
        
        self.batch_size = geocoding_config.get('batch_size', 50)
        self.service = geocoding_config.get('service', 'amap')
        
        # 限流配置：每秒最多请求次数（默认3次）
        self.rate_limit = geocoding_config.get('rate_limit_per_second', 3)
        # 计算每次请求的延迟时间
        self.request_delay = 1.0 / self.rate_limit if self.rate_limit > 0 else 0
        
        if not self.api_key or self.api_key == 'your_api_key_here':
            raise ValueError("API密钥未配置。请在配置文件中设置有效的高德地图API密钥。")
    
    def get_name(self) -> str:
        """返回服务名称
        
        Returns:
            'amap'
        """
        return 'amap'
    
    def geocode_dict(self, address: str) -> Optional[Dict]:
        """地理编码单个地址，返回字典格式（实现BaseGeocoder接口）
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
        """
        if not address or not address.strip():
            return None
        
        try:
            # 首先尝试完整地址
            result = self._retry_geocode(address, self.retry_attempts)
            
            # 如果失败，尝试逐步简化地址
            if not result:
                result = self._try_simplified_addresses(address)
            
            if result:
                # 根据level确定置信度
                level = result.get('level', '')
                if level in ['国家', '省', '市', '区县']:
                    confidence = 0.9
                elif level in ['开发区', '商圈', '道路']:
                    confidence = 0.8
                elif level in ['兴趣点', '门牌号']:
                    confidence = 0.95
                else:
                    confidence = 0.7
                
                # 添加坐标系和置信度信息
                result['confidence'] = confidence
                result['coord_system'] = 'GCJ-02'
                return result
            else:
                return None
        except GeocoderAuthenticationFailure:
            # API密钥错误应该立即抛出，不应继续处理
            raise
        except Exception as e:
            # 其他错误记录但不抛出，允许继续处理其他地址
            return None
    
    def _call_amap_api(self, address: str) -> Optional[Dict]:
        """调用高德地图API进行地理编码
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
        """
        params = {
            'key': self.api_key,
            'address': address,
            'output': 'json'
        }
        
        try:
            response = requests.get(
                self.AMAP_GEOCODE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            
            # 检查API响应状态
            if data.get('status') == '1' and data.get('count') != '0':
                # 成功获取地理编码
                geocodes = data.get('geocodes', [])
                if geocodes:
                    location = geocodes[0].get('location', '')
                    if location:
                        lon, lat = location.split(',')
                        return {
                            'latitude': float(lat),
                            'longitude': float(lon),
                            'formatted_address': geocodes[0].get('formatted_address', address),
                            'level': geocodes[0].get('level', '')
                        }
            elif data.get('info') == 'INVALID_USER_KEY':
                raise GeocoderAuthenticationFailure("API密钥无效")
            
            return None
            
        except requests.exceptions.Timeout:
            raise GeocoderTimedOut("请求超时")
        except requests.exceptions.RequestException as e:
            raise GeocoderServiceError(f"服务错误: {e}")
        except (ValueError, KeyError) as e:
            # JSON解析错误或数据格式错误
            return None
    
    def geocode(self, address: str) -> Optional[Dict]:
        """地理编码单个地址（实现BaseGeocoder接口）
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
            
        Raises:
            GeocoderAuthenticationFailure: 当API密钥无效时
        """
        return self.geocode_dict(address)
    
    def _try_simplified_addresses(self, address: str) -> Optional[Dict]:
        """尝试简化地址进行地理编码
        
        当完整地址编码失败时，逐步简化地址重试：
        1. 去除门牌号后的部分
        2. 只保留到街道级别
        3. 只保留到区/县级别
        4. 只保留到市级别
        5. 只保留省份
        
        Args:
            address: 原始地址
            
        Returns:
            地理编码结果字典，失败返回None
        """
        import re
        
        # 策略1: 去除门牌号（数字+号）
        simplified1 = re.sub(r'\d+号.*$', '', address)
        if simplified1 != address and len(simplified1) > 6:
            result = self._retry_geocode(simplified1, 1)  # 只重试1次
            if result:
                return result
        
        # 策略2: 只保留到街道/镇级别
        match = re.search(r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))?[\s]*([\u4e00-\u9fa5]+市)?[\s]*([\u4e00-\u9fa5]+(?:区|县|旗))?[\s]*([\u4e00-\u9fa5]+(?:街道|镇|乡))', address)
        if match:
            simplified2 = ''.join([p for p in match.groups() if p])
            if len(simplified2) > 5:
                result = self._retry_geocode(simplified2, 1)
                if result:
                    return result
        
        # 策略3: 只保留到区/县级别
        match = re.search(r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))?[\s]*([\u4e00-\u9fa5]+市)?[\s]*([\u4e00-\u9fa5]+(?:区|县|旗))', address)
        if match:
            simplified3 = ''.join([p for p in match.groups() if p])
            if len(simplified3) > 4:
                result = self._retry_geocode(simplified3, 1)
                if result:
                    return result
        
        # 策略4: 只保留到市级别
        match = re.search(r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))?[\s]*([\u4e00-\u9fa5]+市)', address)
        if match:
            simplified4 = ''.join([p for p in match.groups() if p])
            if len(simplified4) > 3:
                result = self._retry_geocode(simplified4, 1)
                if result:
                    return result
        
        # 策略5: 只保留省份（最后的降级策略）
        match = re.search(r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))', address)
        if match:
            simplified5 = match.group(1)
            if len(simplified5) > 2:
                result = self._retry_geocode(simplified5, 1)
                if result:
                    return result
        
        return None
    
    def _retry_geocode(self, address: str, max_retries: int) -> Optional[Dict]:
        """带重试机制的地理编码
        
        使用指数退避策略进行重试。
        
        Args:
            address: 要编码的地址字符串
            max_retries: 最大重试次数
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
            
        Raises:
            GeocoderAuthenticationFailure: 当API密钥无效时
        """
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                result = self._call_amap_api(address)
                return result
            
            except GeocoderAuthenticationFailure as e:
                # API密钥错误，不应重试
                raise GeocoderAuthenticationFailure(
                    f"API密钥验证失败: {e}. 请检查配置文件中的API密钥是否正确。"
                )
            
            except GeocoderTimedOut as e:
                last_exception = e
                if attempt < max_retries:
                    # 指数退避: 1秒, 2秒, 4秒
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)
                    continue
                else:
                    # 最后一次尝试失败
                    return None
            
            except GeocoderServiceError as e:
                last_exception = e
                # 服务错误，可能是限流或临时故障
                if attempt < max_retries:
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)
                    continue
                else:
                    return None
            
            except Exception as e:
                # 其他未预期的错误
                last_exception = e
                if attempt < max_retries:
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)
                    continue
                else:
                    return None
        
        return None
    
    def geocode_batch(self, addresses: pd.Series) -> pd.DataFrame:
        """批量地理编码
        
        处理一系列地址，返回包含地理编码结果的DataFrame。
        在请求之间添加延迟以避免API限流。
        
        Args:
            addresses: pandas Series，包含要编码的地址
            
        Returns:
            DataFrame，包含以下列:
            - latitude: 纬度
            - longitude: 经度
            - confidence: 置信度
            - formatted_address: 格式化地址
            - status: 状态 ('success' 或 'failed')
            - error_message: 错误信息（如果有）
        """
        results = []
        
        for idx, address in enumerate(addresses):
            try:
                # 执行地理编码
                lat, lon, confidence = self.geocode(address)
                
                if lat is not None and lon is not None:
                    # 成功
                    result = {
                        'latitude': lat,
                        'longitude': lon,
                        'confidence': confidence,
                        'formatted_address': address,  # 可以从API获取格式化地址
                        'status': 'success',
                        'error_message': ''
                    }
                else:
                    # 失败
                    result = {
                        'latitude': None,
                        'longitude': None,
                        'confidence': 0.0,
                        'formatted_address': '',
                        'status': 'failed',
                        'error_message': '无法找到该地址的地理坐标'
                    }
                
                results.append(result)
                
                # 限流控制：根据配置的rate_limit控制请求速率
                # 默认每秒最多3次请求
                if self.request_delay > 0:
                    time.sleep(self.request_delay)
                
            except GeocoderAuthenticationFailure as e:
                # API密钥错误，立即停止
                raise GeocoderAuthenticationFailure(str(e))
            
            except Exception as e:
                # 其他错误，记录并继续
                result = {
                    'latitude': None,
                    'longitude': None,
                    'confidence': 0.0,
                    'formatted_address': '',
                    'status': 'failed',
                    'error_message': str(e)
                }
                results.append(result)
        
        return pd.DataFrame(results)
    
    def geocode_addresses(self, addresses: pd.Series) -> list[Address]:
        """批量地理编码并返回Address对象列表
        
        这是一个便捷方法，将地理编码结果转换为Address对象。
        
        Args:
            addresses: pandas Series，包含要编码的地址
            
        Returns:
            Address对象列表
        """
        results_df = self.geocode_batch(addresses)
        address_objects = []
        
        for idx, (original_addr, row) in enumerate(zip(addresses, results_df.itertuples(index=False))):
            addr_obj = Address(
                original=original_addr,
                standardized=original_addr,  # 假设已经标准化
                latitude=row.latitude,
                longitude=row.longitude,
                confidence=row.confidence,
                formatted=row.formatted_address,
                status=row.status,
                error_message=row.error_message,
                processed_at=datetime.now()
            )
            address_objects.append(addr_obj)
        
        return address_objects


# 向后兼容：Geocoder类别名
Geocoder = AmapGeocoder
