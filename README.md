# 智能地址地理编码工具

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**中文** | [English](README_EN.md)

一个高效的地址批量地理编码工具，支持地址清理、标准化、地理编码和可视化。具有78%+的高成功率和智能限流功能。

## ✨ 核心特性

### 🧹 智能地址清理
- **电话号码清理** - 自动去除手机号、固话、带区号号码
- **收件人信息清理** - 去除姓名、称谓（先生、女士等）
- **商铺信息清理** - 去除便利店、超市、餐厅等商铺关键词
- **快递信息清理** - 去除丰巢、菜鸟、驿站等快递相关信息
- **特殊符号清理** - 去除@、#、*、emoji等特殊符号
- **配送指令清理** - 去除"放门口"、"联系"等配送指令

### 🎯 多级地址简化
- **Conservative（保守）** - 保留到小区/建筑物级别
- **Moderate（适度）** - 保留到街道/路级别（默认）
- **Aggressive（激进）** - 只保留到区县级别

### 🌍 多服务地理编码
- **高德地图API** - 主要地理编码服务（GCJ-02坐标系）
- **百度地图API** - 备选服务，支持SN签名验证（BD-09坐标系）
- **智能限流** - 可配置请求速率，避免API限流
- **自动重试** - 失败时自动重试，提高成功率

### 📊 数据处理与可视化
- **Excel导入导出** - 支持.xlsx/.xls格式
- **热力图生成** - 交互式HTML地图可视化
- **缓存机制** - 精确+相似匹配，减少API调用
- **详细统计** - 成功率、缓存命中率等统计信息

## 🚀 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/address-geocoding-tool.git
cd address-geocoding-tool

# 安装依赖
pip install -r requirements.txt
```

### 配置API密钥

编辑 `config.json`，填入您的API密钥：

```json
{
  "geocoding": {
    "services": [
      {
        "name": "amap",
        "api_key": "YOUR_AMAP_API_KEY",
        "enabled": true,
        "priority": 1
      },
      {
        "name": "baidu",
        "api_key": "YOUR_BAIDU_API_KEY",
        "secret_key": "YOUR_BAIDU_SECRET_KEY",
        "enabled": false,
        "priority": 2
      }
    ],
    "rate_limit_per_second": 3
  }
}
```

### 基本使用

```python
from src.address_processor import AddressProcessor

# 初始化处理器
processor = AddressProcessor('config.json')

# 处理地址
result = processor.process(
    input_file='your_addresses.xlsx',
    output_excel='output/result.xlsx',
    output_map='output/map.html'
)

# 查看结果
print(f"成功率: {result.success_rate * 100:.2f}%")
print(f"处理数量: {result.total_count}")
```

### 命令行使用

```bash
python main.py input.xlsx --output ./output
```

## 📋 配置说明

### 地理编码配置

```json
{
  "geocoding": {
    "rate_limit_per_second": 3,    // 每秒最多请求次数
    "batch_size": 100,             // 批量处理大小
    "output_coord_system": "GCJ-02" // 输出坐标系
  }
}
```

### 地址标准化配置

```json
{
  "address_standardization": {
    "simplification_level": "moderate",  // 简化级别
    "max_address_length": 50,           // 最大地址长度
    "cleaning": {
      "remove_phone_numbers": true,     // 去除电话号码
      "remove_recipient_info": true,    // 去除收件人信息
      "remove_shop_names": true,        // 去除商铺名称
      "remove_delivery_info": true,     // 去除快递信息
      "remove_special_symbols": true,   // 去除特殊符号
      "remove_delivery_instructions": true // 去除配送指令
    }
  }
}
```

### 缓存配置

```json
{
  "cache": {
    "enabled": true,
    "ttl_days": 30,
    "max_entries": 10000,
    "similarity_matching": {
      "enabled": true,
      "threshold": 0.9
    }
  }
}
```

## 📊 性能指标

### 测试结果

- **测试数据**: 1168条真实地址
- **成功率**: 78.25%
- **缓存命中率**: 25%+
- **处理速度**: 180地址/分钟（3次/秒限流）

### 性能优化

| 配置 | 成功率 | 速度 | 说明 |
|------|--------|------|------|
| Conservative简化 | ~75% | 慢 | 保留更多信息，精度高 |
| Moderate简化 | ~78% | 中等 | 平衡精度和成功率 |
| Aggressive简化 | ~80% | 快 | 简化程度高，覆盖面广 |

## 🛠️ 高级功能

### 失败地址分析

```python
# 分析失败原因
python analyze_failures.py output/result.xlsx
```

### 缓存修复

```python
# 修复损坏的缓存文件
python fix_cache.py
```

### 自定义简化级别

```python
from src.address_standardizer_enhanced import AddressStandardizerEnhanced

# 使用保守级别
standardizer = AddressStandardizerEnhanced(
    simplification_level='conservative'
)
```

## 📁 项目结构

```
├── src/                          # 源代码
│   ├── address_processor.py      # 主处理流程
│   ├── address_standardizer_enhanced.py  # 增强地址标准化
│   ├── geocoder.py              # 高德地图地理编码
│   ├── baidu_geocoder.py        # 百度地图地理编码
│   ├── geocoder_manager.py      # 地理编码管理器
│   ├── geocode_cache.py         # 缓存管理
│   └── ...
├── tests/                       # 测试文件
├── docs/                        # 文档
├── config.json                  # 配置文件
├── main.py                      # 命令行入口
├── analyze_failures.py         # 失败分析工具
├── fix_cache.py                # 缓存修复工具
└── requirements.txt            # 依赖列表
```

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行单元测试
pytest tests/unit/

# 查看测试覆盖率
pytest --cov=src --cov-report=html
```

## 📖 API文档

### AddressProcessor

主要的地址处理类：

```python
class AddressProcessor:
    def __init__(self, config_path: str)
    def process(self, input_file: str, output_excel: str, output_map: str) -> ProcessingResult
```

### AddressStandardizerEnhanced

增强地址标准化器：

```python
class AddressStandardizerEnhanced:
    def __init__(self, simplification_level: str = 'moderate', config: dict = None)
    def standardize(self, address: str) -> str
    def standardize_batch(self, addresses: pd.Series) -> pd.Series
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [高德地图开放平台](https://lbs.amap.com/) - 地理编码API服务
- [百度地图开放平台](https://lbsyun.baidu.com/) - 备选地理编码服务
- [cpca](https://github.com/DQinYuan/chinese_province_city_area_mapper) - 中文地址解析库

## 📞 支持

如有问题或建议，请：

1. 查看 [Issues](https://github.com/yourusername/address-geocoding-tool/issues)
2. 创建新的 Issue
3. 查看文档：`docs/` 目录

---

**⭐ 如果这个项目对您有帮助，请给个Star！**