"""
地理编码缓存模块

管理地理编码结果的缓存，支持精确匹配和相似度匹配。
使用JSON文件存储，支持TTL和LRU淘汰策略。
"""

import json
import hashlib
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from pathlib import Path


class GeocodeCache:
    """地理编码缓存管理器
    
    功能：
    - 精确匹配缓存查找
    - 相似度匹配（Levenshtein距离）
    - TTL过期管理
    - LRU淘汰策略
    - 缓存统计
    - 导入导出
    """
    
    def __init__(self, config: dict):
        """初始化缓存管理器
        
        Args:
            config: 配置字典，包含缓存相关配置
        """
        self.config = config
        cache_config = config.get('cache', {})
        
        # 缓存配置
        self.enabled = cache_config.get('enabled', True)
        self.file_path = cache_config.get('file_path', 'cache/geocode_cache.json')
        self.ttl_days = cache_config.get('ttl_days', 30)
        self.max_entries = cache_config.get('max_entries', 10000)
        
        # 相似度匹配配置
        similarity_config = cache_config.get('similarity_matching', {})
        self.similarity_enabled = similarity_config.get('enabled', True)
        self.similarity_threshold = similarity_config.get('threshold', 0.9)
        
        # 缓存数据结构
        self.cache_store = {
            'cache_version': '1.0',
            'created_at': datetime.now().isoformat(),
            'entries': {}
        }
        
        # 统计信息
        self.stats = {
            'total_hits': 0,
            'exact_hits': 0,
            'similar_hits': 0,
            'misses': 0
        }
        
        # 加载现有缓存
        if self.enabled:
            self._load_cache()
    
    def _load_cache(self):
        """从文件加载缓存"""
        if not os.path.exists(self.file_path):
            return
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.cache_store = data
                
                # 清理过期条目
                self._cleanup_expired()
                
        except (json.JSONDecodeError, IOError) as e:
            # 缓存文件损坏或无法读取，创建新缓存
            print(f"警告: 无法加载缓存文件 {self.file_path}: {e}")
            print("将创建新的缓存文件")
    
    def _save_cache(self):
        """保存缓存到文件"""
        if not self.enabled:
            return
        
        try:
            # 确保目录存在
            cache_dir = os.path.dirname(self.file_path)
            if cache_dir:
                os.makedirs(cache_dir, exist_ok=True)
            
            # 保存到文件
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(self.cache_store, f, ensure_ascii=False, indent=2)
                
        except IOError as e:
            print(f"警告: 无法保存缓存文件 {self.file_path}: {e}")
    
    def _generate_hash(self, address: str) -> str:
        """生成地址哈希
        
        Args:
            address: 地址字符串
            
        Returns:
            地址的MD5哈希值
        """
        return hashlib.md5(address.encode('utf-8')).hexdigest()
    
    def _cleanup_expired(self):
        """清理过期的缓存条目"""
        if self.ttl_days <= 0:
            return  # TTL为0表示永不过期
        
        now = datetime.now()
        expired_keys = []
        
        for key, entry in self.cache_store['entries'].items():
            cached_at = datetime.fromisoformat(entry['cached_at'])
            if now - cached_at > timedelta(days=self.ttl_days):
                expired_keys.append(key)
        
        # 删除过期条目
        for key in expired_keys:
            del self.cache_store['entries'][key]
        
        if expired_keys:
            self._save_cache()
    
    def get(self, address: str) -> Optional[Dict]:
        """精确匹配查找缓存
        
        Args:
            address: 查询地址
            
        Returns:
            缓存的地理编码结果，如果未找到返回None
        """
        if not self.enabled:
            return None
        
        addr_hash = self._generate_hash(address)
        entry = self.cache_store['entries'].get(addr_hash)
        
        if entry:
            # 检查是否过期
            if self._check_ttl(entry):
                # 更新命中次数
                entry['hit_count'] = entry.get('hit_count', 0) + 1
                entry['last_hit'] = datetime.now().isoformat()
                self._save_cache()
                
                # 更新统计
                self.stats['total_hits'] += 1
                self.stats['exact_hits'] += 1
                
                return {
                    'latitude': entry['latitude'],
                    'longitude': entry['longitude'],
                    'confidence': entry['confidence'],
                    'formatted_address': entry.get('formatted_address', ''),
                    'service': entry.get('service', 'unknown'),
                    'coord_system': entry.get('coord_system', 'GCJ-02')
                }
            else:
                # 过期，删除条目
                del self.cache_store['entries'][addr_hash]
                self._save_cache()
        
        self.stats['misses'] += 1
        return None
    
    def _check_ttl(self, entry: Dict) -> bool:
        """检查缓存条目是否过期
        
        Args:
            entry: 缓存条目
            
        Returns:
            True如果未过期，False如果已过期
        """
        if self.ttl_days <= 0:
            return True  # 永不过期
        
        cached_at = datetime.fromisoformat(entry['cached_at'])
        return datetime.now() - cached_at <= timedelta(days=self.ttl_days)
    
    def calculate_similarity(self, addr1: str, addr2: str) -> float:
        """计算两个地址的相似度
        
        使用Levenshtein距离算法计算相似度。
        
        Args:
            addr1: 第一个地址
            addr2: 第二个地址
            
        Returns:
            相似度分数 (0.0-1.0)，1.0表示完全相同
        """
        # 使用Levenshtein距离
        distance = self._levenshtein_distance(addr1, addr2)
        max_len = max(len(addr1), len(addr2))
        
        if max_len == 0:
            return 1.0
        
        similarity = 1.0 - (distance / max_len)
        return max(0.0, min(1.0, similarity))
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """计算Levenshtein距离
        
        Args:
            s1: 第一个字符串
            s2: 第二个字符串
            
        Returns:
            编辑距离
        """
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # 插入、删除、替换的成本
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def find_similar(self, address: str, threshold: float = None) -> Optional[Dict]:
        """相似度匹配查找缓存
        
        Args:
            address: 查询地址
            threshold: 相似度阈值，如果为None则使用配置的阈值
            
        Returns:
            最相似的缓存条目，如果相似度低于阈值返回None
        """
        if not self.enabled or not self.similarity_enabled:
            return None
        
        if threshold is None:
            threshold = self.similarity_threshold
        
        best_match = None
        best_similarity = 0.0
        
        for entry in self.cache_store['entries'].values():
            cached_address = entry['address']
            similarity = self.calculate_similarity(address, cached_address)
            
            if similarity > best_similarity and similarity >= threshold:
                best_similarity = similarity
                best_match = entry
        
        if best_match and self._check_ttl(best_match):
            # 更新命中次数
            best_match['hit_count'] = best_match.get('hit_count', 0) + 1
            best_match['last_hit'] = datetime.now().isoformat()
            self._save_cache()
            
            # 更新统计
            self.stats['total_hits'] += 1
            self.stats['similar_hits'] += 1
            
            return {
                'latitude': best_match['latitude'],
                'longitude': best_match['longitude'],
                'confidence': best_match['confidence'],
                'formatted_address': best_match.get('formatted_address', ''),
                'service': best_match.get('service', 'unknown'),
                'coord_system': best_match.get('coord_system', 'GCJ-02'),
                'similarity': best_similarity
            }
        
        self.stats['misses'] += 1
        return None
    
    def set(self, address: str, result: Dict) -> None:
        """添加或更新缓存条目
        
        Args:
            address: 地址字符串
            result: 地理编码结果字典
        """
        if not self.enabled:
            return
        
        # 检查是否需要淘汰
        if len(self.cache_store['entries']) >= self.max_entries:
            self._evict_lru()
        
        addr_hash = self._generate_hash(address)
        
        # 创建缓存条目
        entry = {
            'address': address,
            'latitude': result['latitude'],
            'longitude': result['longitude'],
            'confidence': result.get('confidence', 0.0),
            'formatted_address': result.get('formatted_address', ''),
            'service': result.get('service', 'unknown'),
            'coord_system': result.get('coord_system', 'GCJ-02'),
            'cached_at': datetime.now().isoformat(),
            'hit_count': 0
        }
        
        self.cache_store['entries'][addr_hash] = entry
        self._save_cache()
    
    def _evict_lru(self):
        """使用LRU策略淘汰缓存条目
        
        删除最少使用的10%条目
        """
        if not self.cache_store['entries']:
            return
        
        # 计算要删除的数量（10%）
        num_to_evict = max(1, len(self.cache_store['entries']) // 10)
        
        # 按命中次数和最后命中时间排序
        entries_list = []
        for key, entry in self.cache_store['entries'].items():
            hit_count = entry.get('hit_count', 0)
            last_hit = entry.get('last_hit', entry['cached_at'])
            entries_list.append((key, hit_count, last_hit))
        
        # 排序：先按命中次数，再按最后命中时间
        entries_list.sort(key=lambda x: (x[1], x[2]))
        
        # 删除最少使用的条目
        for i in range(num_to_evict):
            if i < len(entries_list):
                key = entries_list[i][0]
                del self.cache_store['entries'][key]
    
    def get_statistics(self) -> Dict:
        """获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        total_requests = self.stats['total_hits'] + self.stats['misses']
        hit_rate = self.stats['total_hits'] / total_requests if total_requests > 0 else 0.0
        
        # 计算缓存文件大小
        cache_size_mb = 0.0
        if os.path.exists(self.file_path):
            cache_size_mb = os.path.getsize(self.file_path) / (1024 * 1024)
        
        return {
            'enabled': self.enabled,
            'total_entries': len(self.cache_store['entries']),
            'total_requests': total_requests,
            'total_hits': self.stats['total_hits'],
            'exact_hits': self.stats['exact_hits'],
            'similar_hits': self.stats['similar_hits'],
            'misses': self.stats['misses'],
            'hit_rate': hit_rate,
            'cache_size_mb': cache_size_mb,
            'similarity_enabled': self.similarity_enabled,
            'similarity_threshold': self.similarity_threshold
        }
    
    def clear(self) -> None:
        """清空缓存"""
        self.cache_store['entries'] = {}
        self._save_cache()
        
        # 重置统计
        self.stats = {
            'total_hits': 0,
            'exact_hits': 0,
            'similar_hits': 0,
            'misses': 0
        }
    
    def export(self, filepath: str) -> None:
        """导出缓存到文件
        
        Args:
            filepath: 导出文件路径
        """
        try:
            # 确保目录存在
            export_dir = os.path.dirname(filepath)
            if export_dir:
                os.makedirs(export_dir, exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.cache_store, f, ensure_ascii=False, indent=2)
                
        except IOError as e:
            raise IOError(f"无法导出缓存到 {filepath}: {e}")
    
    def import_cache(self, filepath: str) -> None:
        """从文件导入缓存
        
        Args:
            filepath: 导入文件路径
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # 合并导入的条目
                if 'entries' in data:
                    self.cache_store['entries'].update(data['entries'])
                    
                    # 检查是否超过最大条目数
                    while len(self.cache_store['entries']) > self.max_entries:
                        self._evict_lru()
                    
                    self._save_cache()
                    
        except (json.JSONDecodeError, IOError) as e:
            raise IOError(f"无法从 {filepath} 导入缓存: {e}")
