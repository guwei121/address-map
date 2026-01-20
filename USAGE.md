# 使用指南

## 快速开始

### 1. 准备Excel文件

确保您的Excel文件包含地址列，例如：

| 地址 |
|------|
| 北京市朝阳区建国路88号SOHO现代城A座2501室 |
| 上海市浦东新区世纪大道100号环球金融中心 |
| 广东省深圳市福田区华强北路1号 |

### 2. 基本使用

```python
from src.address_processor import AddressProcessor

# 初始化处理器
processor = AddressProcessor('config.json')

# 处理地址
result = processor.process(
    input_file='addresses.xlsx',
    output_excel='output/result.xlsx',
    output_map='output/map.html'
)

print(f"成功率: {result.success_rate * 100:.2f}%")
```

### 3. 命令行使用

```bash
python main.py addresses.xlsx
```

## 配置优化

### 提高成功率

1. **调整简化级别**：
```json
{
  "address_standardization": {
    "simplification_level": "conservative"  // 保留更多信息
  }
}
```

2. **启用百度地图备选**：
```json
{
  "geocoding": {
    "services": [
      {"name": "amap", "enabled": true, "priority": 1},
      {"name": "baidu", "enabled": true, "priority": 2}
    ]
  }
}
```

### 提高处理速度

1. **调整限流设置**：
```json
{
  "geocoding": {
    "rate_limit_per_second": 5  // 提高到5次/秒
  }
}
```

2. **启用缓存**：
```json
{
  "cache": {
    "enabled": true,
    "similarity_matching": {
      "enabled": true,
      "threshold": 0.9
    }
  }
}
```

## 故障排除

### 常见问题

1. **成功率低**：
   - 检查API密钥是否有效
   - 尝试不同的简化级别
   - 启用百度地图备选服务

2. **处理速度慢**：
   - 适当提高 `rate_limit_per_second`
   - 确保缓存已启用
   - 检查网络连接

3. **缓存文件损坏**：
```bash
python fix_cache.py
```

### 分析失败地址

```bash
python analyze_failures.py output/result.xlsx
```

这会生成详细的失败分析报告，帮助您了解失败原因并优化配置。