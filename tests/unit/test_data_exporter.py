"""
数据导出器单元测试
"""

import pytest
import pandas as pd
import os
from datetime import datetime
from src.data_exporter import DataExporter
from src.models import Address


@pytest.fixture
def sample_config():
    """示例配置"""
    return {
        'output': {
            'excel_path': 'output/test_export.xlsx',
            'map_path': 'output/test_map.html'
        }
    }


@pytest.fixture
def sample_addresses():
    """示例地址列表"""
    return [
        Address(
            original="北京市朝阳区",
            standardized="北京市朝阳区",
            latitude=39.9042,
            longitude=116.4074,
            confidence=0.95,
            formatted="北京市朝阳区",
            status="success",
            error_message="",
            processed_at=datetime(2024, 1, 15, 10, 30, 0)
        ),
        Address(
            original="上海市浦东新区",
            standardized="上海市浦东新区",
            latitude=31.2304,
            longitude=121.4737,
            confidence=0.90,
            formatted="上海市浦东新区",
            status="success",
            error_message="",
            processed_at=datetime(2024, 1, 15, 10, 30, 5)
        ),
        Address(
            original="无效地址",
            standardized="",
            latitude=None,
            longitude=None,
            confidence=0.0,
            formatted="",
            status="failed",
            error_message="地理编码失败",
            processed_at=datetime(2024, 1, 15, 10, 30, 10)
        )
    ]


class TestDataExporter:
    """测试DataExporter类"""
    
    def test_init(self, sample_config):
        """测试初始化"""
        exporter = DataExporter(sample_config)
        assert exporter.config == sample_config
        assert exporter.output_config == sample_config['output']
    
    def test_prepare_output_dataframe(self, sample_config, sample_addresses):
        """测试准备输出DataFrame"""
        exporter = DataExporter(sample_config)
        df = exporter.prepare_output_dataframe(sample_addresses)
        
        # 验证DataFrame结构
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        
        # 验证列名
        expected_columns = ['原始地址', '标准化地址', '纬度', '经度', '置信度', 
                          '格式化地址', '状态', '错误信息', '处理时间']
        assert list(df.columns) == expected_columns
        
        # 验证第一行数据
        assert df.iloc[0]['原始地址'] == "北京市朝阳区"
        assert df.iloc[0]['标准化地址'] == "北京市朝阳区"
        assert df.iloc[0]['纬度'] == 39.9042
        assert df.iloc[0]['经度'] == 116.4074
        assert df.iloc[0]['置信度'] == 0.95
        assert df.iloc[0]['状态'] == "success"
        
        # 验证失败的地址
        assert df.iloc[2]['状态'] == "failed"
        assert df.iloc[2]['错误信息'] == "地理编码失败"
        assert pd.isna(df.iloc[2]['纬度'])
        assert pd.isna(df.iloc[2]['经度'])
    
    def test_prepare_output_dataframe_empty_list(self, sample_config):
        """测试空地址列表"""
        exporter = DataExporter(sample_config)
        df = exporter.prepare_output_dataframe([])
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0
    
    def test_export_to_excel_success(self, sample_config, sample_addresses, tmp_path):
        """测试成功导出Excel"""
        exporter = DataExporter(sample_config)
        df = exporter.prepare_output_dataframe(sample_addresses)
        
        # 使用临时路径
        output_path = tmp_path / "test_output.xlsx"
        exporter.export_to_excel(df, str(output_path))
        
        # 验证文件已创建
        assert output_path.exists()
        
        # 验证文件内容
        df_read = pd.read_excel(output_path)
        assert len(df_read) == 3
        assert list(df_read.columns) == list(df.columns)
    
    def test_export_to_excel_with_default_path(self, sample_config, sample_addresses):
        """测试使用默认路径导出"""
        exporter = DataExporter(sample_config)
        df = exporter.prepare_output_dataframe(sample_addresses)
        
        # 使用配置中的默认路径
        exporter.export_to_excel(df)
        
        # 验证文件已创建
        default_path = sample_config['output']['excel_path']
        assert os.path.exists(default_path)
        
        # 清理
        if os.path.exists(default_path):
            os.remove(default_path)
    
    def test_export_to_excel_empty_dataframe(self, sample_config):
        """测试导出空DataFrame"""
        exporter = DataExporter(sample_config)
        df = pd.DataFrame()
        
        with pytest.raises(ValueError, match="无法导出空的DataFrame"):
            exporter.export_to_excel(df)
    
    def test_export_to_excel_none_dataframe(self, sample_config):
        """测试导出None"""
        exporter = DataExporter(sample_config)
        
        with pytest.raises(ValueError, match="无法导出空的DataFrame"):
            exporter.export_to_excel(None)
    
    def test_export_creates_directory(self, sample_config, sample_addresses, tmp_path):
        """测试自动创建输出目录"""
        exporter = DataExporter(sample_config)
        df = exporter.prepare_output_dataframe(sample_addresses)
        
        # 使用不存在的目录路径
        output_path = tmp_path / "new_dir" / "subdir" / "output.xlsx"
        exporter.export_to_excel(df, str(output_path))
        
        # 验证目录和文件都已创建
        assert output_path.parent.exists()
        assert output_path.exists()
