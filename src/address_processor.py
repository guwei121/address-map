"""
主应用程序模块

协调整个地址处理流程，包括读取、标准化、地理编码、可视化和导出。
"""

import os
from datetime import datetime
from typing import Optional, List
import pandas as pd

from src.config_manager import ConfigManager
from src.process_logger import ProcessLogger
from src.excel_reader import ExcelReader
from src.address_standardizer_enhanced import AddressStandardizerEnhanced
from src.geocoder_manager import GeocoderManager
from src.geocoder import GeocoderAuthenticationFailure
from src.heatmap_visualizer import HeatmapVisualizer
from src.data_exporter import DataExporter
from src.models import Address, ProcessingResult


class AddressProcessor:
    """主应用程序类
    
    协调整个地址处理流程，包括：
    1. 读取Excel文件
    2. 标准化地址
    3. 地理编码
    4. 生成热力图
    5. 导出结果
    
    实现错误恢复机制，部分失败时继续处理。
    """
    
    def __init__(self, config_path: str = "config.json"):
        """初始化主应用程序
        
        Args:
            config_path: 配置文件路径
            
        Raises:
            ValueError: 当配置无效时
            IOError: 当无法加载配置时
        """
        # 加载配置
        self.config_manager = ConfigManager(config_path)
        self.config = self.config_manager.config
        
        # 验证配置
        self.config_manager.validate_config()
        
        # 初始化日志管理器
        self.logger = ProcessLogger(self.config)
        
        # 初始化各个组件
        # 从配置中读取简化级别
        standardization_config = self.config.get('address_standardization', {})
        simplification_level = standardization_config.get('simplification_level', 'moderate')
        self.standardizer = AddressStandardizerEnhanced(
            simplification_level=simplification_level,
            config=self.config
        )
        self.geocoder_manager = None  # 延迟初始化，因为可能会抛出API密钥错误
        self.visualizer = HeatmapVisualizer(self.config)
        self.exporter = DataExporter(self.config)
        
        # 处理结果
        self.addresses: List[Address] = []
        self.processing_result: Optional[ProcessingResult] = None
    
    def process(self, input_file: str, 
                output_excel: Optional[str] = None,
                output_map: Optional[str] = None) -> ProcessingResult:
        """协调整个处理流程
        
        Args:
            input_file: 输入Excel文件路径
            output_excel: 输出Excel文件路径（可选，使用配置中的默认值）
            output_map: 输出地图HTML文件路径（可选，使用配置中的默认值）
            
        Returns:
            ProcessingResult对象，包含处理统计信息
            
        Raises:
            FileNotFoundError: 当输入文件不存在时
            ValueError: 当输入数据无效时
            GeocoderAuthenticationFailure: 当API密钥无效时
        """
        # 记录开始时间
        self.logger.start_processing()
        start_time = datetime.now()
        
        try:
            # 步骤1: 读取Excel文件
            self.logger.log_info(f"正在读取Excel文件: {input_file}")
            addresses_series = self._read_excel(input_file)
            total_count = len(addresses_series)
            self.logger.log_info(f"成功读取 {total_count} 条地址")
            
            # 步骤2: 标准化地址
            self.logger.log_info("开始标准化地址...")
            standardized_series = self._standardize_addresses(addresses_series)
            self.logger.log_info("地址标准化完成")
            
            # 步骤3: 地理编码
            self.logger.log_info("开始地理编码...")
            self._geocode_addresses(addresses_series, standardized_series)
            self.logger.log_info("地理编码完成")
            
            # 计算统计信息
            success_count = sum(1 for addr in self.addresses if addr.status == 'success')
            failed_count = total_count - success_count
            success_rate = success_count / total_count if total_count > 0 else 0
            failed_addresses = [addr for addr in self.addresses if addr.status == 'failed']
            
            # 更新日志统计
            self.logger.update_stats(total=total_count, success=success_count, failed=failed_count)
            
            # 步骤4: 生成热力图（仅使用成功的地址）
            if success_count > 0:
                self.logger.log_info("开始生成热力图...")
                map_path = output_map or self.config.get('output', {}).get('map_path', 'output/heatmap.html')
                self._generate_heatmap(map_path)
                self.logger.log_info(f"热力图已保存到: {map_path}")
            else:
                self.logger.log_warning("没有成功的地理编码结果，跳过热力图生成")
            
            # 步骤5: 导出结果
            self.logger.log_info("开始导出结果...")
            excel_path = output_excel or self.config.get('output', {}).get('excel_path', 'output/processed_addresses.xlsx')
            self._export_results(excel_path)
            self.logger.log_info(f"结果已导出到: {excel_path}")
            
            # 计算处理时间
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()
            average_time = processing_time / total_count if total_count > 0 else 0
            
            # 创建处理结果
            self.processing_result = ProcessingResult(
                total_count=total_count,
                success_count=success_count,
                failed_count=failed_count,
                success_rate=success_rate,
                failed_addresses=failed_addresses,
                processing_time=processing_time,
                average_time=average_time
            )
            
            # 记录结束时间
            self.logger.end_processing()
            
            # 生成并记录报告
            report = self.logger.generate_report()
            
            # 输出缓存和服务统计
            if self.geocoder_manager:
                stats = self.geocoder_manager.get_statistics()
                self.logger.log_info(f"\n=== 地理编码统计 ===")
                self.logger.log_info(f"总请求数: {stats['total_requests']}")
                self.logger.log_info(f"缓存命中数: {stats['cache_hits']}")
                self.logger.log_info(f"缓存命中率: {stats['cache_hit_rate']:.2%}")
                
                self.logger.log_info(f"\n=== 服务使用统计 ===")
                for service_name, service_stats in stats['services'].items():
                    self.logger.log_info(f"{service_name}:")
                    self.logger.log_info(f"  调用次数: {service_stats['calls']}")
                    self.logger.log_info(f"  成功次数: {service_stats['successes']}")
                    self.logger.log_info(f"  失败次数: {service_stats['failures']}")
                    self.logger.log_info(f"  成功率: {service_stats['success_rate']:.2%}")
                
                if 'cache' in stats:
                    cache_stats = stats['cache']
                    self.logger.log_info(f"\n=== 缓存详细统计 ===")
                    self.logger.log_info(f"缓存条目数: {cache_stats['total_entries']}")
                    self.logger.log_info(f"精确命中: {cache_stats['exact_hits']}")
                    self.logger.log_info(f"相似命中: {cache_stats['similar_hits']}")
                    self.logger.log_info(f"缓存大小: {cache_stats['cache_size_mb']:.2f} MB")
            
            return self.processing_result
            
        except GeocoderAuthenticationFailure as e:
            # API密钥错误，立即终止
            self.logger.log_error("API密钥验证失败", e)
            self.logger.end_processing()
            raise
            
        except FileNotFoundError as e:
            self.logger.log_error("文件未找到", e)
            self.logger.end_processing()
            raise
            
        except ValueError as e:
            self.logger.log_error("数据验证错误", e)
            self.logger.end_processing()
            raise
            
        except Exception as e:
            # 其他未预期的错误
            self.logger.log_error("处理过程中发生未知错误", e)
            self.logger.end_processing()
            
            # 尝试保存已处理的数据
            if self.addresses:
                try:
                    self.logger.log_info("尝试保存已处理的数据...")
                    temp_path = f"output/temp_processed_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                    self._export_results(temp_path)
                    self.logger.log_info(f"已处理的数据已保存到: {temp_path}")
                except Exception as save_error:
                    self.logger.log_error("保存临时数据失败", save_error)
            
            raise
    
    def _read_excel(self, file_path: str) -> pd.Series:
        """读取Excel文件并提取地址列
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            包含地址的pandas Series
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式无效或地址列不存在
        """
        try:
            reader = ExcelReader(file_path, self.config)
            addresses = reader.get_address_column()
            return addresses
        except Exception as e:
            self.logger.log_error(f"读取Excel文件失败: {file_path}", e)
            raise
    
    def _standardize_addresses(self, addresses: pd.Series) -> pd.Series:
        """标准化地址
        
        Args:
            addresses: 原始地址Series
            
        Returns:
            标准化后的地址Series
        """
        try:
            standardized = self.standardizer.standardize_batch(addresses)
            return standardized
        except Exception as e:
            self.logger.log_error("地址标准化失败", e)
            # 标准化失败时返回原始地址
            self.logger.log_warning("使用原始地址继续处理")
            return addresses
    
    def _geocode_addresses(self, original_addresses: pd.Series, 
                          standardized_addresses: pd.Series):
        """地理编码地址
        
        实现错误恢复机制：单个地址失败不影响其他地址的处理。
        
        Args:
            original_addresses: 原始地址Series
            standardized_addresses: 标准化地址Series
            
        Raises:
            GeocoderAuthenticationFailure: 当API密钥无效时
        """
        # 延迟初始化geocoder_manager，以便在这里捕获API密钥错误
        if self.geocoder_manager is None:
            try:
                self.geocoder_manager = GeocoderManager(self.config)
            except GeocoderAuthenticationFailure as e:
                self.logger.log_error("地理编码器初始化失败", e)
                raise
        
        # 逐个处理地址，实现错误恢复
        for idx, (original, standardized) in enumerate(zip(original_addresses, standardized_addresses)):
            try:
                # 使用标准化地址进行地理编码
                lat, lon, confidence, service = self.geocoder_manager.geocode(standardized)
                
                # 创建Address对象
                if lat is not None and lon is not None:
                    addr = Address(
                        original=original,
                        standardized=standardized,
                        latitude=lat,
                        longitude=lon,
                        confidence=confidence,
                        formatted=standardized,
                        status='success',
                        error_message='',
                        processed_at=datetime.now()
                    )
                else:
                    addr = Address(
                        original=original,
                        standardized=standardized,
                        latitude=None,
                        longitude=None,
                        confidence=0.0,
                        formatted='',
                        status='failed',
                        error_message='无法找到该地址的地理坐标',
                        processed_at=datetime.now()
                    )
                    self.logger.log_warning(f"地址地理编码失败: {original}")
                
                self.addresses.append(addr)
                
            except GeocoderAuthenticationFailure:
                # API密钥错误，立即抛出
                raise
                
            except Exception as e:
                # 其他错误，记录并继续处理
                self.logger.log_error(f"处理地址时发生错误: {original}", e)
                addr = Address(
                    original=original,
                    standardized=standardized,
                    latitude=None,
                    longitude=None,
                    confidence=0.0,
                    formatted='',
                    status='failed',
                    error_message=str(e),
                    processed_at=datetime.now()
                )
                self.addresses.append(addr)
    
    def _generate_heatmap(self, output_path: str):
        """生成热力图
        
        Args:
            output_path: 输出HTML文件路径
            
        Raises:
            ValueError: 当没有有效坐标时
            IOError: 当无法保存文件时
        """
        try:
            # 提取成功的坐标
            successful_addresses = [addr for addr in self.addresses if addr.status == 'success']
            
            if not successful_addresses:
                raise ValueError("没有成功的地理编码结果，无法生成热力图")
            
            # 创建坐标DataFrame
            coords_data = []
            for addr in successful_addresses:
                coords_data.append({
                    'lat': addr.latitude,
                    'lon': addr.longitude,
                    'weight': addr.confidence  # 使用置信度作为权重
                })
            
            coords_df = pd.DataFrame(coords_data)
            
            # 创建热力图
            map_obj = self.visualizer.create_heatmap(coords_df)
            
            # 保存地图
            self.visualizer.save_map(map_obj, output_path)
            
        except Exception as e:
            self.logger.log_error("生成热力图失败", e)
            # 热力图生成失败不应阻止导出Excel
            self.logger.log_warning("将继续导出Excel数据")
    
    def _export_results(self, output_path: str):
        """导出处理结果
        
        Args:
            output_path: 输出Excel文件路径
            
        Raises:
            ValueError: 当没有数据可导出时
            PermissionError: 当没有写入权限时
            OSError: 当磁盘空间不足或其他IO错误时
        """
        try:
            if not self.addresses:
                raise ValueError("没有数据可导出")
            
            # 准备输出DataFrame
            df = self.exporter.prepare_output_dataframe(self.addresses)
            
            # 导出到Excel
            self.exporter.export_to_excel(df, output_path)
            
        except Exception as e:
            self.logger.log_error(f"导出结果失败: {output_path}", e)
            raise
