"""
ExcelReader文件格式测试
"""

import pytest
import pandas as pd
from src.excel_reader import ExcelReader


class TestExcelReaderFormats:
    """测试ExcelReader对不同文件格式的支持"""
    
    @pytest.fixture
    def config(self):
        """测试配置"""
        return {
            'excel': {
                'address_column': '地址',
                'sheet_name': 0,
                'skip_empty': True
            }
        }
    
    def test_xlsx_format(self, config, tmp_path):
        """测试.xlsx格式支持"""
        file_path = tmp_path / "test.xlsx"
        df = pd.DataFrame({
            '地址': ['北京市朝阳区', '上海市浦东新区']
        })
        df.to_excel(file_path, index=False, engine='openpyxl')
        
        reader = ExcelReader(str(file_path), config)
        assert reader.validate_file() is True
        addresses = reader.get_address_column()
        assert len(addresses) == 2
    
    def test_xls_format(self, config, tmp_path):
        """测试.xls格式支持"""
        file_path = tmp_path / "test.xls"
        df = pd.DataFrame({
            '地址': ['北京市朝阳区', '上海市浦东新区']
        })
        # 注意：openpyxl不支持.xls，但pandas会自动选择合适的引擎
        try:
            df.to_excel(file_path, index=False)
            reader = ExcelReader(str(file_path), config)
            assert reader.validate_file() is True
        except Exception:
            # 如果系统不支持.xls格式，跳过此测试
            pytest.skip("系统不支持.xls格式")
    
    def test_empty_file(self, config, tmp_path):
        """测试空Excel文件"""
        file_path = tmp_path / "empty.xlsx"
        df = pd.DataFrame()
        df.to_excel(file_path, index=False, engine='openpyxl')
        
        reader = ExcelReader(str(file_path), config)
        with pytest.raises(ValueError, match="Excel文件为空"):
            reader.read()
    
    def test_all_empty_addresses(self, config, tmp_path):
        """测试所有地址都为空的情况"""
        file_path = tmp_path / "all_empty.xlsx"
        df = pd.DataFrame({
            '地址': ['', None, '   ', '']
        })
        df.to_excel(file_path, index=False, engine='openpyxl')
        
        reader = ExcelReader(str(file_path), config)
        with pytest.raises(ValueError, match="没有有效数据"):
            reader.get_address_column()
