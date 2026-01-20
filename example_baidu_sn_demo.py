"""
百度地图API SN签名计算演示

演示如何使用SN签名验证方式调用百度地图API。
"""

from src.baidu_geocoder import BaiduGeocoder


def demo_sn_calculation():
    """演示SN签名计算"""
    print("=" * 80)
    print("百度地图API SN签名计算演示")
    print("=" * 80)
    print()
    
    # 配置示例（使用SN签名验证）
    config_with_sn = {
        'geocoding': {
            'services': [
                {
                    'name': 'baidu',
                    'api_key': 'your_ak_here',
                    'secret_key': 'your_sk_here',  # SK用于SN签名计算
                    'enabled': True,
                    'priority': 1,
                    'timeout': 10,
                    'retry_attempts': 3
                }
            ]
        }
    }
    
    print("1. 配置示例（SN签名验证方式）")
    print("-" * 80)
    print("配置文件中需要同时提供 api_key (AK) 和 secret_key (SK)：")
    print()
    print("  {")
    print("    'name': 'baidu',")
    print("    'api_key': 'your_ak_here',      # 百度地图AK")
    print("    'secret_key': 'your_sk_here',   # 百度地图SK（用于SN计算）")
    print("    'enabled': True")
    print("  }")
    print()
    
    # 配置示例（使用IP白名单）
    config_without_sn = {
        'geocoding': {
            'services': [
                {
                    'name': 'baidu',
                    'api_key': 'your_ak_here',
                    # 不配置 secret_key，使用IP白名单方式
                    'enabled': True,
                    'priority': 1,
                    'timeout': 10,
                    'retry_attempts': 3
                }
            ]
        }
    }
    
    print("2. 配置示例（IP白名单验证方式）")
    print("-" * 80)
    print("如果使用IP白名单方式，只需要提供 api_key (AK)：")
    print()
    print("  {")
    print("    'name': 'baidu',")
    print("    'api_key': 'your_ak_here',      # 百度地图AK")
    print("    'enabled': True")
    print("  }")
    print()
    print("注意：使用IP白名单方式时，需要在百度地图开放平台配置服务器IP白名单。")
    print()
    
    print("3. SN签名计算算法")
    print("-" * 80)
    print("根据百度地图API文档，SN签名计算步骤如下：")
    print()
    print("  步骤1: 构建查询字符串")
    print("    queryStr = '/geocoding/v3/?address=百度大厦&output=json&ak=yourak'")
    print()
    print("  步骤2: 对查询字符串进行URL编码（保留特定字符）")
    print("    encodedStr = urllib.parse.quote(queryStr, safe='/:=&?#+!$,;'@()*[]')")
    print()
    print("  步骤3: 在编码后的字符串末尾追加SK")
    print("    rawStr = encodedStr + 'yoursk'")
    print()
    print("  步骤4: 对整个字符串进行URL编码并计算MD5")
    print("    sn = hashlib.md5(urllib.parse.quote_plus(rawStr).encode('utf8')).hexdigest()")
    print()
    print("  步骤5: 构建最终URL")
    print("    url = 'https://api.map.baidu.com' + queryStr + '&sn=' + sn")
    print()
    
    print("4. 代码示例")
    print("-" * 80)
    print()
    print("from src.baidu_geocoder import BaiduGeocoder")
    print()
    print("# 创建地理编码器（自动处理SN签名）")
    print("config = {")
    print("    'geocoding': {")
    print("        'services': [")
    print("            {")
    print("                'name': 'baidu',")
    print("                'api_key': 'your_ak',")
    print("                'secret_key': 'your_sk',  # 配置SK后自动使用SN签名")
    print("                'enabled': True")
    print("            }")
    print("        ]")
    print("    }")
    print("}")
    print()
    print("geocoder = BaiduGeocoder(config)")
    print()
    print("# 地理编码（内部自动计算SN签名）")
    print("result = geocoder.geocode('北京市天安门广场')")
    print()
    print("if result:")
    print("    print(f'纬度: {result[\"latitude\"]}')")
    print("    print(f'经度: {result[\"longitude\"]}')")
    print("    print(f'坐标系: {result[\"coord_system\"]}')")
    print()
    
    print("5. 错误处理")
    print("-" * 80)
    print()
    print("系统会自动处理以下错误：")
    print()
    print("  - 状态码 2: AK无效")
    print("    → 抛出 GeocoderAuthenticationFailure 异常")
    print()
    print("  - 状态码 210: SN签名验证失败")
    print("    → 抛出 GeocoderAuthenticationFailure 异常")
    print("    → 请检查SK配置是否正确")
    print()
    print("  - 状态码 4: 配额不足")
    print("    → 抛出 GeocoderServiceError 异常")
    print()
    
    print("6. 获取AK和SK")
    print("-" * 80)
    print()
    print("1. 访问百度地图开放平台: https://lbsyun.baidu.com/")
    print("2. 登录并进入控制台")
    print("3. 创建应用")
    print("4. 选择 'SN校验' 作为请求校验方式")
    print("5. 获取AK（应用密钥）和SK（安全密钥）")
    print()
    
    print("=" * 80)
    print("演示完成！")
    print("=" * 80)


if __name__ == '__main__':
    demo_sn_calculation()
