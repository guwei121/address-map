# 贡献指南

感谢您对本项目的关注！我们欢迎各种形式的贡献。

## 🤝 如何贡献

### 报告问题

如果您发现了bug或有功能建议：

1. 查看 [Issues](https://github.com/your-username/address-geocoding-tool/issues) 确认问题未被报告
2. 创建新的Issue，包含：
   - 清晰的标题和描述
   - 重现步骤（如果是bug）
   - 预期行为和实际行为
   - 环境信息（Python版本、操作系统等）
   - 相关的日志或截图

### 提交代码

1. **Fork项目**
   ```bash
   git clone https://github.com/your-username/address-geocoding-tool.git
   cd address-geocoding-tool
   ```

2. **创建分支**
   ```bash
   git checkout -b feature/your-feature-name
   # 或
   git checkout -b fix/your-bug-fix
   ```

3. **开发和测试**
   ```bash
   # 安装开发依赖
   pip install -r requirements.txt
   
   # 运行测试
   pytest
   
   # 检查代码覆盖率
   pytest --cov=src --cov-report=html
   ```

4. **提交更改**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   # 或
   git commit -m "fix: fix your bug description"
   ```

5. **推送和创建PR**
   ```bash
   git push origin feature/your-feature-name
   ```
   然后在GitHub上创建Pull Request

## 📝 代码规范

### 提交信息格式

使用约定式提交格式：

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**类型 (type)**:
- `feat`: 新功能
- `fix`: bug修复
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建过程或辅助工具的变动

**示例**:
```
feat(geocoder): add rate limiting support
fix(cache): handle corrupted cache files
docs(readme): update installation instructions
```

### Python代码规范

- 遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) 代码风格
- 使用类型注解
- 编写清晰的文档字符串
- 保持函数简洁，单一职责
- 添加适当的注释

**示例**:
```python
def geocode_address(address: str, retry_count: int = 3) -> Optional[Dict[str, float]]:
    """对单个地址进行地理编码
    
    Args:
        address: 要编码的地址字符串
        retry_count: 重试次数
        
    Returns:
        包含经纬度的字典，失败时返回None
        
    Raises:
        ValueError: 当地址为空时
    """
    if not address:
        raise ValueError("地址不能为空")
    
    # 实现逻辑...
    return result
```

### 测试要求

- 新功能必须包含测试
- 保持测试覆盖率 > 80%
- 编写单元测试和集成测试
- 使用有意义的测试名称

**测试示例**:
```python
def test_geocode_address_success():
    """测试地理编码成功的情况"""
    geocoder = AmapGeocoder(valid_config)
    result = geocoder.geocode("北京市朝阳区")
    
    assert result is not None
    assert 'latitude' in result
    assert 'longitude' in result
    assert result['latitude'] > 0
```

## 🏗️ 开发环境设置

### 环境要求

- Python 3.8+
- pip 或 conda

### 安装开发依赖

```bash
# 克隆项目
git clone https://github.com/your-username/address-geocoding-tool.git
cd address-geocoding-tool

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装开发工具（可选）
pip install pytest pytest-cov black flake8
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/unit/test_geocoder.py

# 查看覆盖率
pytest --cov=src --cov-report=html
open htmlcov/index.html  # 查看覆盖率报告
```

### 代码格式化

```bash
# 使用black格式化代码
black src/ tests/

# 检查代码风格
flake8 src/ tests/
```

## 📋 开发指南

### 添加新的地理编码服务

1. 继承 `BaseGeocoder` 类
2. 实现必要的方法
3. 在 `src/geocoder_manager.py` 中注册
4. 添加配置支持
5. 编写测试

### 添加新的地址清理规则

1. 在 `CleaningEngine` 类中添加方法
2. 更新 `clean_all()` 方法
3. 添加配置选项
4. 编写测试

### 优化性能

1. 使用性能分析工具识别瓶颈
2. 优化算法和数据结构
3. 添加缓存机制
4. 编写性能测试

## 🐛 调试技巧

### 启用调试日志

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 使用调试工具

```python
# 在代码中添加断点
import pdb; pdb.set_trace()

# 或使用ipdb（需要安装）
import ipdb; ipdb.set_trace()
```

### 分析失败地址

```bash
python analyze_failures.py output/result.xlsx
```

## 📚 资源链接

- [Python官方文档](https://docs.python.org/3/)
- [pytest文档](https://docs.pytest.org/)
- [高德地图API文档](https://lbs.amap.com/api/)
- [百度地图API文档](https://lbsyun.baidu.com/)

## 🙋‍♀️ 获得帮助

如果您在贡献过程中遇到问题：

1. 查看现有的Issues和文档
2. 在相关Issue中提问
3. 创建新的Issue寻求帮助

## 🎉 致谢

感谢所有贡献者的努力！您的贡献让这个项目变得更好。

---

**再次感谢您的贡献！** 🚀