"""
热力图可视化器模块

负责生成交互式地图和热力图可视化。
"""

import folium
from folium.plugins import HeatMap
import pandas as pd
from typing import Optional, List, Tuple
import os


class HeatmapVisualizer:
    """热力图可视化器类
    
    使用folium创建交互式地图和热力图层。
    """
    
    def __init__(self, config: dict):
        """初始化热力图可视化器
        
        Args:
            config: 配置字典，包含热力图相关配置
        """
        self.config = config
        self.heatmap_config = config.get('heatmap', {})
        
        # 加载热力图配置参数
        self.initial_zoom = self.heatmap_config.get('initial_zoom', 12)
        self.radius = self.heatmap_config.get('radius', 15)
        self.blur = self.heatmap_config.get('blur', 25)
        self.min_opacity = self.heatmap_config.get('min_opacity', 0.5)
        self.max_zoom = 18  # 最大缩放级别
    
    def create_heatmap(self, coordinates: pd.DataFrame) -> folium.Map:
        """创建热力图
        
        Args:
            coordinates: DataFrame包含lat, lon列，可选weight列
            
        Returns:
            folium.Map对象
            
        Raises:
            ValueError: 当坐标数据无效时
        """
        if coordinates is None or coordinates.empty:
            raise ValueError("坐标数据为空，无法创建热力图")
        
        # 验证必需的列
        if 'lat' not in coordinates.columns or 'lon' not in coordinates.columns:
            raise ValueError("坐标数据必须包含 'lat' 和 'lon' 列")
        
        # 过滤无效坐标
        valid_coords = coordinates.dropna(subset=['lat', 'lon'])
        
        # 验证坐标范围
        valid_coords = valid_coords[
            (valid_coords['lat'] >= -90) & (valid_coords['lat'] <= 90) &
            (valid_coords['lon'] >= -180) & (valid_coords['lon'] <= 180)
        ]
        
        if valid_coords.empty:
            raise ValueError("没有有效的坐标数据")
        
        # 计算地图中心点
        center_lat = valid_coords['lat'].mean()
        center_lon = valid_coords['lon'].mean()
        
        # 自动计算缩放级别（基于坐标范围）
        zoom_level = self._calculate_zoom_level(valid_coords)
        
        # 创建基础地图
        map_obj = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom_level,
            tiles='OpenStreetMap',
            max_zoom=self.max_zoom
        )
        
        # 准备热力图数据
        heat_data = self._prepare_heat_data(valid_coords)
        
        # 添加热力图层
        HeatMap(
            heat_data,
            radius=self.radius,
            blur=self.blur,
            min_opacity=self.min_opacity,
            max_zoom=self.max_zoom
        ).add_to(map_obj)
        
        return map_obj
    
    def _calculate_zoom_level(self, coordinates: pd.DataFrame) -> int:
        """自动计算合适的缩放级别
        
        基于坐标的范围计算合适的缩放级别
        
        Args:
            coordinates: 包含lat和lon列的DataFrame
            
        Returns:
            缩放级别 (1-18)
        """
        lat_range = coordinates['lat'].max() - coordinates['lat'].min()
        lon_range = coordinates['lon'].max() - coordinates['lon'].min()
        
        # 使用最大范围来确定缩放级别
        max_range = max(lat_range, lon_range)
        
        # 根据范围映射到缩放级别
        if max_range > 10:
            return 5
        elif max_range > 5:
            return 6
        elif max_range > 2:
            return 8
        elif max_range > 1:
            return 10
        elif max_range > 0.5:
            return 11
        elif max_range > 0.1:
            return 12
        elif max_range > 0.05:
            return 13
        else:
            return 14
    
    def _prepare_heat_data(self, coordinates: pd.DataFrame) -> List:
        """准备热力图数据
        
        Args:
            coordinates: 包含lat, lon列，可选weight列的DataFrame
            
        Returns:
            热力图数据列表，格式为 [[lat, lon, weight], ...]
        """
        heat_data = []
        
        # 检查是否有权重列
        has_weight = 'weight' in coordinates.columns
        
        for _, row in coordinates.iterrows():
            if has_weight and pd.notna(row['weight']):
                # 使用权重
                heat_data.append([row['lat'], row['lon'], row['weight']])
            else:
                # 不使用权重，默认权重为1
                heat_data.append([row['lat'], row['lon']])
        
        return heat_data
    
    def save_map(self, map_obj: folium.Map, output_path: str):
        """保存地图为HTML文件
        
        Args:
            map_obj: folium.Map对象
            output_path: 输出文件路径
            
        Raises:
            IOError: 当无法保存文件时
        """
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 保存地图
            map_obj.save(output_path)
        except Exception as e:
            raise IOError(f"无法保存地图文件到 {output_path}: {e}")
    
    def add_markers(self, map_obj: folium.Map, locations: List[Tuple[float, float, str]]):
        """添加标记点到地图（可选功能）
        
        Args:
            map_obj: folium.Map对象
            locations: 位置列表，每个元素为 (lat, lon, popup_text) 元组
        """
        for lat, lon, popup_text in locations:
            # 验证坐标有效性
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                folium.Marker(
                    location=[lat, lon],
                    popup=popup_text,
                    icon=folium.Icon(color='red', icon='info-sign')
                ).add_to(map_obj)
