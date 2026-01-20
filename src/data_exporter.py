"""
数据导出器模块

负责将处理后的地址数据导出为Excel文件。
"""

import os
import pandas as pd
from typing import List, Optional
from datetime import datetime

from src.models import Address


class DataExporter:
    """数据导出器类
    
    负责将处理后的地址数据导出为Excel格式。
    """
    
    def __init__(self, config: dict):
        """初始化数据导出器
        
        Args:
            config: 配置字典，包含输出路径等配置
        """
        self.config = config
        self.output_config = config.get('output', {})
    
    def prepare_output_dataframe(self,
                                  addresses: List[Address]) -> pd.DataFrame:
        """准备输出数据结构
        
        将Address对象列表转换为包含所有必需列的DataFrame。
        
        Args:
            addresses: Address对象列表
            
        Returns:
            包含所有输出列的DataFrame
        """
        # 提取所有字段到字典列表
        data = []
        for addr in addresses:
            row = {
                '原始地址': addr.original,
                '标准化地址': addr.standardized,
                '纬度': addr.latitude,
                '经度': addr.longitude,
                '置信度': addr.confidence,
                '格式化地址': addr.formatted,
                '状态': addr.status,
                '错误信息': addr.error_message,
                '处理时间': addr.processed_at.strftime('%Y-%m-%d %H:%M:%S') if addr.processed_at else ''
            }
            data.append(row)
        
        # 创建DataFrame
        df = pd.DataFrame(data)
        
        return df
    
    def export_to_excel(self, df: pd.DataFrame, output_path: Optional[str] = None):
        """导出DataFrame到Excel文件
        
        Args:
            df: 要导出的DataFrame
            output_path: 输出文件路径，如果为None则使用配置中的路径
            
        Raises:
            PermissionError: 当没有写入权限时
            OSError: 当磁盘空间不足或其他IO错误时
            ValueError: 当DataFrame为空时
        """
        if df is None or df.empty:
            raise ValueError("无法导出空的DataFrame")
        
        # 确定输出路径
        if output_path is None:
            output_path = self.output_config.get('excel_path', 'output/processed_addresses.xlsx')
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            try:
                os.makedirs(output_dir, exist_ok=True)
            except PermissionError:
                raise PermissionError(f"没有权限创建目录: {output_dir}")
            except OSError as e:
                raise OSError(f"创建输出目录失败: {e}")
        
        # 导出到Excel
        try:
            df.to_excel(output_path, index=False, engine='openpyxl')
        except PermissionError:
            raise PermissionError(f"没有权限写入文件: {output_path}")
        except OSError as e:
            # 检查是否是磁盘空间不足
            if "No space left on device" in str(e) or "Disk full" in str(e):
                raise OSError(f"磁盘空间不足，无法写入文件: {output_path}")
            else:
                raise OSError(f"写入Excel文件失败: {e}")
        except Exception as e:
            raise Exception(f"导出Excel时发生未知错误: {e}")
