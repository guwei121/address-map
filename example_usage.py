#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
地址标准化可视化工具 - 使用示例脚本

本脚本演示如何使用地址标准化可视化工具的基本功能和配置自定义。
"""

import os
import sys
from src.config_manager import ConfigManager
from src.address_processor import AddressProcessor


def example_basic_usage():
    """示例1: 基本使用流程"""
    print("=" * 60)
    print("示例1: 基本使用流程")
    print("=" * 60)
    
    # 使用默认配置处理示例Excel文件
    excel_file = "sample_addresses.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"错误: 示例文件 {excel_file} 不存在")
        print("请先运行以下命令创建示例文件：")
        print("  python -c \"import pandas as pd; ...\"")
        return
    
    print(f"\n正在处理文件: {excel_file}")
    print("使用默认配置文件: config.json\n")
    
    try:
        # 初始化处理器
        processor = AddressProcessor(config_path="config.json")
        
        # 执行处理
        result = processor.process(input_file=excel_file)
        
        # 显示结果
        print("\n" + "=" * 60)
        print("处理完成！")
        print("=" * 60)
        print(f"总处理数量: {result.total_count}")
        print(f"成功数量: {result.success_count}")
        print(f"失败数量: {result.failed_count}")
        print(f"成功率: {result.success_rate:.2%}")
        print(f"总处理时间: {result.processing_time:.2f}秒")
        print(f"平均处理时间: {result.average_time:.2f}秒/条")
        
        if result.failed_count > 0:
            print(f"\n失败的地址:")
            for addr in result.failed_addresses[:5]:  # 只显示前5个
                print(f"  - {addr.original}: {addr.error_message}")
            if result.failed_count > 5:
                print(f"  ... 还有 {result.failed_count - 5} 个失败地址")
        
        print("\n输出文件:")
        print(f"  - Excel: output/processed_addresses.xlsx")
        print(f"  - 热力图: output/heatmap.html")
        print(f"  - 日志: logs/processing.log")
        
    except Exception as e:
        print(f"\n错误: {str(e)}")
        import traceback
        traceback.print_exc()


def example_custom_config():
    """示例2: 自定义配置"""
    print("\n\n" + "=" * 60)
    print("示例2: 自定义配置")
    print("=" * 60)
    
    # 创建自定义配置
    custom_config = {
        "geocoding": {
            "service": "amap",
            "api_key": "your_custom_api_key",
            "batch_size": 20,  # 减小批量大小
            "retry_attempts": 5,  # 增加重试次数
            "timeout": 15
        },
        "excel": {
            "address_column": "地址",
            "sheet_name": 0,
            "skip_empty": True
        },
        "heatmap": {
            "initial_zoom": 10,  # 调整初始缩放
            "radius": 20,  # 增大热力点半径
            "blur": 30,
            "min_opacity": 0.6
        },
        "output": {
            "excel_path": "output/custom_output.xlsx",
            "map_path": "output/custom_heatmap.html"
        },
        "logging": {
            "level": "DEBUG",  # 更详细的日志
            "file": "logs/custom_processing.log"
        }
    }
    
    print("\n自定义配置:")
    print(f"  - 批量大小: {custom_config['geocoding']['batch_size']}")
    print(f"  - 重试次数: {custom_config['geocoding']['retry_attempts']}")
    print(f"  - 热力点半径: {custom_config['heatmap']['radius']}")
    print(f"  - 日志级别: {custom_config['logging']['level']}")
    print(f"  - 输出Excel: {custom_config['output']['excel_path']}")
    print(f"  - 输出地图: {custom_config['output']['map_path']}")
    
    # 保存自定义配置到临时文件
    import json
    custom_config_path = "custom_config_example.json"
    with open(custom_config_path, 'w', encoding='utf-8') as f:
        json.dump(custom_config, f, ensure_ascii=False, indent=4)
    
    print(f"\n自定义配置已保存到: {custom_config_path}")
    print("您可以使用以下命令运行:")
    print(f"  python main.py sample_addresses.xlsx --config {custom_config_path}")


def example_programmatic_usage():
    """示例3: 编程方式使用各个组件"""
    print("\n\n" + "=" * 60)
    print("示例3: 编程方式使用各个组件")
    print("=" * 60)
    
    print("\n此示例展示如何单独使用各个组件:\n")
    
    # 示例代码（不实际执行，仅展示）
    code_example = '''
# 1. 读取Excel文件
from src.excel_reader import ExcelReader

reader = ExcelReader("input.xlsx", config)
df = reader.read()
addresses = reader.get_address_column(df)

# 2. 标准化地址
from src.address_standardizer import AddressStandardizer

standardizer = AddressStandardizer()
standardized = standardizer.standardize_batch(addresses)

# 3. 地理编码
from src.geocoder import Geocoder

geocoder = Geocoder(config)
geocoded_df = geocoder.geocode_batch(standardized)

# 4. 生成热力图
from src.heatmap_visualizer import HeatmapVisualizer

visualizer = HeatmapVisualizer(config)
heatmap = visualizer.create_heatmap(geocoded_df)
visualizer.save_map(heatmap, "output/heatmap.html")

# 5. 导出结果
from src.data_exporter import DataExporter

exporter = DataExporter(config)
output_df = exporter.prepare_output_dataframe(
    original=addresses,
    standardized=standardized,
    geocoded=geocoded_df
)
exporter.export_to_excel(output_df, "output/result.xlsx")
'''
    
    print(code_example)
    print("\n这种方式提供了更大的灵活性，可以:")
    print("  - 在处理流程中插入自定义逻辑")
    print("  - 单独使用某个组件")
    print("  - 实现自定义的数据处理管道")


def example_error_handling():
    """示例4: 错误处理和日志"""
    print("\n\n" + "=" * 60)
    print("示例4: 错误处理和日志")
    print("=" * 60)
    
    print("\n系统提供完善的错误处理机制:\n")
    
    print("1. 文件错误:")
    print("   - 文件不存在 → 清晰的错误提示")
    print("   - 格式错误 → 自动检测并报告")
    print("   - 权限问题 → 提供解决建议")
    
    print("\n2. 地理编码错误:")
    print("   - API密钥错误 → 立即终止并提示")
    print("   - 网络超时 → 自动重试（最多3次）")
    print("   - 限流 → 添加延迟后重试")
    print("   - 地址无法编码 → 标记失败，继续处理其他地址")
    
    print("\n3. 日志记录:")
    print("   - 所有操作都会记录到日志文件")
    print("   - 日志级别: DEBUG, INFO, WARNING, ERROR")
    print("   - 日志文件位置: logs/processing.log")
    
    print("\n4. 处理报告:")
    print("   - 总数、成功数、失败数")
    print("   - 成功率统计")
    print("   - 失败地址列表")
    print("   - 处理时间统计")
    
    print("\n查看日志:")
    print("  tail -f logs/processing.log")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("地址标准化可视化工具 - 使用示例")
    print("=" * 60)
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        sys.exit(1)
    
    # 运行各个示例
    try:
        # 示例1: 基本使用
        example_basic_usage()
        
        # 示例2: 自定义配置
        example_custom_config()
        
        # 示例3: 编程方式使用
        example_programmatic_usage()
        
        # 示例4: 错误处理
        example_error_handling()
        
        print("\n\n" + "=" * 60)
        print("所有示例演示完成！")
        print("=" * 60)
        print("\n快速开始:")
        print("  1. 配置API密钥: 编辑 config.json")
        print("  2. 运行示例: python main.py sample_addresses.xlsx")
        print("  3. 查看结果: 打开 output/heatmap.html")
        print("\n更多信息请查看 README.md")
        
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
