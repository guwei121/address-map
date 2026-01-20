"""
地理编码管理器模块

协调多个地理编码服务和缓存系统，实现服务降级和坐标系转换。
"""

from typing import Optional, Dict, List, Tuple
import pandas as pd
from datetime import datetime

from src.base_geocoder import BaseGeocoder
from src.geocoder import AmapGeocoder
from src.baidu_geocoder import BaiduGeocoder
from src.geocode_cache import GeocodeCache
from src.coord_converter import CoordConverter


class GeocoderManager:
    """地理编码管理器
    
    功能：
    - 管理多个地理编码服务
    - 实现服务降级（主服务失败时尝试备选服务）
    - 集成缓存系统
    - 统一坐标系输出
    - 记录服务使用统计
    """
    
    def __init__(self, config: dict):
        """初始化地理编码管理器
        
        Args:
            config: 配置字典
        """
        self.config = config
        self.services: List[BaseGeocoder] = []
        self.cache: Optional[GeocodeCache] = None
        self.coord_converter = CoordConverter()
        
        # 目标坐标系
        geocoding_config = config.get('geocoding', {})
        self.output_coord_system = geocoding_config.get('output_coord_system', 'GCJ-02')
        
        # 统计信息
        self.stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'service_calls': {},
            'service_successes': {},
            'service_failures': {}
        }
        
        # 加载服务
        self._load_services()
        
        # 初始化缓存
        cache_config = config.get('cache', {})
        if cache_config.get('enabled', True):
            self.cache = GeocodeCache(config)
    
    def _load_services(self):
        """根据配置加载地理编码服务"""
        geocoding_config = self.config.get('geocoding', {})
        
        # 检查是否使用新格式（services列表）
        services_config = geocoding_config.get('services', [])
        
        if services_config:
            # 新格式：services列表
            for service_config in services_config:
                if not service_config.get('enabled', True):
                    continue
                
                service_name = service_config.get('name')
                if service_name == 'amap':
                    try:
                        geocoder = AmapGeocoder(self.config)
                        self.services.append(geocoder)
                        self.stats['service_calls'][service_name] = 0
                        self.stats['service_successes'][service_name] = 0
                        self.stats['service_failures'][service_name] = 0
                    except Exception as e:
                        print(f"警告: 无法初始化高德地图服务: {e}")
                
                elif service_name == 'baidu':
                    try:
                        geocoder = BaiduGeocoder(self.config)
                        self.services.append(geocoder)
                        self.stats['service_calls'][service_name] = 0
                        self.stats['service_successes'][service_name] = 0
                        self.stats['service_failures'][service_name] = 0
                    except Exception as e:
                        print(f"警告: 无法初始化百度地图服务: {e}")
            
            # 按优先级排序
            self._sort_services_by_priority(services_config)
        
        else:
            # 旧格式：只有高德地图
            try:
                geocoder = AmapGeocoder(self.config)
                self.services.append(geocoder)
                self.stats['service_calls']['amap'] = 0
                self.stats['service_successes']['amap'] = 0
                self.stats['service_failures']['amap'] = 0
            except Exception as e:
                print(f"警告: 无法初始化高德地图服务: {e}")
    
    def _sort_services_by_priority(self, services_config: List[Dict]):
        """按优先级排序服务
        
        Args:
            services_config: 服务配置列表
        """
        # 创建服务名称到优先级的映射
        priority_map = {}
        for service_config in services_config:
            name = service_config.get('name')
            priority = service_config.get('priority', 999)
            priority_map[name] = priority
        
        # 按优先级排序（数字越小优先级越高）
        self.services.sort(key=lambda s: priority_map.get(s.get_name(), 999))
    
    def geocode(self, address: str) -> Tuple[Optional[float], Optional[float], float, str]:
        """地理编码单个地址
        
        流程：
        1. 检查精确匹配缓存
        2. 检查相似地址缓存
        3. 尝试主服务
        4. 如果失败，尝试备选服务
        5. 转换坐标系到目标系统
        6. 缓存成功结果
        
        Args:
            address: 要编码的地址字符串
            
        Returns:
            元组 (纬度, 经度, 置信度, 服务名称)
            如果失败返回 (None, None, 0.0, '')
        """
        self.stats['total_requests'] += 1
        
        if not address or not address.strip():
            return (None, None, 0.0, '')
        
        # 步骤1: 检查缓存
        cached_result = self._check_cache(address)
        if cached_result:
            lat, lon, confidence, service = cached_result
            return (lat, lon, confidence, f"{service}(cached)")
        
        # 步骤2: 尝试各个服务
        for service in self.services:
            result = self._try_service(service, address)
            if result:
                # 步骤3: 转换坐标系
                converted_result = self._convert_coordinates(result)
                
                # 步骤4: 缓存结果
                self._cache_result(address, converted_result)
                
                return (
                    converted_result['latitude'],
                    converted_result['longitude'],
                    converted_result['confidence'],
                    converted_result['service']
                )
        
        # 所有服务都失败
        return (None, None, 0.0, '')
    
    def _check_cache(self, address: str) -> Optional[Tuple[float, float, float, str]]:
        """检查缓存（精确和相似匹配）
        
        Args:
            address: 查询地址
            
        Returns:
            (纬度, 经度, 置信度, 服务名称) 或 None
        """
        if not self.cache:
            return None
        
        # 精确匹配
        result = self.cache.get(address)
        if result:
            self.stats['cache_hits'] += 1
            return (
                result['latitude'],
                result['longitude'],
                result['confidence'],
                result['service']
            )
        
        # 相似度匹配
        result = self.cache.find_similar(address)
        if result:
            self.stats['cache_hits'] += 1
            return (
                result['latitude'],
                result['longitude'],
                result['confidence'],
                result['service']
            )
        
        return None
    
    def _try_service(self, service: BaseGeocoder, address: str) -> Optional[Dict]:
        """尝试使用指定服务进行地理编码
        
        Args:
            service: 地理编码服务
            address: 地址字符串
            
        Returns:
            地理编码结果字典，失败返回None
        """
        service_name = service.get_name()
        self.stats['service_calls'][service_name] += 1
        
        try:
            result = service.geocode(address)
            
            if result:
                self.stats['service_successes'][service_name] += 1
                result['service'] = service_name
                return result
            else:
                self.stats['service_failures'][service_name] += 1
                return None
                
        except Exception as e:
            self.stats['service_failures'][service_name] += 1
            print(f"警告: {service_name} 服务调用失败: {e}")
            return None
    
    def _convert_coordinates(self, result: Dict) -> Dict:
        """转换坐标系到目标系统
        
        Args:
            result: 地理编码结果
            
        Returns:
            转换后的结果
        """
        source_system = result.get('coord_system', 'GCJ-02')
        
        # 如果已经是目标坐标系，直接返回
        if source_system == self.output_coord_system:
            return result
        
        lat = result['latitude']
        lon = result['longitude']
        
        try:
            # 转换坐标
            if source_system == 'BD-09' and self.output_coord_system == 'GCJ-02':
                lon, lat = self.coord_converter.bd09_to_gcj02(lon, lat)
            elif source_system == 'BD-09' and self.output_coord_system == 'WGS-84':
                lon, lat = self.coord_converter.bd09_to_wgs84(lon, lat)
            elif source_system == 'GCJ-02' and self.output_coord_system == 'BD-09':
                lon, lat = self.coord_converter.gcj02_to_bd09(lon, lat)
            elif source_system == 'GCJ-02' and self.output_coord_system == 'WGS-84':
                lon, lat = self.coord_converter.gcj02_to_wgs84(lon, lat)
            elif source_system == 'WGS-84' and self.output_coord_system == 'GCJ-02':
                lon, lat = self.coord_converter.wgs84_to_gcj02(lon, lat)
            elif source_system == 'WGS-84' and self.output_coord_system == 'BD-09':
                lon, lat = self.coord_converter.wgs84_to_bd09(lon, lat)
            
            # 更新结果
            result['latitude'] = lat
            result['longitude'] = lon
            result['coord_system'] = self.output_coord_system
            
        except Exception as e:
            print(f"警告: 坐标系转换失败 ({source_system} -> {self.output_coord_system}): {e}")
            # 转换失败，使用原始坐标
        
        return result
    
    def _cache_result(self, address: str, result: Dict):
        """缓存成功的地理编码结果
        
        Args:
            address: 地址字符串
            result: 地理编码结果
        """
        if self.cache:
            self.cache.set(address, result)
    
    def geocode_batch(self, addresses: pd.Series) -> pd.DataFrame:
        """批量地理编码
        
        Args:
            addresses: pandas Series，包含要编码的地址
            
        Returns:
            DataFrame，包含地理编码结果
        """
        results = []
        
        for idx, address in enumerate(addresses):
            lat, lon, confidence, service = self.geocode(address)
            
            if lat is not None and lon is not None:
                result = {
                    'latitude': lat,
                    'longitude': lon,
                    'confidence': confidence,
                    'service': service,
                    'status': 'success',
                    'error_message': ''
                }
            else:
                result = {
                    'latitude': None,
                    'longitude': None,
                    'confidence': 0.0,
                    'service': '',
                    'status': 'failed',
                    'error_message': '无法找到该地址的地理坐标'
                }
            
            results.append(result)
        
        return pd.DataFrame(results)
    
    def get_statistics(self) -> Dict:
        """获取统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            'total_requests': self.stats['total_requests'],
            'cache_hits': self.stats['cache_hits'],
            'cache_hit_rate': 0.0,
            'services': {}
        }
        
        # 计算缓存命中率
        if self.stats['total_requests'] > 0:
            stats['cache_hit_rate'] = self.stats['cache_hits'] / self.stats['total_requests']
        
        # 服务统计
        for service_name in self.stats['service_calls'].keys():
            calls = self.stats['service_calls'][service_name]
            successes = self.stats['service_successes'][service_name]
            failures = self.stats['service_failures'][service_name]
            
            success_rate = successes / calls if calls > 0 else 0.0
            
            stats['services'][service_name] = {
                'calls': calls,
                'successes': successes,
                'failures': failures,
                'success_rate': success_rate
            }
        
        # 缓存统计
        if self.cache:
            stats['cache'] = self.cache.get_statistics()
        
        return stats
