"""
坐标系转换器模块

支持中国常用坐标系之间的转换：
- GCJ-02 (火星坐标系) - 高德地图、腾讯地图使用
- BD-09 (百度坐标系) - 百度地图使用
- WGS-84 (国际标准) - GPS原始坐标
"""

import math
from typing import Tuple


class CoordConverter:
    """坐标系转换器类
    
    提供中国常用坐标系之间的转换功能。
    """
    
    # 常量定义
    X_PI = math.pi * 3000.0 / 180.0
    PI = math.pi
    A = 6378245.0  # 长半轴
    EE = 0.00669342162296594323  # 偏心率平方
    
    @staticmethod
    def bd09_to_gcj02(bd_lon: float, bd_lat: float) -> Tuple[float, float]:
        """百度坐标系(BD-09)转火星坐标系(GCJ-02)
        
        Args:
            bd_lon: 百度坐标经度
            bd_lat: 百度坐标纬度
            
        Returns:
            (gcj_lon, gcj_lat): 火星坐标系经纬度
        """
        x = bd_lon - 0.0065
        y = bd_lat - 0.006
        z = math.sqrt(x * x + y * y) - 0.00002 * math.sin(y * CoordConverter.X_PI)
        theta = math.atan2(y, x) - 0.000003 * math.cos(x * CoordConverter.X_PI)
        gcj_lon = z * math.cos(theta)
        gcj_lat = z * math.sin(theta)
        return (gcj_lon, gcj_lat)
    
    @staticmethod
    def gcj02_to_bd09(gcj_lon: float, gcj_lat: float) -> Tuple[float, float]:
        """火星坐标系(GCJ-02)转百度坐标系(BD-09)
        
        Args:
            gcj_lon: 火星坐标经度
            gcj_lat: 火星坐标纬度
            
        Returns:
            (bd_lon, bd_lat): 百度坐标系经纬度
        """
        z = math.sqrt(gcj_lon * gcj_lon + gcj_lat * gcj_lat) + 0.00002 * math.sin(gcj_lat * CoordConverter.X_PI)
        theta = math.atan2(gcj_lat, gcj_lon) + 0.000003 * math.cos(gcj_lon * CoordConverter.X_PI)
        bd_lon = z * math.cos(theta) + 0.0065
        bd_lat = z * math.sin(theta) + 0.006
        return (bd_lon, bd_lat)
    
    @staticmethod
    def wgs84_to_gcj02(wgs_lon: float, wgs_lat: float) -> Tuple[float, float]:
        """WGS-84转火星坐标系(GCJ-02)
        
        Args:
            wgs_lon: WGS-84经度
            wgs_lat: WGS-84纬度
            
        Returns:
            (gcj_lon, gcj_lat): 火星坐标系经纬度
        """
        if CoordConverter._out_of_china(wgs_lon, wgs_lat):
            return (wgs_lon, wgs_lat)
        
        dlat = CoordConverter._transform_lat(wgs_lon - 105.0, wgs_lat - 35.0)
        dlon = CoordConverter._transform_lon(wgs_lon - 105.0, wgs_lat - 35.0)
        radlat = wgs_lat / 180.0 * CoordConverter.PI
        magic = math.sin(radlat)
        magic = 1 - CoordConverter.EE * magic * magic
        sqrtmagic = math.sqrt(magic)
        dlat = (dlat * 180.0) / ((CoordConverter.A * (1 - CoordConverter.EE)) / (magic * sqrtmagic) * CoordConverter.PI)
        dlon = (dlon * 180.0) / (CoordConverter.A / sqrtmagic * math.cos(radlat) * CoordConverter.PI)
        gcj_lat = wgs_lat + dlat
        gcj_lon = wgs_lon + dlon
        return (gcj_lon, gcj_lat)
    
    @staticmethod
    def gcj02_to_wgs84(gcj_lon: float, gcj_lat: float) -> Tuple[float, float]:
        """火星坐标系(GCJ-02)转WGS-84
        
        使用迭代法进行转换，精度较高。
        
        Args:
            gcj_lon: 火星坐标经度
            gcj_lat: 火星坐标纬度
            
        Returns:
            (wgs_lon, wgs_lat): WGS-84经纬度
        """
        if CoordConverter._out_of_china(gcj_lon, gcj_lat):
            return (gcj_lon, gcj_lat)
        
        dlat = CoordConverter._transform_lat(gcj_lon - 105.0, gcj_lat - 35.0)
        dlon = CoordConverter._transform_lon(gcj_lon - 105.0, gcj_lat - 35.0)
        radlat = gcj_lat / 180.0 * CoordConverter.PI
        magic = math.sin(radlat)
        magic = 1 - CoordConverter.EE * magic * magic
        sqrtmagic = math.sqrt(magic)
        dlat = (dlat * 180.0) / ((CoordConverter.A * (1 - CoordConverter.EE)) / (magic * sqrtmagic) * CoordConverter.PI)
        dlon = (dlon * 180.0) / (CoordConverter.A / sqrtmagic * math.cos(radlat) * CoordConverter.PI)
        mglat = gcj_lat + dlat
        mglon = gcj_lon + dlon
        wgs_lat = gcj_lat * 2 - mglat
        wgs_lon = gcj_lon * 2 - mglon
        return (wgs_lon, wgs_lat)
    
    @staticmethod
    def bd09_to_wgs84(bd_lon: float, bd_lat: float) -> Tuple[float, float]:
        """百度坐标系(BD-09)转WGS-84
        
        先转换为GCJ-02，再转换为WGS-84。
        
        Args:
            bd_lon: 百度坐标经度
            bd_lat: 百度坐标纬度
            
        Returns:
            (wgs_lon, wgs_lat): WGS-84经纬度
        """
        gcj_lon, gcj_lat = CoordConverter.bd09_to_gcj02(bd_lon, bd_lat)
        return CoordConverter.gcj02_to_wgs84(gcj_lon, gcj_lat)
    
    @staticmethod
    def wgs84_to_bd09(wgs_lon: float, wgs_lat: float) -> Tuple[float, float]:
        """WGS-84转百度坐标系(BD-09)
        
        先转换为GCJ-02，再转换为BD-09。
        
        Args:
            wgs_lon: WGS-84经度
            wgs_lat: WGS-84纬度
            
        Returns:
            (bd_lon, bd_lat): 百度坐标系经纬度
        """
        gcj_lon, gcj_lat = CoordConverter.wgs84_to_gcj02(wgs_lon, wgs_lat)
        return CoordConverter.gcj02_to_bd09(gcj_lon, gcj_lat)
    
    @staticmethod
    def _out_of_china(lon: float, lat: float) -> bool:
        """判断坐标是否在中国境外
        
        Args:
            lon: 经度
            lat: 纬度
            
        Returns:
            True表示在中国境外，False表示在中国境内
        """
        return not (73.66 < lon < 135.05 and 3.86 < lat < 53.55)
    
    @staticmethod
    def _transform_lat(lon: float, lat: float) -> float:
        """纬度转换辅助函数"""
        ret = -100.0 + 2.0 * lon + 3.0 * lat + 0.2 * lat * lat + \
              0.1 * lon * lat + 0.2 * math.sqrt(abs(lon))
        ret += (20.0 * math.sin(6.0 * lon * CoordConverter.PI) + 20.0 *
                math.sin(2.0 * lon * CoordConverter.PI)) * 2.0 / 3.0
        ret += (20.0 * math.sin(lat * CoordConverter.PI) + 40.0 *
                math.sin(lat / 3.0 * CoordConverter.PI)) * 2.0 / 3.0
        ret += (160.0 * math.sin(lat / 12.0 * CoordConverter.PI) + 320 *
                math.sin(lat * CoordConverter.PI / 30.0)) * 2.0 / 3.0
        return ret
    
    @staticmethod
    def _transform_lon(lon: float, lat: float) -> float:
        """经度转换辅助函数"""
        ret = 300.0 + lon + 2.0 * lat + 0.1 * lon * lon + \
              0.1 * lon * lat + 0.1 * math.sqrt(abs(lon))
        ret += (20.0 * math.sin(6.0 * lon * CoordConverter.PI) + 20.0 *
                math.sin(2.0 * lon * CoordConverter.PI)) * 2.0 / 3.0
        ret += (20.0 * math.sin(lon * CoordConverter.PI) + 40.0 *
                math.sin(lon / 3.0 * CoordConverter.PI)) * 2.0 / 3.0
        ret += (150.0 * math.sin(lon / 12.0 * CoordConverter.PI) + 300.0 *
                math.sin(lon / 30.0 * CoordConverter.PI)) * 2.0 / 3.0
        return ret
