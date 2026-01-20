#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析失败地址，帮助优化清理和简化策略
"""

import pandas as pd
from collections import Counter
import re

def analyze_failed_addresses(excel_file: str):
    """分析失败的地址
    
    Args:
        excel_file: Excel文件路径
    """
    print("=" * 80)
    print("失败地址分析报告")
    print("=" * 80)
    
    # 读取Excel文件
    df = pd.read_excel(excel_file)
    
    # 筛选失败的地址
    failed_df = df[df['地理编码状态'] == '失败']
    
    print(f"\n总地址数: {len(df)}")
    print(f"失败数: {len(failed_df)}")
    print(f"失败率: {len(failed_df) / len(df) * 100:.2f}%")
    
    # 分析1: 失败地址的长度分布
    print("\n" + "=" * 80)
    print("1. 失败地址长度分布")
    print("=" * 80)
    
    failed_df['地址长度'] = failed_df['地址'].apply(lambda x: len(str(x)) if pd.notna(x) else 0)
    
    length_ranges = [
        (0, 10, "极短 (0-10)"),
        (10, 20, "短 (10-20)"),
        (20, 30, "中等 (20-30)"),
        (30, 50, "长 (30-50)"),
        (50, 100, "很长 (50-100)"),
        (100, 1000, "极长 (100+)")
    ]
    
    for min_len, max_len, label in length_ranges:
        count = len(failed_df[(failed_df['地址长度'] >= min_len) & (failed_df['地址长度'] < max_len)])
        if count > 0:
            print(f"{label}: {count} 个 ({count / len(failed_df) * 100:.1f}%)")
    
    # 分析2: 失败地址的省市区分布
    print("\n" + "=" * 80)
    print("2. 失败地址的省份分布（Top 10）")
    print("=" * 80)
    
    # 尝试从标准化地址中提取省份
    def extract_province(addr):
        if pd.isna(addr):
            return "未知"
        addr = str(addr)
        # 匹配省份
        match = re.match(r'([\u4e00-\u9fa5]+省|[\u4e00-\u9fa5]+市|[\u4e00-\u9fa5]+自治区|[\u4e00-\u9fa5]+特别行政区)', addr)
        if match:
            return match.group(1)
        return "未知"
    
    failed_df['省份'] = failed_df['标准化地址'].apply(extract_province)
    province_counts = failed_df['省份'].value_counts().head(10)
    
    for province, count in province_counts.items():
        print(f"{province}: {count} 个 ({count / len(failed_df) * 100:.1f}%)")
    
    # 分析3: 失败地址的特征模式
    print("\n" + "=" * 80)
    print("3. 失败地址的特征模式")
    print("=" * 80)
    
    patterns = {
        "包含电话号码": r'1[3-9]\d{9}|\d{3,4}[-\s]?\d{7,8}',
        "包含收件人": r'[\u4e00-\u9fa5]{2,4}(先生|女士|小姐)',
        "包含商铺名": r'(便利店|超市|餐厅|酒店)',
        "包含快递信息": r'(丰巢|菜鸟|驿站|快递柜)',
        "包含特殊符号": r'[@#*~]',
        "包含配送指令": r'(放门口|联系|电话)',
        "地址为空或极短": lambda x: len(str(x)) < 10 if pd.notna(x) else True,
        "缺少省市区": lambda x: not re.search(r'(省|市|区|县)', str(x)) if pd.notna(x) else True,
    }
    
    for pattern_name, pattern in patterns.items():
        if callable(pattern):
            count = len(failed_df[failed_df['地址'].apply(pattern)])
        else:
            count = len(failed_df[failed_df['地址'].str.contains(pattern, na=False, regex=True)])
        
        if count > 0:
            print(f"{pattern_name}: {count} 个 ({count / len(failed_df) * 100:.1f}%)")
    
    # 分析4: 显示一些失败地址样本
    print("\n" + "=" * 80)
    print("4. 失败地址样本（前20个）")
    print("=" * 80)
    
    for idx, row in failed_df.head(20).iterrows():
        original = str(row['地址'])[:60]
        standardized = str(row['标准化地址'])[:60] if pd.notna(row['标准化地址']) else "无"
        print(f"\n原始: {original}")
        print(f"标准: {standardized}")
    
    # 分析5: 建议
    print("\n" + "=" * 80)
    print("5. 优化建议")
    print("=" * 80)
    
    # 统计各种特征
    very_short = len(failed_df[failed_df['地址长度'] < 10])
    missing_region = len(failed_df[failed_df['地址'].apply(
        lambda x: not re.search(r'(省|市|区|县)', str(x)) if pd.notna(x) else True
    )])
    
    if very_short > len(failed_df) * 0.3:
        print(f"- 有{very_short}个地址极短（<10字符），建议检查数据质量")
    
    if missing_region > len(failed_df) * 0.3:
        print(f"- 有{missing_region}个地址缺少省市区信息，建议启用降级策略（Phase 2）")
    
    print("- 建议启用百度地图备选服务（Phase 3），可能提升10-15%成功率")
    print("- 建议测试不同的简化级别（conservative/aggressive）")
    
    # 导出失败地址到单独文件
    output_file = excel_file.replace('.xlsx', '_failed.xlsx')
    failed_df.to_excel(output_file, index=False)
    print(f"\n失败地址已导出到: {output_file}")

def main():
    """主函数"""
    import sys
    
    if len(sys.argv) > 1:
        excel_file = sys.argv[1]
    else:
        excel_file = 'output/issue01-04-test.xlsx'
    
    try:
        analyze_failed_addresses(excel_file)
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
