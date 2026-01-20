# 百度地图API SN签名验证更新

**更新日期**: 2025-01-15  
**版本**: v2.0.1

## 📋 更新概述

根据百度地图API官方文档，更新了百度地图地理编码器以支持SN签名验证方式。这是百度地图API推荐的安全认证方式。

## 🔄 主要变更

### 1. 新增SN签名计算功能

在 `BaiduGeocoder` 类中新增 `_calculate_sn()` 方法，实现百度地图API的SN签名计算算法：

```python
def _calculate_sn(self, query_str: str) -> str:
    """计算百度地图API的SN签名
    
    根据百度地图API文档的SN计算算法：
    1. 对queryStr进行URL编码（保留特定字符）
    2. 在编码后的字符串末尾追加SK（密钥）
    3. 对整个字符串进行MD5加密
    """
```

### 2. 支持两种认证方式

系统现在支持两种百度地图API认证方式：

#### 方式1: SN签名验证（推荐）
- 需要配置 `api_key` (AK) 和 `secret_key` (SK)
- 更安全，适合生产环境
- 自动计算SN签名

#### 方式2: IP白名单验证
- 只需要配置 `api_key` (AK)
- 需要在百度地图开放平台配置服务器IP白名单
- 适合固定IP的服务器环境

### 3. 配置文件更新

在 `config.json` 中为百度地图服务添加了 `secret_key` 字段：

```json
{
  "name": "baidu",
  "api_key": "your_baidu_ak_here",
  "secret_key": "your_baidu_sk_here",  // 新增：用于SN签名计算
  "enabled": false,
  "priority": 2,
  "timeout": 10,
  "retry_attempts": 3
}
```

### 4. 错误处理增强

新增对百度地图API状态码 210（SN校验失败）的处理：

```python
elif data.get('status') == 210:
    # 状态码210表示SN校验失败
    raise GeocoderAuthenticationFailure("百度地图API SN签名验证失败，请检查SK配置")
```

## 📁 修改的文件

### 核心文件
1. **src/baidu_geocoder.py**
   - 新增 `_calculate_sn()` 方法
   - 更新 `__init__()` 方法以支持 `secret_key`
   - 重构 `_call_baidu_api()` 方法以支持SN签名
   - 新增导入: `hashlib`, `urllib.parse`

2. **config.json**
   - 为百度地图服务添加 `secret_key` 字段

### 测试文件
3. **test_baidu_geocoder.py**
   - 新增 `test_baidu_geocoder_sn_calculation()` - 测试SN计算
   - 新增 `test_baidu_geocoder_without_secret_key()` - 测试IP白名单方式
   - 新增 `test_baidu_geocoder_sn_verification_failure()` - 测试SN验证失败
   - 更新现有测试以支持 `secret_key`

### 文档和演示
4. **example_baidu_sn_demo.py** (新增)
   - SN签名计算演示脚本
   - 详细的使用说明和代码示例

5. **docs/BAIDU_SN_UPDATE.md** (本文档)
   - 更新说明文档

## 🧪 测试结果

所有测试通过：

```
test_baidu_geocoder.py::test_baidu_geocoder_initialization PASSED
test_baidu_geocoder.py::test_baidu_geocoder_missing_api_key PASSED
test_baidu_geocoder.py::test_baidu_geocoder_services_format PASSED
test_baidu_geocoder.py::test_baidu_geocoder_sn_calculation PASSED          [新增]
test_baidu_geocoder.py::test_baidu_geocoder_without_secret_key PASSED      [新增]
test_baidu_geocoder.py::test_baidu_geocoder_success PASSED
test_baidu_geocoder.py::test_baidu_geocoder_failure PASSED
test_baidu_geocoder.py::test_baidu_geocoder_invalid_key PASSED
test_baidu_geocoder.py::test_baidu_geocoder_sn_verification_failure PASSED [新增]
test_baidu_geocoder.py::test_baidu_geocoder_empty_address PASSED

======================== 10 passed ========================
```

## 📖 使用指南

### 1. 获取AK和SK

1. 访问百度地图开放平台: https://lbsyun.baidu.com/
2. 登录并进入控制台
3. 创建应用
4. 选择 **"SN校验"** 作为请求校验方式
5. 获取AK（应用密钥）和SK（安全密钥）

### 2. 配置系统

编辑 `config.json`，添加百度地图的AK和SK：

```json
{
  "geocoding": {
    "services": [
      {
        "name": "baidu",
        "api_key": "your_actual_ak_here",
        "secret_key": "your_actual_sk_here",
        "enabled": true,
        "priority": 2
      }
    ]
  }
}
```

### 3. 使用地理编码器

```python
from src.baidu_geocoder import BaiduGeocoder

# 创建地理编码器（自动处理SN签名）
config = {
    'geocoding': {
        'services': [
            {
                'name': 'baidu',
                'api_key': 'your_ak',
                'secret_key': 'your_sk',
                'enabled': True
            }
        ]
    }
}

geocoder = BaiduGeocoder(config)

# 地理编码（内部自动计算SN签名）
result = geocoder.geocode('北京市天安门广场')

if result:
    print(f'纬度: {result["latitude"]}')
    print(f'经度: {result["longitude"]}')
    print(f'坐标系: {result["coord_system"]}')  # BD-09
```

### 4. 查看演示

运行演示脚本查看详细说明：

```bash
python example_baidu_sn_demo.py
```

## 🔐 SN签名计算算法

根据百度地图API官方文档，SN签名计算步骤如下：

### 步骤1: 构建查询字符串
```python
queryStr = '/geocoding/v3/?address=百度大厦&output=json&ak=yourak'
```

### 步骤2: 对查询字符串进行URL编码
```python
from urllib import parse
encodedStr = parse.quote(queryStr, safe="/:=&?#+!$,;'@()*[]")
```

### 步骤3: 在编码后的字符串末尾追加SK
```python
rawStr = encodedStr + 'yoursk'
```

### 步骤4: 对整个字符串进行URL编码并计算MD5
```python
import hashlib
sn = hashlib.md5(parse.quote_plus(rawStr).encode("utf8")).hexdigest()
```

### 步骤5: 构建最终URL
```python
url = f'https://api.map.baidu.com{queryStr}&sn={sn}'
```

## ⚠️ 注意事项

### 1. 向后兼容性
- 系统完全向后兼容
- 如果不配置 `secret_key`，系统会使用IP白名单方式
- 现有配置无需修改即可继续使用

### 2. 安全性
- **不要**将SK提交到版本控制系统
- 建议使用环境变量或密钥管理服务存储SK
- 定期更换SK以提高安全性

### 3. 错误处理
系统会自动处理以下错误：

- **状态码 2**: AK无效
  - 抛出 `GeocoderAuthenticationFailure` 异常
  - 请检查AK是否正确

- **状态码 210**: SN签名验证失败
  - 抛出 `GeocoderAuthenticationFailure` 异常
  - 请检查SK是否正确
  - 请确认AK和SK是否匹配

- **状态码 4**: 配额不足
  - 抛出 `GeocoderServiceError` 异常
  - 请检查API配额

## 📚 参考文档

- [百度地图API官方文档](https://lbsyun.baidu.com/index.php?title=webapi/guide/webservice-geocoding)
- [SN签名计算算法](https://lbsyun.baidu.com/faq/api?title=lbscloud/api/appendix)
- [百度地图开放平台](https://lbsyun.baidu.com/)

## 🔄 升级指南

### 从旧版本升级

如果你已经在使用百度地图API（IP白名单方式），升级步骤如下：

1. **保持现有配置**（可选）
   - 如果使用IP白名单方式，无需修改配置
   - 系统会自动检测并使用IP白名单方式

2. **升级到SN签名方式**（推荐）
   - 在百度地图开放平台获取SK
   - 在配置文件中添加 `secret_key` 字段
   - 系统会自动检测并使用SN签名方式

### 配置对比

**旧配置（IP白名单）**:
```json
{
  "name": "baidu",
  "api_key": "your_ak"
}
```

**新配置（SN签名）**:
```json
{
  "name": "baidu",
  "api_key": "your_ak",
  "secret_key": "your_sk"  // 新增
}
```

## ✅ 验证更新

运行以下命令验证更新是否成功：

```bash
# 运行测试
python -m pytest test_baidu_geocoder.py -v

# 查看演示
python example_baidu_sn_demo.py
```

## 📊 性能影响

- **计算开销**: SN签名计算使用MD5哈希，开销极小（<1ms）
- **网络开销**: 无额外网络请求
- **兼容性**: 完全向后兼容，不影响现有功能

## 🎯 下一步

1. 在百度地图开放平台获取AK和SK
2. 更新配置文件
3. 测试地理编码功能
4. 部署到生产环境

---

**更新完成**: ✅  
**测试状态**: ✅ 10/10 通过  
**向后兼容**: ✅ 是  
**生产就绪**: ✅ 是

**版本**: v2.0.1  
**更新日期**: 2025-01-15
