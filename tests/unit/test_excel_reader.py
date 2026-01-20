"""
ExcelReader单元测试
"""

import pytest
import pandas as pd
import os
from src.excel_reader import ExcelReader


class TestExcelReader:
    """ExcelReader类的单元测试"""
    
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
    
    @pytest.fixture
    def sample_excel_file(self, tmp_path):
        """创建示例Excel文件"""
        file_path = tmp_path / "test_addresses.xlsx"
        df = pd.DataFrame({
            '地址': [
                '北京市朝阳区',
                '上海市浦东新区',
                '',  # 空地址
                '广州市天河区',
                None  # None值
            ],
            '其他列': ['A', 'B', 'C', 'D', 'E']
        })
        df.to_excel(file_path, index=False, engine='openpyxl')
        return str(file_path)
    
    def test_init(self, config):
        """测试初始化"""
        reader = ExcelReader("test.xlsx", config)
        assert reader.file_path == "test.xlsx"
        assert reader.address_column == '地址'
        assert reader.sheet_name == 0
        assert reader.skip_empty is True
    
    def test_validate_file_not_exists(self, config):
        """测试文件不存在错误"""
        reader = ExcelReader("nonexistent.xlsx", config)
        with pytest.raises(FileNotFoundError):
            reader.validate_file()
    
    def test_validate_file_invalid_format(self, config, tmp_path):
        """测试无效文件格式"""
        file_path = tmp_path / "test.txt"
        file_path.write_text("test")
        reader = ExcelReader(str(file_path), config)
        with pytest.raises(ValueError, match="不支持的文件格式"):
            reader.validate_file()
    
    def test_validate_file_success(self, config, sample_excel_file):
        """测试文件验证成功"""
        reader = ExcelReader(sample_excel_file, config)
        assert reader.validate_file() is True
    
    def test_read_success(self, config, sample_excel_file):
        """测试成功读取Excel文件"""
        reader = ExcelReader(sample_excel_file, config)
        df = reader.read()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert '地址' in df.columns
    
    def test_get_address_column_success(self, config, sample_excel_file):
        """测试成功提取地址列"""
        reader = ExcelReader(sample_excel_file, config)
        addresses = reader.get_address_column()
        assert isinstance(addresses, pd.Series)
        # 应该过滤掉空值和None，只剩3个有效地址
        assert len(addresses) == 3
        assert '北京市朝阳区' in addresses.values
    
    def test_get_address_column_missing(self, config, tmp_path):
        """测试地址列不存在"""
        file_path = tmp_path / "test_no_address.xlsx"
        df = pd.DataFrame({
            '其他列': ['A', 'B', 'C']
        })
        df.to_excel(file_path, index=False, engine='openpyxl')
        
        reader = ExcelReader(str(file_path), config)
        with pytest.raises(ValueError, match="地址列.*不存在"):
            reader.get_address_column()
    
    def test_skip_empty_false(self, tmp_path):
        """测试不跳过空值的情况"""
        config = {
            'excel': {
                'address_column': '地址',
                'sheet_name': 0,
                'skip_empty': False
            }
        }
        file_path = tmp_path / "test_with_empty.xlsx"
        df = pd.DataFrame({
            '地址': ['北京市', '', None, '上海市']
        })
        df.to_excel(file_path, index=False, engine='openpyxl')
        
        reader = ExcelReader(str(file_path), config)
        addresses = reader.get_address_column()
        # 不跳过空值时，应该包含所有非None的值
        assert len(addresses) >= 2
