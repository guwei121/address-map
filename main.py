#!/usr/bin/env python
"""
地址标准化可视化工具 - 命令行接口

使用方法:
    python main.py <input_file> [options]

示例:
    python main.py data/addresses.xlsx
    python main.py data/addresses.xlsx --config custom_config.json
    python main.py data/addresses.xlsx --output-dir results/
"""

import argparse
import sys
import os
from datetime import datetime

from src.address_processor import AddressProcessor
from src.geocoder import GeocoderAuthenticationFailure


def parse_arguments():
    """解析命令行参数
    
    Returns:
        argparse.Namespace: 解析后的参数
    """
    parser = argparse.ArgumentParser(
        description='地址标准化可视化工具 - 处理Excel地址数据并生成热力图',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s addresses.xlsx
  %(prog)s addresses.xlsx --config my_config.json
  %(prog)s addresses.xlsx --output-dir results/
  %(prog)s addresses.xlsx --output-excel output.xlsx --output-map map.html
        """
    )
    
    # 必需参数
    parser.add_argument(
        'input_file',
        help='输入Excel文件路径（支持.xlsx和.xls格式）'
    )
    
    # 可选参数
    parser.add_argument(
        '-c', '--config',
        default='config.json',
        help='配置文件路径（默认: config.json）'
    )
    
    parser.add_argument(
        '-o', '--output-dir',
        help='输出目录路径（如果指定，将覆盖配置文件中的输出路径）'
    )
    
    parser.add_argument(
        '--output-excel',
        help='输出Excel文件路径（如果指定，将覆盖配置文件中的路径）'
    )
    
    parser.add_argument(
        '--output-map',
        help='输出地图HTML文件路径（如果指定，将覆盖配置文件中的路径）'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='显示详细处理信息'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )
    
    return parser.parse_args()


def validate_input_file(file_path: str) -> bool:
    """验证输入文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        如果文件有效返回True
    """
    if not os.path.exists(file_path):
        print(f"错误: 输入文件不存在: {file_path}")
        return False
    
    _, ext = os.path.splitext(file_path)
    if ext.lower() not in ['.xlsx', '.xls']:
        print(f"错误: 不支持的文件格式: {ext}")
        print("支持的格式: .xlsx, .xls")
        return False
    
    return True


def print_progress_bar(current: int, total: int, prefix: str = '', suffix: str = '', length: int = 50):
    """打印进度条
    
    Args:
        current: 当前进度
        total: 总数
        prefix: 前缀文本
        suffix: 后缀文本
        length: 进度条长度
    """
    if total == 0:
        return
    
    percent = current / total
    filled_length = int(length * percent)
    bar = '█' * filled_length + '-' * (length - filled_length)
    
    print(f'\r{prefix} |{bar}| {percent:.1%} {suffix}', end='', flush=True)
    
    if current == total:
        print()  # 完成后换行


def print_banner():
    """打印程序横幅"""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║          地址标准化可视化工具 v1.0.0                      ║
║          Address Standardization & Visualization         ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_result_summary(result):
    """打印处理结果摘要
    
    Args:
        result: ProcessingResult对象
    """
    print("\n" + "=" * 60)
    print("处理结果摘要")
    print("=" * 60)
    print(f"总处理数量:     {result.total_count}")
    print(f"成功数量:       {result.success_count}")
    print(f"失败数量:       {result.failed_count}")
    print(f"成功率:         {result.success_rate * 100:.2f}%")
    print(f"总处理时间:     {result.processing_time:.2f} 秒")
    print(f"平均处理时间:   {result.average_time:.4f} 秒/条")
    print("=" * 60)
    
    if result.failed_count > 0:
        print(f"\n失败的地址 (显示前5条):")
        for i, addr in enumerate(result.failed_addresses[:5], 1):
            print(f"  {i}. {addr.original}")
            if addr.error_message:
                print(f"     错误: {addr.error_message}")
        
        if result.failed_count > 5:
            print(f"  ... 还有 {result.failed_count - 5} 条失败记录")


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()
    
    # 打印横幅
    if not args.verbose:
        print_banner()
    
    # 验证输入文件
    if not validate_input_file(args.input_file):
        sys.exit(1)
    
    # 确定输出路径
    output_excel = args.output_excel
    output_map = args.output_map
    
    if args.output_dir:
        # 如果指定了输出目录，构建完整路径
        os.makedirs(args.output_dir, exist_ok=True)
        
        if not output_excel:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_excel = os.path.join(args.output_dir, f'processed_addresses_{timestamp}.xlsx')
        
        if not output_map:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_map = os.path.join(args.output_dir, f'heatmap_{timestamp}.html')
    
    try:
        # 初始化处理器
        print(f"\n正在加载配置: {args.config}")
        processor = AddressProcessor(args.config)
        print("✓ 配置加载成功")
        
        # 显示输入文件信息
        print(f"\n正在处理文件: {args.input_file}")
        file_size = os.path.getsize(args.input_file) / 1024  # KB
        print(f"文件大小: {file_size:.2f} KB")
        
        # 执行处理
        print("\n开始处理...")
        print("-" * 60)
        
        result = processor.process(
            input_file=args.input_file,
            output_excel=output_excel,
            output_map=output_map
        )
        
        print("-" * 60)
        print("✓ 处理完成")
        
        # 显示输出文件信息
        print("\n输出文件:")
        if output_excel:
            print(f"  Excel: {output_excel}")
        else:
            print(f"  Excel: {processor.config.get('output', {}).get('excel_path', 'output/processed_addresses.xlsx')}")
        
        if result.success_count > 0:
            if output_map:
                print(f"  地图:  {output_map}")
            else:
                print(f"  地图:  {processor.config.get('output', {}).get('map_path', 'output/heatmap.html')}")
        
        # 打印结果摘要
        print_result_summary(result)
        
        # 成功退出
        print("\n处理成功完成！")
        sys.exit(0)
        
    except GeocoderAuthenticationFailure as e:
        print(f"\n错误: API密钥验证失败")
        print(f"详情: {e}")
        print("\n解决方案:")
        print("  1. 检查配置文件中的 geocoding.api_key 是否正确")
        print("  2. 确认API密钥是否有效且未过期")
        print("  3. 访问高德地图开放平台获取API密钥: https://lbs.amap.com/")
        sys.exit(1)
        
    except FileNotFoundError as e:
        print(f"\n错误: 文件未找到")
        print(f"详情: {e}")
        sys.exit(1)
        
    except ValueError as e:
        print(f"\n错误: 数据验证失败")
        print(f"详情: {e}")
        sys.exit(1)
        
    except PermissionError as e:
        print(f"\n错误: 权限不足")
        print(f"详情: {e}")
        print("\n解决方案:")
        print("  1. 检查是否有读取输入文件的权限")
        print("  2. 检查是否有写入输出目录的权限")
        print("  3. 尝试使用管理员权限运行程序")
        sys.exit(1)
        
    except OSError as e:
        print(f"\n错误: 系统错误")
        print(f"详情: {e}")
        if "No space left on device" in str(e) or "Disk full" in str(e):
            print("\n解决方案:")
            print("  1. 清理磁盘空间")
            print("  2. 选择其他输出目录")
        sys.exit(1)
        
    except KeyboardInterrupt:
        print("\n\n用户中断处理")
        print("正在保存已处理的数据...")
        # 尝试保存临时数据
        try:
            if hasattr(processor, 'addresses') and processor.addresses:
                temp_path = f"output/temp_interrupted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                processor._export_results(temp_path)
                print(f"已处理的数据已保存到: {temp_path}")
        except:
            pass
        sys.exit(130)  # 标准的Ctrl+C退出码
        
    except Exception as e:
        print(f"\n错误: 处理过程中发生未知错误")
        print(f"详情: {e}")
        
        if args.verbose:
            import traceback
            print("\n详细错误信息:")
            traceback.print_exc()
        
        print("\n如果问题持续存在，请检查:")
        print("  1. 输入文件格式是否正确")
        print("  2. 配置文件是否有效")
        print("  3. 网络连接是否正常（地理编码需要网络）")
        print("  4. 日志文件以获取更多信息")
        sys.exit(1)


if __name__ == '__main__':
    main()
