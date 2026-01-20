"""
日志管理器模块

负责记录处理过程、错误和警告，并生成处理统计报告。
"""

import logging
import os
from datetime import datetime
from typing import Optional, Dict, Any


class ProcessLogger:
    """日志管理器类
    
    管理应用程序日志记录，包括信息、错误、警告的记录，
    以及处理统计报告的生成。
    """
    
    def __init__(self, config: dict):
        """初始化日志管理器
        
        Args:
            config: 配置字典，包含日志级别和文件路径
        """
        self.config = config
        self.log_file = config.get("logging", {}).get("file", "logs/processing.log")
        self.log_level = config.get("logging", {}).get("level", "INFO")
        
        # 确保日志目录存在
        log_dir = os.path.dirname(self.log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 配置日志器
        self.logger = logging.getLogger("AddressProcessor")
        self.logger.setLevel(getattr(logging, self.log_level))
        
        # 清除现有的处理器（避免重复日志）
        self.logger.handlers.clear()
        
        # 配置文件处理器
        file_handler = logging.FileHandler(
            self.log_file, 
            mode='a', 
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, self.log_level))
        
        # 配置控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, self.log_level))
        
        # 设置日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # 统计信息
        self.stats = {
            "total_count": 0,
            "success_count": 0,
            "failed_count": 0,
            "errors": [],
            "warnings": [],
            "start_time": None,
            "end_time": None
        }
    
    def log_info(self, message: str):
        """记录信息级别日志
        
        Args:
            message: 日志消息
        """
        self.logger.info(message)
    
    def log_error(self, message: str, exception: Optional[Exception] = None):
        """记录错误级别日志
        
        Args:
            message: 错误消息
            exception: 可选的异常对象
        """
        if exception:
            error_detail = f"{message}: {str(exception)}"
            self.logger.error(error_detail, exc_info=True)
            self.stats["errors"].append({
                "message": message,
                "exception": str(exception),
                "timestamp": datetime.now().isoformat()
            })
        else:
            self.logger.error(message)
            self.stats["errors"].append({
                "message": message,
                "timestamp": datetime.now().isoformat()
            })
    
    def log_warning(self, message: str):
        """记录警告级别日志
        
        Args:
            message: 警告消息
        """
        self.logger.warning(message)
        self.stats["warnings"].append({
            "message": message,
            "timestamp": datetime.now().isoformat()
        })
    
    def start_processing(self):
        """标记处理开始时间"""
        self.stats["start_time"] = datetime.now()
        self.log_info("开始处理地址数据")
    
    def end_processing(self):
        """标记处理结束时间"""
        self.stats["end_time"] = datetime.now()
        self.log_info("地址数据处理完成")
    
    def update_stats(self, total: int = 0, success: int = 0, failed: int = 0):
        """更新统计信息
        
        Args:
            total: 总处理数量
            success: 成功数量
            failed: 失败数量
        """
        self.stats["total_count"] += total
        self.stats["success_count"] += success
        self.stats["failed_count"] += failed
    
    def generate_report(self, stats: Optional[Dict[str, Any]] = None) -> str:
        """生成处理统计报告
        
        Args:
            stats: 可选的统计数据字典，如果不提供则使用内部统计
            
        Returns:
            格式化的报告字符串
        """
        if stats is None:
            stats = self.stats
        
        # 计算处理时间
        processing_time = 0
        if stats.get("start_time") and stats.get("end_time"):
            time_delta = stats["end_time"] - stats["start_time"]
            processing_time = time_delta.total_seconds()
        
        # 计算成功率
        total = stats.get("total_count", 0)
        success = stats.get("success_count", 0)
        failed = stats.get("failed_count", 0)
        success_rate = (success / total * 100) if total > 0 else 0
        
        # 计算平均处理时间
        average_time = (processing_time / total) if total > 0 else 0
        
        # 构建报告
        report_lines = [
            "=" * 60,
            "地址处理统计报告",
            "=" * 60,
            f"总处理数量: {total}",
            f"成功数量: {success}",
            f"失败数量: {failed}",
            f"成功率: {success_rate:.2f}%",
            f"总处理时间: {processing_time:.2f} 秒",
            f"平均处理时间: {average_time:.4f} 秒/条",
            "-" * 60,
        ]
        
        # 添加错误信息
        errors = stats.get("errors", [])
        if errors:
            report_lines.append(f"错误数量: {len(errors)}")
            report_lines.append("错误详情:")
            for i, error in enumerate(errors[:10], 1):  # 只显示前10个错误
                report_lines.append(f"  {i}. {error.get('message', 'Unknown error')}")
            if len(errors) > 10:
                report_lines.append(f"  ... 还有 {len(errors) - 10} 个错误")
            report_lines.append("-" * 60)
        
        # 添加警告信息
        warnings = stats.get("warnings", [])
        if warnings:
            report_lines.append(f"警告数量: {len(warnings)}")
            report_lines.append("警告详情:")
            for i, warning in enumerate(warnings[:10], 1):  # 只显示前10个警告
                report_lines.append(f"  {i}. {warning.get('message', 'Unknown warning')}")
            if len(warnings) > 10:
                report_lines.append(f"  ... 还有 {len(warnings) - 10} 个警告")
            report_lines.append("-" * 60)
        
        # 添加时间戳
        if stats.get("start_time"):
            report_lines.append(f"开始时间: {stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        if stats.get("end_time"):
            report_lines.append(f"结束时间: {stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        report_lines.append("=" * 60)
        
        report = "\n".join(report_lines)
        
        # 记录报告到日志
        self.log_info("生成处理报告")
        self.logger.info("\n" + report)
        
        return report
