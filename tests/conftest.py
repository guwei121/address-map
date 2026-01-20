"""共享测试fixtures"""
import pytest
import os
import tempfile
from pathlib import Path


@pytest.fixture
def temp_dir():
    """创建临时目录用于测试"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_config():
    """提供测试用的配置对象"""
    return {
        "geocoding": {
            "service": "amap",
            "api_key": "test_api_key",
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
