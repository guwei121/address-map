"""
Excel读取器模块

负责读取和解析Excel文件中的地址数据
"""

import os
from typing import Optional, Union
import pandas as pd


class ExcelReader:
    """Excel读取器类
    
    用于读取Excel文件并提取地址列数据
    """
    
    def __init__(self, file_path: str, config: dict):
        """初始化Excel读取器
        
        Args:
            file_path: Excel文件路径
            config: 配置字典，包含excel相关配置
        """
        self.file_path = file_path
        self.config = config
        self.address_column = config.get('excel', {}).get('address_column', '地址')
        self.sheet_name = config.get('excel', {}).get('sheet_name', 0)
        self.skip_empty = config.get('excel', {}).get('skip_empty', True)
    
    def validate_file(self) -> bool:
        """验证文件是否存在且格式正确
        
        Returns:
            如果文件有效返回 True
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式无效
        """
        # 检查文件是否存在
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"文件不存在: {self.file_path}")
        
        # 检查文件扩展名
        _, ext = os.path.splitext(self.file_path)
        if ext.lower() not in ['.xlsx', '.xls']:
            raise ValueError(f"不支持的文件格式: {ext}，仅支持 .xlsx 和 .xls 格式")
        
        # 检查文件是否可读
        if not os.access(self.file_path, os.R_OK):
            raise PermissionError(f"无法读取文件: {self.file_path}")
        
        return True
    
    def read(self) -> pd.DataFrame:
        """读取Excel文件并返回DataFrame
        
        Returns:
            包含Excel数据的DataFrame
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式无效或读取失败
            Exception: 其他读取错误
        """
        # 验证文件
        self.validate_file()
        
        try:
            # 读取Excel文件
            df = pd.read_excel(
                self.file_path,
                sheet_name=self.sheet_name,
                engine='openpyxl' if self.file_path.endswith('.xlsx') else None
            )
            
            # 检查DataFrame是否为空
            if df.empty:
                raise ValueError(f"Excel文件为空: {self.file_path}")
            
            return df
            
        except ValueError as e:
            # 可能是工作表不存在或其他值错误
            if "Worksheet" in str(e) or "sheet" in str(e).lower():
                raise ValueError(f"指定的工作表不存在: {self.sheet_name}")
            raise
        except Exception as e:
            raise Exception(f"读取Excel文件失败: {str(e)}")
    
    def get_address_column(self, df: Optional[pd.DataFrame] = None) -> pd.Series:
        """提取地址列
        
        Args:
            df: DataFrame对象，如果为None则自动读取文件
            
        Returns:
            包含地址数据的Series
            
        Raises:
            ValueError: 地址列不存在或为空
        """
        # 如果没有提供DataFrame，则读取文件
        if df is None:
            df = self.read()
        
        # 检查地址列是否存在
        if self.address_column not in df.columns:
            raise ValueError(
                f"地址列 '{self.address_column}' 不存在。"
                f"可用的列: {', '.join(df.columns)}"
            )
        
        # 提取地址列
        address_series = df[self.address_column]
        
        # 如果配置要求跳过空值，则过滤
        if self.skip_empty:
            # 过滤空值和空字符串
            address_series = address_series.dropna()
            address_series = address_series[address_series.astype(str).str.strip() != '']
        
        # 检查过滤后是否还有数据
        if address_series.empty:
            raise ValueError(f"地址列 '{self.address_column}' 中没有有效数据")
        
        # 重置索引以确保连续性
        address_series = address_series.reset_index(drop=True)
        
        return address_series
