#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复损坏的缓存文件
"""

import os
import json
import shutil
from datetime import datetime

def fix_cache(cache_file='cache/geocode_cache.json'):
    """修复损坏的缓存文件
    
    Args:
        cache_file: 缓存文件路径
    """
    print("=" * 80)
    print("缓存文件修复工具")
    print("=" * 80)
    
    # 检查缓存文件是否存在
    if not os.path.exists(cache_file):
        print(f"\n缓存文件不存在: {cache_file}")
        print("将创建新的缓存文件...")
        create_new_cache(cache_file)
        return
    
    # 备份现有缓存文件
    backup_file = f"{cache_file}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        shutil.copy2(cache_file, backup_file)
        print(f"\n已备份缓存文件到: {backup_file}")
    except Exception as e:
        print(f"\n警告: 无法备份缓存文件: {e}")
    
    # 尝试加载缓存文件
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 检查缓存文件结构
        if 'entries' not in data:
            print("\n缓存文件缺少 'entries' 字段，正在修复...")
            data['entries'] = {}
        
        if 'stats' not in data:
            print("缓存文件缺少 'stats' 字段，正在修复...")
            data['stats'] = {
                'hits': 0,
                'misses': 0
            }
        
        # 保存修复后的缓存文件
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 缓存文件已修复")
        print(f"缓存条目数: {len(data.get('entries', {}))}")
        print(f"缓存命中: {data.get('stats', {}).get('hits', 0)}")
        print(f"缓存未命中: {data.get('stats', {}).get('misses', 0)}")
        
    except json.JSONDecodeError as e:
        print(f"\n❌ 缓存文件损坏，无法解析JSON: {e}")
        print("将创建新的缓存文件...")
        create_new_cache(cache_file)
        
    except Exception as e:
        print(f"\n❌ 修复缓存文件时发生错误: {e}")
        print("将创建新的缓存文件...")
        create_new_cache(cache_file)

def create_new_cache(cache_file):
    """创建新的缓存文件
    
    Args:
        cache_file: 缓存文件路径
    """
    # 确保目录存在
    cache_dir = os.path.dirname(cache_file)
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
    
    # 创建新的缓存文件
    new_cache = {
        "entries": {},
        "stats": {
            "hits": 0,
            "misses": 0
        }
    }
    
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(new_cache, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 已创建新的缓存文件: {cache_file}")
        
    except Exception as e:
        print(f"\n❌ 创建缓存文件失败: {e}")

def main():
    """主函数"""
    import sys
    
    if len(sys.argv) > 1:
        cache_file = sys.argv[1]
    else:
        cache_file = 'cache/geocode_cache.json'
    
    fix_cache(cache_file)
    
    print("\n" + "=" * 80)
    print("修复完成！")
    print("=" * 80)

if __name__ == "__main__":
    main()
