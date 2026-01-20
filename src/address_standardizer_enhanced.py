"""
增强版地址标准化器模块

集成 cpca (Chinese Province City Area) 开源库，大幅提升地址解析准确率。
"""

import re
import pandas as pd
from typing import Dict, List, Tuple, Optional
import cpca

from src.address_standardizer import AddressStandardizer


class AddressStandardizerEnhanced(AddressStandardizer):
    """增强版地址标准化器类
    
    在原有标准化器基础上，集成 cpca 库进行智能地址解析。
    cpca 使用 Aho-Corasick 自动机算法，能够准确识别省市区信息。
    """
    
    def __init__(self, simplification_level: str = 'moderate', config: dict = None):
        """初始化增强版地址标准化器
        
        Args:
            simplification_level: 简化级别 ('conservative', 'moderate', 'aggressive')
            config: 配置字典（可选）
        """
        super().__init__(simplification_level)
        # cpca 会自动加载内置的省市区数据
        self.use_cpca = True
        
        # 初始化清理引擎
        self.cleaning_engine = CleaningEngine()
        
        # 初始化简化引擎
        max_length = 50
        if config:
            standardization_config = config.get('address_standardization', {})
            max_length = standardization_config.get('max_address_length', 50)
        
        self.simplification_engine = SimplificationEngine(
            level=simplification_level,
            max_length=max_length
        )
    
    def standardize(self, address: str) -> str:
        """标准化单个地址（增强版）
        
        使用 cpca 进行智能解析，然后进行清理和格式化。
        
        Args:
            address: 原始地址字符串
            
        Returns:
            标准化后的地址字符串
        """
        if not address or not isinstance(address, str):
            return ""
        
        # 步骤1: 使用 CleaningEngine 清理文本
        cleaned = self.cleaning_engine.clean_all(address)
        
        if not cleaned:
            return ""
        
        try:
            # 步骤2: 使用 cpca 进行智能解析
            df = cpca.transform([cleaned])
            
            if df.empty:
                # 如果 cpca 解析失败，使用原有方法
                return super().standardize(address)
            
            # 提取解析结果
            row = df.iloc[0]
            province = str(row['省']) if pd.notna(row['省']) else ''
            city = str(row['市']) if pd.notna(row['市']) else ''
            area = str(row['区']) if pd.notna(row['区']) else ''
            detail = str(row['地址']) if pd.notna(row['地址']) else ''
            
            # 步骤3: 组合标准化地址
            result = self._build_standard_address(province, city, area, detail)
            
            # 步骤4: 使用 SimplificationEngine 简化地址
            parsed = {
                'province': province,
                'city': city,
                'area': area,
                'detail': detail
            }
            result = self.simplification_engine.simplify(result, parsed)
            
            return result
            
        except Exception as e:
            # 如果 cpca 出错，降级到原有方法
            return super().standardize(address)
    
    def _build_standard_address(self, province: str, city: str, area: str, detail: str) -> str:
        """构建标准化地址
        
        Args:
            province: 省份
            city: 城市
            area: 区县
            detail: 详细地址
            
        Returns:
            组合后的标准化地址
        """
        parts = []
        
        # 添加省份
        if province and province != 'nan':
            parts.append(province)
        
        # 添加城市（避免重复，如"上海市上海市"）
        if city and city != 'nan':
            # 如果城市名和省份名相同（直辖市），不重复添加
            if not (province and city in province):
                parts.append(city)
        
        # 添加区县
        if area and area != 'nan':
            parts.append(area)
        
        # 添加详细地址（如果有）
        if detail and detail != 'nan' and detail.strip():
            parts.append(detail)
        
        return ''.join(parts)
    
    def standardize_batch(self, addresses: pd.Series) -> pd.Series:
        """批量标准化地址（增强版）
        
        使用 cpca 的批量处理能力，提高效率。
        
        Args:
            addresses: 包含地址的 pandas Series
            
        Returns:
            标准化后的地址 Series
        """
        if addresses is None or len(addresses) == 0:
            return pd.Series(dtype=str)
        
        try:
            # 先使用 CleaningEngine 清理所有地址
            cleaned_addresses = addresses.apply(lambda x: self.cleaning_engine.clean_all(x) if x else '')
            
            # 使用 cpca 批量解析
            df = cpca.transform(cleaned_addresses.tolist())
            
            # 构建标准化地址
            standardized = []
            for idx, row in df.iterrows():
                province = str(row['省']) if pd.notna(row['省']) else ''
                city = str(row['市']) if pd.notna(row['市']) else ''
                area = str(row['区']) if pd.notna(row['区']) else ''
                detail = str(row['地址']) if pd.notna(row['地址']) else ''
                
                # 组合地址
                addr = self._build_standard_address(province, city, area, detail)
                
                # 使用 SimplificationEngine 简化地址
                parsed = {
                    'province': province,
                    'city': city,
                    'area': area,
                    'detail': detail
                }
                addr = self.simplification_engine.simplify(addr, parsed)
                standardized.append(addr)
            
            return pd.Series(standardized, index=addresses.index)
            
        except Exception as e:
            # 如果批量处理失败，降级到逐个处理
            return addresses.apply(self.standardize)
    
    def parse_address(self, address: str) -> Dict[str, str]:
        """解析地址为结构化数据
        
        返回省市区和详细地址的字典。
        
        Args:
            address: 原始地址字符串
            
        Returns:
            包含省市区和详细地址的字典
        """
        if not address or not isinstance(address, str):
            return {
                'province': '',
                'city': '',
                'area': '',
                'detail': '',
                'adcode': ''
            }
        
        try:
            # 使用 CleaningEngine 清理地址
            cleaned = self.cleaning_engine.clean_all(address)
            
            # 使用 cpca 解析
            df = cpca.transform([cleaned])
            
            if df.empty:
                return {
                    'province': '',
                    'city': '',
                    'area': '',
                    'detail': cleaned,
                    'adcode': ''
                }
            
            row = df.iloc[0]
            return {
                'province': str(row['省']) if pd.notna(row['省']) else '',
                'city': str(row['市']) if pd.notna(row['市']) else '',
                'area': str(row['区']) if pd.notna(row['区']) else '',
                'detail': str(row['地址']) if pd.notna(row['地址']) else '',
                'adcode': str(row['adcode']) if pd.notna(row['adcode']) else ''
            }
            
        except Exception as e:
            return {
                'province': '',
                'city': '',
                'area': '',
                'detail': address,
                'adcode': ''
            }



class CleaningEngine:
    """地址清理引擎
    
    负责去除地址中的各种干扰信息，包括：
    - 电话号码（手机号、固话、带区号号码）
    - 收件人信息（姓名+称谓）
    - 商铺名称（便利店、超市、餐厅等）
    - 快递相关信息（丰巢、菜鸟、驿站等）
    - 特殊符号（@、#、*、emoji等）
    - 配送指令（放门口、联系等）
    """
    
    # 电话号码模式
    PHONE_PATTERNS = [
        r'1[3-9]\d{9}',  # 手机号
        r'\d{3,4}[-\s]?\d{7,8}',  # 固话（带或不带连字符/空格）
        r'\(\d{3,4}\)\s*\d{7,8}',  # 带括号的区号
        r'\d{3,4}\s+\d{7,8}',  # 区号+空格+号码
    ]
    
    # 收件人称谓
    RECIPIENT_TITLES = ['先生', '女士', '小姐', '同志', '师傅', '老师']
    
    # 商铺关键词
    SHOP_KEYWORDS = [
        '便利店', '超市', '商店', '店铺', '餐厅', '饭店', '酒店', '宾馆',
        '旅馆', '招待所', '茶馆', '咖啡', '奶茶', '烘焙', '面包', '蛋糕',
        '药店', '药房', '诊所', '美容', '理发', '发廊', '美发', '洗浴',
        '足浴', '按摩', '健身', '瑜伽', '网吧', '书店', '文具', '花店',
        '水果', '蔬菜', '肉店', '海鲜', '烟酒', '茶叶', '五金', '建材',
        '家具', '电器', '手机', '数码', '服装', '鞋帽', '箱包', '化妆',
        '珠宝', '眼镜', '钟表', '玩具', '母婴', '宠物', '汽修', '洗车'
    ]
    
    # 快递关键词
    DELIVERY_KEYWORDS = [
        '丰巢', '菜鸟', '驿站', '快递柜', '代收点', '自提点', '快递站',
        '速递', '快递', '包裹', '邮政', '邮局', '邮寄', '配送', '派送',
        '收件', '取件', '寄件', '近邻宝', '云柜', '格格', '小兔', '兔喜'
    ]
    
    # 配送指令关键词
    DELIVERY_INSTRUCTIONS = [
        '放门口', '放门卫', '放保安', '放物业', '送货上门', '送到家',
        '联系', '电话', '拨打', '打电话', '来电', '致电', '请联系',
        '到了联系', '到了打电话', '先联系', '提前联系', '务必联系',
        '不要放', '拒绝', '禁止', '请勿', '严禁', '本人签收', '本人验货',
        '亲自签收', '当面签收', '验货', '开箱验货'
    ]
    
    def __init__(self):
        """初始化清理引擎"""
        # 编译正则表达式以提高性能
        self.phone_regex = re.compile('|'.join(self.PHONE_PATTERNS))
        self.shop_regex = re.compile('|'.join(self.SHOP_KEYWORDS))
        self.delivery_regex = re.compile('|'.join(self.DELIVERY_KEYWORDS))
        self.instruction_regex = re.compile('|'.join(self.DELIVERY_INSTRUCTIONS))
    
    def remove_phone_numbers(self, text: str) -> str:
        """去除电话号码
        
        Args:
            text: 输入文本
            
        Returns:
            去除电话号码后的文本
        """
        if not text:
            return text
        
        # 去除所有匹配的电话号码
        result = self.phone_regex.sub('', text)
        
        # 清理多余的空格和标点
        result = re.sub(r'\s+', '', result)
        result = re.sub(r'[-\s]+', '', result)
        
        return result
    
    def remove_recipient_info(self, text: str) -> str:
        """去除收件人信息
        
        Args:
            text: 输入文本
            
        Returns:
            去除收件人信息后的文本
        """
        if not text:
            return text
        
        result = text
        
        # 去除姓名+称谓模式（例如：张三先生、李四女士）
        # 匹配：1-4个中文字符 + 称谓
        for title in self.RECIPIENT_TITLES:
            pattern = r'[\u4e00-\u9fa5]{1,4}' + title
            result = re.sub(pattern, '', result)
        
        # 去除单独的称谓
        for title in self.RECIPIENT_TITLES:
            result = result.replace(title, '')
        
        # 去除常见的收件人标记
        result = re.sub(r'收件人[:：]?', '', result)
        result = re.sub(r'姓名[:：]?', '', result)
        
        return result
    
    def remove_shop_names(self, text: str) -> str:
        """去除商铺名称
        
        Args:
            text: 输入文本
            
        Returns:
            去除商铺名称后的文本
        """
        if not text:
            return text
        
        # 去除商铺关键词
        result = self.shop_regex.sub('', text)
        
        # 去除常见的商铺名称模式
        # 例如：XX便利店、XX超市、XX餐厅
        result = re.sub(r'[\u4e00-\u9fa5]+(' + '|'.join(self.SHOP_KEYWORDS) + ')', '', result)
        
        return result
    
    def remove_delivery_info(self, text: str) -> str:
        """去除快递相关信息
        
        Args:
            text: 输入文本
            
        Returns:
            去除快递信息后的文本
        """
        if not text:
            return text
        
        # 去除快递关键词
        result = self.delivery_regex.sub('', text)
        
        # 去除快递柜编号（例如：柜号123、格口456）
        result = re.sub(r'[柜格]号?\d+', '', result)
        result = re.sub(r'[柜格]口\d+', '', result)
        
        return result
    
    def remove_special_symbols(self, text: str) -> str:
        """去除特殊符号
        
        Args:
            text: 输入文本
            
        Returns:
            去除特殊符号后的文本
        """
        if not text:
            return text
        
        result = text
        
        # 去除特殊符号
        result = re.sub(r'[@#*~`!$%^&+=<>?/\\|]', '', result)
        
        # 去除emoji和其他Unicode特殊字符
        # 保留中文、英文、数字、基本标点
        result = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\-()（）,，.。、:：;；]', '', result)
        
        # 去除零宽字符和不可见字符
        result = re.sub(r'[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]', '', result)
        
        return result
    
    def remove_delivery_instructions(self, text: str) -> str:
        """去除配送指令
        
        Args:
            text: 输入文本
            
        Returns:
            去除配送指令后的文本
        """
        if not text:
            return text
        
        # 去除配送指令关键词
        result = self.instruction_regex.sub('', text)
        
        # 去除括号内的配送指令
        # 例如：(放门口)、（请联系）
        result = re.sub(r'[（(][^)）]*(' + '|'.join(self.DELIVERY_INSTRUCTIONS) + ')[^)）]*[)）]', '', result)
        
        return result
    
    def clean_all(self, text: str) -> str:
        """执行所有清理操作
        
        按照以下顺序清理：
        1. 去除电话号码
        2. 去除收件人信息
        3. 去除配送指令
        4. 去除快递信息
        5. 去除商铺名称
        6. 去除特殊符号
        
        Args:
            text: 输入文本
            
        Returns:
            清理后的文本
        """
        if not text:
            return text
        
        result = text
        
        # 按顺序执行清理
        result = self.remove_phone_numbers(result)
        result = self.remove_recipient_info(result)
        result = self.remove_delivery_instructions(result)
        result = self.remove_delivery_info(result)
        result = self.remove_shop_names(result)
        result = self.remove_special_symbols(result)
        
        # 清理多余的空格
        result = re.sub(r'\s+', '', result)
        
        # 清理多余的标点
        result = re.sub(r'[,，.。、:：;；]+', '', result)
        
        return result.strip()



class SimplificationEngine:
    """地址简化引擎
    
    根据配置的简化级别智能简化地址：
    - Conservative: 保留到小区/建筑物级别
    - Moderate: 保留到街道/路级别
    - Aggressive: 只保留到区县级别
    """
    
    def __init__(self, level: str = 'moderate', max_length: int = 50):
        """初始化简化引擎
        
        Args:
            level: 简化级别 ('conservative', 'moderate', 'aggressive')
            max_length: 最大地址长度
        """
        self.level = level.lower()
        self.max_length = max_length
        
        if self.level not in ['conservative', 'moderate', 'aggressive']:
            self.level = 'moderate'
    
    def simplify(self, address: str, parsed: Dict[str, str]) -> str:
        """根据级别简化地址
        
        Args:
            address: 完整地址
            parsed: 解析后的地址结构（包含province, city, area, detail）
            
        Returns:
            简化后的地址
        """
        if not address:
            return address
        
        # 根据级别选择简化方法
        if self.level == 'conservative':
            result = self.simplify_conservative(address, parsed)
        elif self.level == 'aggressive':
            result = self.simplify_aggressive(address, parsed)
        else:  # moderate
            result = self.simplify_moderate(address, parsed)
        
        # 截断过长地址
        result = self.truncate_if_needed(result)
        
        return result
    
    def simplify_conservative(self, address: str, parsed: Dict[str, str]) -> str:
        """保守简化：保留到小区/建筑物级别
        
        保留：省+市+区+街道+小区/建筑物名
        去除：楼栋号、单元号、房间号
        
        Args:
            address: 完整地址
            parsed: 解析后的地址结构
            
        Returns:
            简化后的地址
        """
        province = parsed.get('province', '')
        city = parsed.get('city', '')
        area = parsed.get('area', '')
        detail = parsed.get('detail', '')
        
        # 从详细地址中提取街道和小区/建筑物
        street_and_community = self._extract_street_and_community(detail)
        
        # 组合地址
        parts = [p for p in [province, city, area, street_and_community] if p]
        result = ''.join(parts)
        
        # 去除楼栋号、单元号、房间号
        result = self._remove_building_details(result)
        
        return result
    
    def simplify_moderate(self, address: str, parsed: Dict[str, str]) -> str:
        """适度简化：保留到街道/路级别
        
        保留：省+市+区+街道/路名
        去除：小区名、楼栋号、单元号、房间号
        
        Args:
            address: 完整地址
            parsed: 解析后的地址结构
            
        Returns:
            简化后的地址
        """
        province = parsed.get('province', '')
        city = parsed.get('city', '')
        area = parsed.get('area', '')
        detail = parsed.get('detail', '')
        
        # 从详细地址中只提取街道/路名
        street = self._extract_street(detail)
        
        # 组合地址
        parts = [p for p in [province, city, area, street] if p]
        result = ''.join(parts)
        
        return result
    
    def simplify_aggressive(self, address: str, parsed: Dict[str, str]) -> str:
        """激进简化：只保留到区县级别
        
        保留：省+市+区
        去除：所有详细地址信息
        
        Args:
            address: 完整地址
            parsed: 解析后的地址结构
            
        Returns:
            简化后的地址
        """
        province = parsed.get('province', '')
        city = parsed.get('city', '')
        area = parsed.get('area', '')
        
        # 只组合省市区
        parts = [p for p in [province, city, area] if p]
        result = ''.join(parts)
        
        return result
    
    def _extract_street_and_community(self, detail: str) -> str:
        """从详细地址中提取街道和小区/建筑物名
        
        Args:
            detail: 详细地址
            
        Returns:
            街道+小区/建筑物名
        """
        if not detail:
            return ''
        
        # 匹配街道/路/镇/乡 + 小区/大厦/广场/中心等
        patterns = [
            r'([\u4e00-\u9fa5]+(?:街道|街|路|大道|道|镇|乡|村))[\s]*([\u4e00-\u9fa5]+(?:小区|花园|公寓|大厦|广场|中心|城|园|苑|府|居|庄|里|村))',
            r'([\u4e00-\u9fa5]+(?:街道|街|路|大道|道|镇|乡|村))',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, detail)
            if match:
                return match.group(0)
        
        # 如果没有匹配到，尝试只提取小区/建筑物名
        pattern = r'([\u4e00-\u9fa5]+(?:小区|花园|公寓|大厦|广场|中心|城|园|苑|府|居|庄|里|村))'
        match = re.search(pattern, detail)
        if match:
            return match.group(0)
        
        return ''
    
    def _extract_street(self, detail: str) -> str:
        """从详细地址中只提取街道/路名
        
        Args:
            detail: 详细地址
            
        Returns:
            街道/路名
        """
        if not detail:
            return ''
        
        # 匹配街道/路/镇/乡
        pattern = r'([\u4e00-\u9fa5]+(?:街道|街|路|大道|道|镇|乡|村))'
        match = re.search(pattern, detail)
        
        if match:
            return match.group(0)
        
        return ''
    
    def _remove_building_details(self, address: str) -> str:
        """去除楼栋号、单元号、房间号等详细信息
        
        Args:
            address: 地址
            
        Returns:
            去除详细信息后的地址
        """
        if not address:
            return address
        
        result = address
        
        # 去除楼栋号（例如：1号楼、A栋、3幢）
        result = re.sub(r'\d+号楼', '', result)
        result = re.sub(r'[A-Z]栋', '', result)
        result = re.sub(r'\d+幢', '', result)
        result = re.sub(r'\d+座', '', result)
        
        # 去除单元号（例如：1单元、A单元）
        result = re.sub(r'\d+单元', '', result)
        result = re.sub(r'[A-Z]单元', '', result)
        
        # 去除房间号（例如：101室、2-301）
        result = re.sub(r'\d+室', '', result)
        result = re.sub(r'\d+-\d+', '', result)
        result = re.sub(r'\d+层', '', result)
        result = re.sub(r'\d+楼', '', result)
        
        return result
    
    def truncate_if_needed(self, address: str, max_length: int = None) -> str:
        """截断过长地址
        
        Args:
            address: 地址
            max_length: 最大长度（可选，默认使用初始化时的值）
            
        Returns:
            截断后的地址
        """
        if not address:
            return address
        
        max_len = max_length if max_length is not None else self.max_length
        
        if len(address) <= max_len:
            return address
        
        # 截断到最大长度
        return address[:max_len]
    
    def keep_first_house_number(self, address: str) -> str:
        """只保留第一个门牌号
        
        Args:
            address: 地址
            
        Returns:
            只保留第一个门牌号的地址
        """
        if not address:
            return address
        
        # 匹配门牌号模式（例如：123号、456-789号）
        pattern = r'(\d+(?:-\d+)?号)'
        matches = re.findall(pattern, address)
        
        if len(matches) <= 1:
            return address
        
        # 只保留第一个门牌号，去除其他
        first_number = matches[0]
        result = address
        
        for i, match in enumerate(matches):
            if i > 0:  # 跳过第一个
                result = result.replace(match, '', 1)
        
        return result
    
    def handle_parentheses(self, address: str) -> str:
        """处理括号内容
        
        根据简化级别决定是否保留括号内容：
        - Conservative: 保留括号内容
        - Moderate: 去除括号内容
        - Aggressive: 去除括号内容
        
        Args:
            address: 地址
            
        Returns:
            处理后的地址
        """
        if not address:
            return address
        
        if self.level == 'conservative':
            # 保留括号内容
            return address
        else:
            # 去除括号及其内容
            result = re.sub(r'[（(][^)）]*[)）]', '', address)
            return result
