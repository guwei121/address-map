"""
ExcelReader多工作表测试
"""

import pytest
import pandas as pd
from src.excel_reader import ExcelReader


class TestExcelReaderMultiSheet:
    """测试ExcelReader的多工作表支持"""
    
    @pytest.fixture
    def multisheet_excel_file(self, tmp_path):
        """创建包含多个工作表的Excel文件"""
        file_path = tmp_path / "test_multisheet.xlsx"
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # 第一个工作表
            df1 = pd.DataFrame({
                '地址': ['北京市朝阳区', '上海市浦东新区']
            })
            df1.to_excel(writer, sheet_name='Sheet1', index=False)
            
            # 第二个工作表
            df2 = pd.DataFrame({
                '地址': ['广州市天河区', '深圳市南山区']
            })
            df2.to_excel(writer, sheet_name='Sheet2', index=False)
            
            # 第三个工作表（命名为"地址数据"）
            df3 = pd.DataFrame({
                '地址': ['杭州市西湖区', '成都市武侯区']
            })
            df3.to_excel(writer, sheet_name='地址数据', index=False)
        
        return str(file_path)
    
    def test_read_first_sheet_by_index(self, multisheet_excel_file):
        """测试按索引读取第一个工作表"""
        config = {
            'excel': {
                'address_column': '地址',
                'sheet_name': 0,
                'skip_empty': True
            }
        }
        reader = ExcelReader(multisheet_excel_file, config)
        df = reader.read()
        addresses = reader.get_address_column(df)
        
        assert len(addresses) == 2
        assert '北京市朝阳区' in addresses.values
        assert '上海市浦东新区' in addresses.values
    
    def test_read_second_sheet_by_index(self, multisheet_excel_file):
        """测试按索引读取第二个工作表"""
        config = {
            'excel': {
                'address_column': '地址',
                'sheet_name': 1,
                'skip_empty': True
            }
        }
        reader = ExcelReader(multisheet_excel_file, config)
        df = reader.read()
        addresses = reader.get_address_column(df)
        
        assert len(addresses) == 2
        assert '广州市天河区' in addresses.values
        assert '深圳市南山区' in addresses.values
    
    def test_read_sheet_by_name(self, multisheet_excel_file):
        """测试按名称读取工作表"""
        config = {
            'excel': {
                'address_column': '地址',
                'sheet_name': '地址数据',
                'skip_empty': True
            }
        }
        reader = ExcelReader(multisheet_excel_file, config)
        df = reader.read()
        addresses = reader.get_address_column(df)
        
        assert len(addresses) == 2
        assert '杭州市西湖区' in addresses.values
        assert '成都市武侯区' in addresses.values
    
    def test_read_nonexistent_sheet(self, multisheet_excel_file):
        """测试读取不存在的工作表"""
        config = {
            'excel': {
                'address_column': '地址',
                'sheet_name': 'NonExistent',
                'skip_empty': True
            }
        }
        reader = ExcelReader(multisheet_excel_file, config)
        with pytest.raises(ValueError, match="工作表不存在"):
            reader.read()
