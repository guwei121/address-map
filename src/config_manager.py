"""
配置管理器模块

负责加载、验证和管理应用程序配置。
"""

import json
import os
from typing import Any, Optional


class ConfigManager:
    """配置管理器类
    
    管理应用程序配置，包括加载、验证和访问配置值。
    """
    
    DEFAULT_CONFIG = {
        "geocoding": {
            "service": "amap",
            "api_key": "your_api_key_here",
            "batch_size": 50,
            "retry_attempts": 3,
            "timeout": 10
        },
        "excel": {
            "address_column": "地址",
            "sheet_name": 0,
            "skip_empty": True
        },
        "heatmap": {
            "initial_zoom": 12,
            "radius": 15,
            "blur": 25,
            "min_opacity": 0.5
        },
        "output": {
            "excel_path": "output/processed_addresses.xlsx",
            "map_path": "output/heatmap.html"
        },
        "logging": {
            "level": "INFO",
            "file": "logs/processing.log"
        }
    }
    
    def __init__(self, config_path: str = "config.json"):
        """初始化配置管理器
        
        Args:
            config_path: 配置文件路径，默认为 "config.json"
        """
        self.config_path = config_path
        self.config = self.load_config()
    
    def load_config(self) -> dict:
        """加载配置文件，如果不存在则创建默认配置
        
        Returns:
            配置字典
        """
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                return config
            except json.JSONDecodeError as e:
                raise ValueError(f"配置文件格式错误: {e}")
            except Exception as e:
                raise IOError(f"无法读取配置文件: {e}")
        else:
            # 创建默认配置文件
            self._create_default_config()
            return self.DEFAULT_CONFIG.copy()
    
    def _create_default_config(self):
        """创建默认配置文件"""
        try:
            # 确保目录存在
            config_dir = os.path.dirname(self.config_path)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.DEFAULT_CONFIG, f, ensure_ascii=False, indent=4)
        except Exception as e:
            raise IOError(f"无法创建默认配置文件: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值
        
        支持使用点号分隔的键路径，例如 "geocoding.api_key"
        
        Args:
            key: 配置键，支持嵌套键（用点号分隔）
            default: 默认值，当键不存在时返回
            
        Returns:
            配置值，如果不存在则返回默认值
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def validate_config(self) -> bool:
        """验证配置参数的有效性
        
        Returns:
            如果配置有效返回 True，否则抛出 ValueError
            
        Raises:
            ValueError: 当配置参数无效时
        """
        # 验证必需的顶级键
        required_keys = ["geocoding", "excel", "heatmap", "output", "logging"]
        for key in required_keys:
            if key not in self.config:
                raise ValueError(f"缺少必需的配置节: {key}")
        
        # 验证 geocoding 配置
        geocoding = self.config.get("geocoding", {})
        if not isinstance(geocoding.get("batch_size"), int) or geocoding.get("batch_size") <= 0:
            raise ValueError("geocoding.batch_size 必须是正整数")
        
        # 支持新格式（services数组）和旧格式（直接配置）
        services = geocoding.get("services")
        if services:
            # 新格式：验证services数组
            if not isinstance(services, list) or len(services) == 0:
                raise ValueError("geocoding.services 必须是非空数组")
            
            # 验证至少有一个启用的服务
            enabled_services = [s for s in services if s.get("enabled", False)]
            if not enabled_services:
                raise ValueError("至少需要启用一个地理编码服务")
            
            # 验证每个服务的配置
            for service in services:
                if not service.get("api_key") or service.get("api_key") == "your_api_key_here":
                    service_name = service.get("name", "unknown")
                    raise ValueError(f"服务 {service_name} 的 api_key 未配置或使用默认占位符")
        else:
            # 旧格式：验证直接配置
            if not isinstance(geocoding.get("retry_attempts"), int) or geocoding.get("retry_attempts") < 0:
                raise ValueError("geocoding.retry_attempts 必须是非负整数")
            
            if not isinstance(geocoding.get("timeout"), (int, float)) or geocoding.get("timeout") <= 0:
                raise ValueError("geocoding.timeout 必须是正数")
            
            api_key = geocoding.get("api_key", "")
            if not api_key or api_key == "your_api_key_here":
                raise ValueError("geocoding.api_key 未配置或使用默认占位符")
        
        # 验证 excel 配置
        excel = self.config.get("excel", {})
        if not isinstance(excel.get("address_column"), str) or not excel.get("address_column"):
            raise ValueError("excel.address_column 必须是非空字符串")
        
        sheet_name = excel.get("sheet_name")
        if not isinstance(sheet_name, (int, str)):
            raise ValueError("excel.sheet_name 必须是整数或字符串")
        
        if isinstance(sheet_name, int) and sheet_name < 0:
            raise ValueError("excel.sheet_name 作为索引时必须是非负整数")
        
        # 验证 heatmap 配置
        heatmap = self.config.get("heatmap", {})
        if not isinstance(heatmap.get("initial_zoom"), int) or not (1 <= heatmap.get("initial_zoom") <= 18):
            raise ValueError("heatmap.initial_zoom 必须是 1-18 之间的整数")
        
        if not isinstance(heatmap.get("radius"), (int, float)) or heatmap.get("radius") <= 0:
            raise ValueError("heatmap.radius 必须是正数")
        
        if not isinstance(heatmap.get("blur"), (int, float)) or heatmap.get("blur") <= 0:
            raise ValueError("heatmap.blur 必须是正数")
        
        min_opacity = heatmap.get("min_opacity")
        if not isinstance(min_opacity, (int, float)) or not (0 <= min_opacity <= 1):
            raise ValueError("heatmap.min_opacity 必须是 0-1 之间的数值")
        
        # 验证 output 配置
        output = self.config.get("output", {})
        if not isinstance(output.get("excel_path"), str) or not output.get("excel_path"):
            raise ValueError("output.excel_path 必须是非空字符串")
        
        if not isinstance(output.get("map_path"), str) or not output.get("map_path"):
            raise ValueError("output.map_path 必须是非空字符串")
        
        # 验证 logging 配置
        logging = self.config.get("logging", {})
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if logging.get("level") not in valid_levels:
            raise ValueError(f"logging.level 必须是以下之一: {', '.join(valid_levels)}")
        
        if not isinstance(logging.get("file"), str) or not logging.get("file"):
            raise ValueError("logging.file 必须是非空字符串")
        
        return True
