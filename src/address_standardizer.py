"""
地址标准化器模块

负责清理和标准化中国地址文本。
"""

import re
import pandas as pd
from typing import Dict, List, Tuple


# 中国行政区划数据字典
PROVINCE_DATA = {
    # 直辖市
    "北京": {"standard": "北京市", "aliases": ["京", "北京市", "北京"]},
    "上海": {"standard": "上海市", "aliases": ["沪", "上海市", "上海"]},
    "天津": {"standard": "天津市", "aliases": ["津", "天津市", "天津"]},
    "重庆": {"standard": "重庆市", "aliases": ["渝", "重庆市", "重庆"]},
    
    # 省份
    "河北": {"standard": "河北省", "aliases": ["冀", "河北省", "河北"]},
    "山西": {"standard": "山西省", "aliases": ["晋", "山西省", "山西"]},
    "辽宁": {"standard": "辽宁省", "aliases": ["辽", "辽宁省", "辽宁"]},
    "吉林": {"standard": "吉林省", "aliases": ["吉", "吉林省", "吉林"]},
    "黑龙江": {"standard": "黑龙江省", "aliases": ["黑", "黑龙江省", "黑龙江"]},
    "江苏": {"standard": "江苏省", "aliases": ["苏", "江苏省", "江苏"]},
    "浙江": {"standard": "浙江省", "aliases": ["浙", "浙江省", "浙江"]},
    "安徽": {"standard": "安徽省", "aliases": ["皖", "安徽省", "安徽"]},
    "福建": {"standard": "福建省", "aliases": ["闽", "福建省", "福建"]},
    "江西": {"standard": "江西省", "aliases": ["赣", "江西省", "江西"]},
    "山东": {"standard": "山东省", "aliases": ["鲁", "山东省", "山东"]},
    "河南": {"standard": "河南省", "aliases": ["豫", "河南省", "河南"]},
    "湖北": {"standard": "湖北省", "aliases": ["鄂", "湖北省", "湖北"]},
    "湖南": {"standard": "湖南省", "aliases": ["湘", "湖南省", "湖南"]},
    "广东": {"standard": "广东省", "aliases": ["粤", "广东省", "广东"]},
    "海南": {"standard": "海南省", "aliases": ["琼", "海南省", "海南"]},
    "四川": {"standard": "四川省", "aliases": ["川", "蜀", "四川省", "四川"]},
    "贵州": {"standard": "贵州省", "aliases": ["贵", "黔", "贵州省", "贵州"]},
    "云南": {"standard": "云南省", "aliases": ["云", "滇", "云南省", "云南"]},
    "陕西": {"standard": "陕西省", "aliases": ["陕", "秦", "陕西省", "陕西"]},
    "甘肃": {"standard": "甘肃省", "aliases": ["甘", "陇", "甘肃省", "甘肃"]},
    "青海": {"standard": "青海省", "aliases": ["青", "青海省", "青海"]},
    "台湾": {"standard": "台湾省", "aliases": ["台", "台湾省", "台湾"]},
    
    # 自治区
    "内蒙古": {"standard": "内蒙古自治区", "aliases": ["蒙", "内蒙古自治区", "内蒙古", "内蒙"]},
    "广西": {"standard": "广西壮族自治区", "aliases": ["桂", "广西壮族自治区", "广西"]},
    "西藏": {"standard": "西藏自治区", "aliases": ["藏", "西藏自治区", "西藏"]},
    "宁夏": {"standard": "宁夏回族自治区", "aliases": ["宁", "宁夏回族自治区", "宁夏"]},
    "新疆": {"standard": "新疆维吾尔自治区", "aliases": ["新", "新疆维吾尔自治区", "新疆"]},
    
    # 特别行政区
    "香港": {"standard": "香港特别行政区", "aliases": ["港", "香港特别行政区", "香港"]},
    "澳门": {"standard": "澳门特别行政区", "aliases": ["澳", "澳门特别行政区", "澳门"]},
}

# 常见城市简称映射
CITY_ABBREVIATIONS = {
    "广州": ["穗"],
    "深圳": ["鹏"],
    "南京": ["宁"],
    "杭州": ["杭"],
    "武汉": ["汉"],
    "成都": ["蓉"],
    "西安": ["镐"],
    "郑州": ["郑"],
    "长沙": ["星"],
    "济南": ["泉"],
    "青岛": ["岛"],
    "大连": ["连"],
    "沈阳": ["沈"],
    "哈尔滨": ["哈"],
    "长春": ["春"],
    "石家庄": ["石"],
    "太原": ["并"],
    "合肥": ["庐"],
    "南昌": ["洪"],
    "福州": ["榕"],
    "厦门": ["鹭"],
    "昆明": ["昆"],
    "贵阳": ["筑"],
    "兰州": ["兰"],
    "银川": ["银"],
    "西宁": ["宁"],
    "乌鲁木齐": ["乌"],
    "拉萨": ["拉"],
    "呼和浩特": ["呼"],
    "南宁": ["邕"],
}


class AddressStandardizer:
    """地址标准化器类
    
    负责清理和标准化中国地址文本，包括：
    - 清理多余空格和特殊字符
    - 规范化省市区名称
    - 展开地址简称
    - 统一地址格式
    - 可配置的简化级别
    """
    
    # 简化级别常量
    LEVEL_CONSERVATIVE = 'conservative'  # 保守：保留街道和地标
    LEVEL_MODERATE = 'moderate'          # 适中：去除建筑，保留街道
    LEVEL_AGGRESSIVE = 'aggressive'      # 激进：只保留到区县级别
    
    def __init__(self, simplification_level: str = LEVEL_MODERATE):
        """初始化地址标准化器，加载省市区数据字典
        
        Args:
            simplification_level: 简化级别，可选值：
                - 'conservative': 保守，保留街道名和主要地标
                - 'moderate': 适中，去除建筑物名称，保留街道信息（默认）
                - 'aggressive': 激进，简化到区/县级别
        """
        self.province_data = PROVINCE_DATA
        self.city_abbreviations = CITY_ABBREVIATIONS
        
        # 设置简化级别
        valid_levels = [self.LEVEL_CONSERVATIVE, self.LEVEL_MODERATE, self.LEVEL_AGGRESSIVE]
        if simplification_level not in valid_levels:
            raise ValueError(f"Invalid simplification level: {simplification_level}. Must be one of {valid_levels}")
        self.simplification_level = simplification_level
        
        # 构建别名到标准名称的映射
        self.alias_to_standard = {}
        for province, data in self.province_data.items():
            standard = data["standard"]
            for alias in data["aliases"]:
                self.alias_to_standard[alias] = standard
        
        # 构建城市简称到全称的映射
        self.city_abbr_to_full = {}
        for city, abbrs in self.city_abbreviations.items():
            for abbr in abbrs:
                self.city_abbr_to_full[abbr] = city
    
    def clean_text(self, text: str) -> str:
        """清理文本（去除多余空格、特殊字符）
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text or not isinstance(text, str):
            return ""
        
        # 去除前后空格
        text = text.strip()
        
        # 去除所有不可见字符和控制字符（包括零宽字符）
        text = re.sub(r'[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\u0000-\u001f\u007f-\u009f]', '', text)
        
        # 统一全角空格为半角空格
        text = text.replace('\u3000', ' ')
        text = text.replace('\xa0', ' ')
        
        # 去除多余空格（保留单个空格）
        text = re.sub(r'\s+', ' ', text)
        
        # 统一全角字符为半角（数字、字母、常用标点）
        text = self._full_to_half(text)
        
        # 去除电话号码（11位手机号或带区号的固话）
        text = re.sub(r'1[3-9]\d{9}', '', text)  # 手机号
        text = re.sub(r'0\d{2,3}-?\d{7,8}', '', text)  # 固话
        
        # 去除快递相关关键词
        delivery_keywords = [
            '丰巢', '菜鸟', '韵达', '圆通', '申通', '中通', '顺丰', '京东',
            '快递柜', '智能柜', '近邻宝', '速递易', '格格货栈',
            '快递服务中心', '代收点', '自提点', '取件', '收件', '派件',
            '拼多多进村中转仓', '驿站'
        ]
        for keyword in delivery_keywords:
            text = text.replace(keyword, '')
        
        # 去除特殊编码（如@后面的编码）
        text = re.sub(r'@[A-Za-z0-9]+', '', text)
        
        # 去除括号内的备注信息（如：(距北京工业大学500米)、（贵德集团））
        text = re.sub(r'[（(][^）)]*[）)]', '', text)
        
        # 去除特殊字符（保留中文、数字、字母、常用标点）
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\-,，.。、/]', '', text)
        
        # 去除常见的无用后缀
        text = re.sub(r',\s*\d+$', '', text)  # 去除末尾的 ",000000"
        
        return text.strip()
    
    def _full_to_half(self, text: str) -> str:
        """将全角字符转换为半角字符
        
        Args:
            text: 输入文本
            
        Returns:
            转换后的文本
        """
        result = []
        for char in text:
            code = ord(char)
            # 全角空格
            if code == 0x3000:
                result.append(' ')
            # 全角字符（除空格）范围是0xFF01-0xFF5E
            # 对应的半角字符范围是0x21-0x7E
            elif 0xFF01 <= code <= 0xFF5E:
                result.append(chr(code - 0xFEE0))
            else:
                result.append(char)
        return ''.join(result)
    
    def normalize_admin_divisions(self, address: str) -> str:
        """规范化行政区划名称
        
        将省市区的各种写法统一为标准格式。
        
        Args:
            address: 地址字符串
            
        Returns:
            规范化后的地址
        """
        if not address:
            return ""
        
        result = address
        
        # 检查是否已经有完整的省份名称，如果有则跳过规范化
        has_complete_province = False
        for province_data in self.province_data.values():
            if result.startswith(province_data["standard"]):
                has_complete_province = True
                break
        
        # 如果已经有完整的省份名，不再进行规范化（避免"浙江省"中的"江"被识别为"江苏"）
        if has_complete_province:
            return result
        
        # 按照从长到短的顺序匹配，避免短名称覆盖长名称
        # 例如："内蒙古" 应该在 "内蒙" 之前匹配
        sorted_aliases = sorted(self.alias_to_standard.keys(), key=len, reverse=True)
        
        for alias in sorted_aliases:
            standard = self.alias_to_standard[alias]
            # 使用正则表达式确保完整匹配
            # 匹配开头的情况
            if len(alias) == 1:
                # 单字简称：匹配开头，后面可以是任何中文字符
                pattern = r'^' + re.escape(alias) + r'(?=[\u4e00-\u9fa5])'
            else:
                # 多字名称：匹配开头或者前面是空格/标点的情况
                pattern = r'(^|[\s,，])' + re.escape(alias) + r'(?=[^\u4e00-\u9fa5]|$)'
            
            if re.search(pattern, result):
                if len(alias) == 1:
                    result = re.sub(pattern, standard, result)
                else:
                    result = re.sub(pattern, r'\1' + standard, result)
                break  # 找到一个匹配就停止，避免重复替换
        
        return result
    
    def _add_missing_province_suffix(self, address: str) -> str:
        """智能补全缺失的省份后缀
        
        处理类似"浙江杭州"、"云南曲靖"这样缺少"省"字的地址
        
        Args:
            address: 地址字符串
            
        Returns:
            补全后的地址
        """
        # 只处理明确的省份名（2个字以上），避免单字简称的歧义
        province_names = {
            "浙江": "浙江省",
            "云南": "云南省",
            "河北": "河北省",
            "山西": "山西省",
            "辽宁": "辽宁省",
            "吉林": "吉林省",
            "黑龙江": "黑龙江省",
            "江苏": "江苏省",
            "安徽": "安徽省",
            "福建": "福建省",
            "江西": "江西省",
            "山东": "山东省",
            "河南": "河南省",
            "湖北": "湖北省",
            "湖南": "湖南省",
            "广东": "广东省",
            "海南": "海南省",
            "四川": "四川省",
            "贵州": "贵州省",
            "陕西": "陕西省",
            "甘肃": "甘肃省",
            "青海": "青海省",
            "台湾": "台湾省",
            "内蒙古": "内蒙古自治区",
            "广西": "广西壮族自治区",
            "西藏": "西藏自治区",
            "宁夏": "宁夏回族自治区",
            "新疆": "新疆维吾尔自治区",
        }
        
        for province, standard in province_names.items():
            # 检查是否以省份名开头但没有完整的标准名称
            if address.startswith(province) and not address.startswith(standard):
                # 获取省份名后面的部分
                after_province = address[len(province):]
                
                # 确保后面不是"省"或"自治区"的一部分，且后面有内容
                if after_province and not after_province.startswith(("省", "自治区")):
                    # 替换省份名为标准名称
                    address = standard + after_province
                    break
        
        return address
    
    def _remove_duplicate_divisions(self, address: str) -> str:
        """去除重复的行政区划名称
        
        Args:
            address: 地址字符串
            
        Returns:
            去除重复后的地址
        """
        # 去除重复的省份（如"北京市北京市" -> "北京市"）
        for province_data in self.province_data.values():
            standard = province_data["standard"]
            # 匹配连续出现的相同省份名称
            pattern = r'(' + re.escape(standard) + r')[\s]*\1'
            address = re.sub(pattern, r'\1', address)
            
            # 处理简称+全称的情况（如"京北京市" -> "北京市"，"沪上海市" -> "上海市"）
            for alias in province_data["aliases"]:
                if len(alias) <= 2 and alias != standard:
                    # 匹配：简称+全称
                    pattern = r'\b' + re.escape(alias) + r'[\s]*' + re.escape(standard)
                    address = re.sub(pattern, standard, address)
        
        # 去除重复的市名（如"深圳市深圳市" -> "深圳市"）
        # 匹配模式：XX市XX市
        address = re.sub(r'([\u4e00-\u9fa5]{2,}市)[\s]*\1', r'\1', address)
        
        # 去除重复的区县（如"朝阳区朝阳区" -> "朝阳区"）
        address = re.sub(r'([\u4e00-\u9fa5]{2,}[区县])[\s]*\1', r'\1', address)
        
        # 去除重复的街道（如"龙城街道龙城街道" -> "龙城街道"）
        address = re.sub(r'([\u4e00-\u9fa5]{2,}街道)[\s]*\1', r'\1', address)
        
        # 去除重复的镇（如"川沙新镇川沙新镇" -> "川沙新镇"）
        address = re.sub(r'([\u4e00-\u9fa5]{2,}[镇乡])[\s]*\1', r'\1', address)
        
        return address
    
    def expand_abbreviations(self, address: str) -> str:
        """展开地址简称
        
        将省份和城市的简称展开为全称。
        
        Args:
            address: 地址字符串
            
        Returns:
            展开简称后的地址
        """
        if not address:
            return ""
        
        result = address
        
        # 展开城市简称
        for abbr, full_name in self.city_abbr_to_full.items():
            # 只在开头或者特定位置匹配简称
            pattern = r'(^|[\s,，])' + re.escape(abbr) + r'(?=[市区县]|[\s,，]|$)'
            if re.search(pattern, result):
                result = re.sub(pattern, r'\1' + full_name, result)
        
        return result
    
    def standardize(self, address: str) -> str:
        """标准化单个地址
        
        组合所有标准化步骤：清理文本 → 去除重复 → 补全省份 → 展开简称 → 规范化行政区划 → 简化地址
        
        Args:
            address: 原始地址字符串
            
        Returns:
            标准化后的地址字符串
        """
        if not address or not isinstance(address, str):
            return ""
        
        # 步骤1: 清理文本
        result = self.clean_text(address)
        
        # 步骤2: 去除重复（在展开简称之前）
        result = self._remove_duplicate_divisions(result)
        
        # 步骤3: 补全省份后缀（在规范化之前，避免"江"被识别为"江苏"）
        result = self._add_missing_province_suffix(result)
        
        # 步骤4: 展开简称
        result = self.expand_abbreviations(result)
        
        # 步骤5: 规范化行政区划
        result = self.normalize_admin_divisions(result)
        
        # 步骤6: 再次去除重复（规范化后可能产生新的重复）
        result = self._remove_duplicate_divisions(result)
        
        # 步骤7: 简化地址（去除过于详细的信息，保留到街道/路级别）
        result = self._simplify_address(result)
        
        return result
    
    def _simplify_address(self, address: str, level: str = None) -> str:
        """简化地址，根据配置的级别保留不同程度的信息
        
        去除门牌号、楼栋号、单元号等过于详细的信息，
        提高地理编码的成功率。
        
        Args:
            address: 地址字符串
            level: 简化级别，如果为None则使用实例配置的级别
                - 'conservative': 保留街道和地标，只去除门牌号
                - 'moderate': 去除建筑物名称，保留街道信息
                - 'aggressive': 简化到区/县级别
            
        Returns:
            简化后的地址
        """
        # 使用指定级别或实例配置的级别
        if level is None:
            level = self.simplification_level
        
        # 先保存原始地址，用于最后的fallback
        original = address
        
        # 所有级别都去除门牌号、楼栋号、单元号等详细信息
        address = re.sub(r'\d+号.*$', '', address)  # 去除门牌号及之后的所有内容
        address = re.sub(r'[A-Z]\d+.*$', '', address)  # 去除F11楼这样的
        address = re.sub(r'\d+[栋幢].*$', '', address)
        address = re.sub(r'\d+单元.*$', '', address)
        address = re.sub(r'\d+[室房].*$', '', address)
        address = re.sub(r'\d+[层楼].*$', '', address)
        address = re.sub(r'第?\d+[期组].*$', '', address)
        
        if level == self.LEVEL_AGGRESSIVE:
            # 激进模式：只保留到区/县级别
            return self._simplify_to_district(address, original)
        
        elif level == self.LEVEL_MODERATE:
            # 适中模式：去除建筑物名称，保留街道信息
            return self._simplify_to_street(address, original)
        
        elif level == self.LEVEL_CONSERVATIVE:
            # 保守模式：只去除门牌号，保留街道和地标
            return self._simplify_conservative(address, original)
        
        else:
            # 默认使用适中模式
            return self._simplify_to_street(address, original)
    
    def _simplify_conservative(self, address: str, original: str) -> str:
        """保守简化：保留街道和地标，只去除门牌号和单元号
        
        Args:
            address: 已去除门牌号的地址
            original: 原始地址
            
        Returns:
            简化后的地址
        """
        # 只去除方位描述
        address = re.sub(r'[东南西北]侧', '', address)
        address = re.sub(r'[东南西北]边', '', address)
        address = re.sub(r'对面', '', address)
        address = re.sub(r'附近', '', address)
        
        # 去除多余空格
        address = re.sub(r'\s+', '', address)
        
        # 如果简化后地址太短，返回原始地址
        if len(address) < 6:
            return original
        
        return address
    
    def _simplify_to_street(self, address: str, original: str) -> str:
        """适中简化：去除建筑物名称，保留街道信息
        
        Args:
            address: 已去除门牌号的地址
            original: 原始地址
            
        Returns:
            简化后的地址
        """
        # 去除学校、医院等机构名称（只去除机构名本身）
        institution_keywords = ['小学', '中学', '高中', '初中', '职中', '技校', '大学', '学院', '学校', '幼儿园', '培训中心', '医院', '卫生院', '诊所', '卫生所', '保健站']
        for keyword in institution_keywords:
            pattern = r'((?:区|县|旗|街道|镇|乡))[\u4e00-\u9fa5]{0,12}' + keyword + r'$'
            match = re.search(pattern, address)
            if match:
                address = address[:match.start() + len(match.group(1))]
                break
        
        # 去除公司、商铺名称
        business_keywords = ['有限公司', '公司', '集团', '企业', '便利店', '超市', '商店', '小卖部', '专卖店', '餐厅', '饭店', '酒店', '宾馆', '旅馆', '网吧']
        for keyword in business_keywords:
            pattern = r'((?:区|县|旗|街道|镇|乡|路|街|大道|道))[\u4e00-\u9fa5]{0,15}' + keyword + r'$'
            match = re.search(pattern, address)
            if match:
                address = address[:match.start() + len(match.group(1))]
                break
        
        # 去除小区、大厦、广场等建筑物名称
        building_keywords = ['小区', '社区', '花园', '公馆', '苑', '园', '庄', '居', '村', '寓', '大厦', '大楼', '商厦', '写字楼', '办公楼', '广场', '中心', '城', '工业区', '开发区', '科技园', '产业园', '工业园', '商业城', '商贸城', '批发市场', '市场', '书院']
        for keyword in building_keywords:
            pattern = r'((?:区|县|旗|街道|镇|乡|路|街|大道|道))[\u4e00-\u9fa5]{0,12}' + keyword + r'$'
            match = re.search(pattern, address)
            if match:
                address = address[:match.start() + len(match.group(1))]
                break
        
        # 去除方位描述
        address = re.sub(r'[东南西北]侧', '', address)
        address = re.sub(r'[东南西北]边', '', address)
        address = re.sub(r'对面', '', address)
        address = re.sub(r'附近', '', address)
        
        # 去除"与XX路交叉"这样的描述
        address = re.sub(r'与[\u4e00-\u9fa5]+(?:路|街|道|大道)', '', address)
        
        # 去除多余空格
        address = re.sub(r'\s+', '', address)
        
        # 如果简化后地址太短，返回原始地址
        if len(address) < 6:
            return original
        
        return address
    
    def _simplify_to_district(self, address: str, original: str) -> str:
        """激进简化：只保留到区/县级别
        
        Args:
            address: 已去除门牌号的地址
            original: 原始地址
            
        Returns:
            简化后的地址
        """
        # 提取省市区
        pattern = r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))?([\u4e00-\u9fa5]+市)?([\u4e00-\u9fa5]+(?:区|县|旗))'
        match = re.search(pattern, address)
        
        if match:
            parts = [p for p in match.groups() if p]
            if parts:
                simplified = ''.join(parts)
                # 确保至少有省市区三级
                if len(simplified) >= 6:
                    return simplified
        
        # 如果无法提取到区县级别，尝试保留到市级别
        pattern = r'([\u4e00-\u9fa5]+(?:省|市|自治区|特别行政区))?([\u4e00-\u9fa5]+市)'
        match = re.search(pattern, address)
        
        if match:
            parts = [p for p in match.groups() if p]
            if parts:
                simplified = ''.join(parts)
                if len(simplified) >= 4:
                    return simplified
        
        # 如果还是无法简化，返回原始地址
        if len(address) < 6:
            return original
        
        return address
    
    def standardize_batch(self, addresses: pd.Series) -> pd.Series:
        """批量标准化地址
        
        Args:
            addresses: 包含地址的 pandas Series
            
        Returns:
            标准化后的地址 Series
        """
        if addresses is None or len(addresses) == 0:
            return pd.Series(dtype=str)
        
        # 使用 apply 方法批量处理
        return addresses.apply(self.standardize)
