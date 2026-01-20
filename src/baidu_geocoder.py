"""
百度地图地理编码器模块

负责将地址转换为地理坐标（经纬度）。
使用百度地图API（BD-09坐标系）。
支持SN签名验证方式。
"""

import time
import requests
import hashlib
from urllib import parse
from typing import Optional, Dict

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

from src.base_geocoder import BaseGeocoder


class BaiduGeocoder(BaseGeocoder):
    """百度地图地理编码器类
    
    使用百度地图API将地址转换为地理坐标。
    支持重试机制和错误处理。
    返回BD-09坐标系的坐标。
    """
    
    # 百度地图API端点
    BAIDU_GEOCODE_URL = "https://api.map.baidu.com/geocoding/v3/"
    
    def __init__(self, config: dict):
        """初始化百度地图地理编码器
        
        Args:
            config: 配置字典，包含地理编码相关配置
            
        Raises:
            ValueError: 当API密钥缺失或无效时
        """
        self.config = config
        geocoding_config = config.get('geocoding', {})
        
        # 支持两种配置方式：
        # 1. 新格式：services列表中的baidu配置
        # 2. 旧格式：直接在geocoding下的baidu_api_key
        services = geocoding_config.get('services', [])
        baidu_service = next((s for s in services if s.get('name') == 'baidu'), None)
        
        if baidu_service:
            self.api_key = baidu_service.get('api_key')
            self.secret_key = baidu_service.get('secret_key')  # SK用于SN签名计算
            self.timeout = baidu_service.get('timeout', 10)
            self.retry_attempts = baidu_service.get('retry_attempts', 3)
        else:
            # 回退到旧格式
            self.api_key = geocoding_config.get('baidu_api_key')
            self.secret_key = geocoding_config.get('baidu_secret_key')
            self.timeout = geocoding_config.get('timeout', 10)
            self.retry_attempts = geocoding_config.get('retry_attempts', 3)
        
        if not self.api_key or self.api_key == 'your_baidu_key_here':
            raise ValueError("百度地图API密钥未配置。请在配置文件中设置有效的百度地图API密钥。")
    
    def get_name(self) -> str:
        """返回服务名称
        
        Returns:
            'baidu'
        """
        return 'baidu'
    
    def geocode(self, address: str) -> Optional[Dict]:
        """地理编码单个地址（实现BaseGeocoder接口）
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
            字典格式：
            {
                'latitude': float,
                'longitude': float,
                'formatted_address': str,
                'confidence': float,
                'coord_system': 'BD-09'
            }
        """
        if not address or not address.strip():
            return None
        
        try:
            # 尝试地理编码
            result = self._retry_geocode(address, self.retry_attempts)
            
            if result:
                # 根据comprehension确定置信度
                comprehension = result.get('comprehension', 0)
                if comprehension >= 90:
                    confidence = 0.95
                elif comprehension >= 80:
                    confidence = 0.9
                elif comprehension >= 70:
                    confidence = 0.85
                elif comprehension >= 60:
                    confidence = 0.8
                else:
                    confidence = 0.7
                
                # 添加坐标系和置信度信息
                result['confidence'] = confidence
                result['coord_system'] = 'BD-09'
                return result
            else:
                return None
        except GeocoderAuthenticationFailure:
            # API密钥错误应该立即抛出，不应继续处理
            raise
        except Exception as e:
            # 其他错误记录但不抛出，允许继续处理其他地址
            return None
    
    def _calculate_sn(self, query_str: str) -> str:
        """计算百度地图API的SN签名
        
        根据百度地图API文档的SN计算算法：
        1. 对queryStr进行URL编码（保留特定字符）
        2. 在编码后的字符串末尾追加SK（密钥）
        3. 对整个字符串进行MD5加密
        
        Args:
            query_str: 查询字符串，例如 '/geocoding/v3/?address=百度大厦&output=json&ak=yourak'
            
        Returns:
            计算得到的SN签名字符串
        """
        if not self.secret_key:
            # 如果没有配置SK，返回空字符串（使用IP白名单方式）
            return ""
        
        # 对queryStr进行转码，safe内的保留字符不转换
        encoded_str = parse.quote(query_str, safe="/:=&?#+!$,;'@()*[]")
        
        # 在最后直接追加上SK
        raw_str = encoded_str + self.secret_key
        
        # 计算MD5
        sn = hashlib.md5(parse.quote_plus(raw_str).encode("utf8")).hexdigest()
        
        return sn
    
    def _call_baidu_api(self, address: str) -> Optional[Dict]:
        """调用百度地图API进行地理编码
        
        支持两种认证方式：
        1. SN签名验证（需要配置secret_key）
        2. IP白名单验证（不需要secret_key）
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            包含地理编码结果的字典，如果失败返回None
        """
        # 构建查询字符串（不包含域名）
        query_str = f'/geocoding/v3/?address={address}&output=json&ak={self.api_key}'
        
        # 如果配置了SK，计算SN签名
        if self.secret_key:
            sn = self._calculate_sn(query_str)
            # 完整URL需要进行URL编码
            url = parse.quote(
                f"https://api.map.baidu.com{query_str}&sn={sn}",
                safe="/:=&?#+!$,;'@()*[]"
            )
        else:
            # 使用IP白名单方式，不需要SN
            url = f"https://api.map.baidu.com{query_str}"
        
        try:
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # 检查API响应状态
            # 百度API状态码：0表示成功
            if data.get('status') == 0:
                result = data.get('result', {})
                location = result.get('location', {})
                
                if location and 'lat' in location and 'lng' in location:
                    return {
                        'latitude': float(location['lat']),
                        'longitude': float(location['lng']),
                        'formatted_address': result.get('formatted_address', address),
                        'comprehension': result.get('comprehension', 0),
                        'level': result.get('level', '')
                    }
            elif data.get('status') == 2:
                # 状态码2表示AK无效
                raise GeocoderAuthenticationFailure("百度地图API密钥无效")
            elif data.get('status') == 4:
                # 状态码4表示配额不足
                raise GeocoderServiceError("百度地图API配额不足")
            elif data.get('status') == 210:
                # 状态码210表示SN校验失败
                raise GeocoderAuthenticationFailure("百度地图API SN签名验证失败，请检查SK配置")
            
            return None
            
        except requests.exceptions.Timeout:
            raise GeocoderTimedOut("请求超时")
        except requests.exceptions.RequestException as e:
            raise GeocoderServiceError(f"服务错误: {e}")
        except (ValueError, KeyError) as e:
            # JSON解析错误或数据格式错误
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
                result = self._call_baidu_api(address)
                return result
            
            except GeocoderAuthenticationFailure as e:
                # API密钥错误，不应重试
                raise GeocoderAuthenticationFailure(
                    f"百度地图API密钥验证失败: {e}. 请检查配置文件中的API密钥是否正确。"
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
