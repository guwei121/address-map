"""
地理编码器单元测试

测试Geocoder类的基本功能。
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
import requests

from src.geocoder import Geocoder, GeocoderTimedOut, GeocoderServiceError, GeocoderAuthenticationFailure
from src.models import Address


@pytest.fixture
def valid_config():
    """有效的配置"""
    return {
        'geocoding': {
            'api_key': 'test_api_key_12345',
            'batch_size': 50,
            'retry_attempts': 3,
            'timeout': 10
        }
    }


@pytest.fixture
def invalid_config():
    """无效的配置（缺少API密钥）"""
    return {
        'geocoding': {
            'api_key': 'your_api_key_here',
            'batch_size': 50,
            'retry_attempts': 3,
            'timeout': 10
        }
    }


class TestGeocoderInitialization:
    """测试Geocoder初始化"""
    
    def test_init_with_valid_config(self, valid_config):
        """测试使用有效配置初始化"""
        geocoder = Geocoder(valid_config)
        
        assert geocoder.api_key == 'test_api_key_12345'
        assert geocoder.batch_size == 50
        assert geocoder.retry_attempts == 3
        assert geocoder.timeout == 10
    
    def test_init_with_invalid_api_key(self, invalid_config):
        """测试使用无效API密钥初始化应该抛出错误"""
        with pytest.raises(ValueError, match="API密钥未配置"):
            Geocoder(invalid_config)
    
    def test_init_with_missing_api_key(self):
        """测试缺少API密钥时抛出错误"""
        config = {'geocoding': {}}
        with pytest.raises(ValueError, match="API密钥未配置"):
            Geocoder(config)


class TestGeocodeMethod:
    """测试geocode方法"""
    
    @patch('src.geocoder.requests.get')
    def test_geocode_success(self, mock_get, valid_config):
        """测试成功的地理编码"""
        # 模拟高德地图API响应
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '北京市朝阳区',
                'level': '区县'
            }]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        geocoder = Geocoder(valid_config)
        lat, lon, confidence = geocoder.geocode("北京市朝阳区")
        
        assert lat == 39.9042
        assert lon == 116.4074
        assert confidence == 0.9
    
    def test_geocode_empty_address(self, valid_config):
        """测试空地址返回None"""
        geocoder = Geocoder(valid_config)
        
        lat, lon, confidence = geocoder.geocode("")
        assert lat is None
        assert lon is None
        assert confidence == 0.0
    
    @patch('src.geocoder.requests.get')
    def test_geocode_not_found(self, mock_get, valid_config):
        """测试地址未找到"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '1',
            'count': '0',
            'geocodes': []
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        geocoder = Geocoder(valid_config)
        lat, lon, confidence = geocoder.geocode("不存在的地址xyz123")
        
        assert lat is None
        assert lon is None
        assert confidence == 0.0


class TestRetryMechanism:
    """测试重试机制"""
    
    @patch('src.geocoder.requests.get')
    @patch('time.sleep')  # Mock sleep to speed up tests
    def test_retry_on_timeout(self, mock_sleep, mock_get, valid_config):
        """测试超时时重试"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '北京市朝阳区',
                'level': '区县'
            }]
        }
        mock_response.raise_for_status = Mock()
        
        # 第一次超时，第二次成功
        mock_get.side_effect = [
            requests.exceptions.Timeout("Timeout"),
            mock_response
        ]
        
        geocoder = Geocoder(valid_config)
        lat, lon, confidence = geocoder.geocode("北京市朝阳区")
        
        assert lat == 39.9042
        assert lon == 116.4074
        assert mock_get.call_count == 2
        mock_sleep.assert_called_once_with(1)  # 第一次重试等待1秒
    
    @patch('src.geocoder.requests.get')
    @patch('time.sleep')
    def test_retry_exhausted(self, mock_sleep, mock_get, valid_config):
        """测试重试次数用尽"""
        # 所有尝试都超时
        mock_get.side_effect = requests.exceptions.Timeout("Timeout")
        
        geocoder = Geocoder(valid_config)
        lat, lon, confidence = geocoder.geocode("北京市朝阳区")
        
        assert lat is None
        assert lon is None
        assert confidence == 0.0
        # 由于添加了地址简化重试逻辑，会有更多次尝试
        # 初始尝试（4次：1次原始+3次重试）+ 简化地址尝试（最多3次，每次2次：1次原始+1次重试）
        assert mock_get.call_count >= 4  # 至少尝试4次
    
    @patch('src.geocoder.requests.get')
    def test_authentication_failure_no_retry(self, mock_get, valid_config):
        """测试API密钥错误时不重试"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '0',
            'info': 'INVALID_USER_KEY'
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        geocoder = Geocoder(valid_config)
        
        with pytest.raises(GeocoderAuthenticationFailure, match="API密钥验证失败"):
            geocoder.geocode("北京市朝阳区")
        
        # 不应该重试
        assert mock_get.call_count == 1


class TestBatchGeocoding:
    """测试批量地理编码"""
    
    @patch('src.geocoder.requests.get')
    @patch('time.sleep')  # Mock sleep to speed up tests
    def test_geocode_batch_success(self, mock_sleep, mock_get, valid_config):
        """测试批量地理编码成功"""
        mock_response1 = Mock()
        mock_response1.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '北京市朝阳区',
                'level': '区县'
            }]
        }
        mock_response1.raise_for_status = Mock()
        
        mock_response2 = Mock()
        mock_response2.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '121.4737,31.2304',
                'formatted_address': '上海市黄浦区',
                'level': '区县'
            }]
        }
        mock_response2.raise_for_status = Mock()
        
        mock_get.side_effect = [mock_response1, mock_response2]
        
        geocoder = Geocoder(valid_config)
        addresses = pd.Series(["北京市朝阳区", "上海市黄浦区"])
        
        results = geocoder.geocode_batch(addresses)
        
        assert len(results) == 2
        assert results.iloc[0]['latitude'] == 39.9042
        assert results.iloc[0]['longitude'] == 116.4074
        assert results.iloc[0]['status'] == 'success'
        
        assert results.iloc[1]['latitude'] == 31.2304
        assert results.iloc[1]['longitude'] == 121.4737
        assert results.iloc[1]['status'] == 'success'
    
    @patch('src.geocoder.requests.get')
    @patch('time.sleep')
    def test_geocode_batch_partial_failure(self, mock_sleep, mock_get, valid_config):
        """测试批量地理编码部分失败"""
        mock_response1 = Mock()
        mock_response1.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '北京市朝阳区',
                'level': '区县'
            }]
        }
        mock_response1.raise_for_status = Mock()
        
        mock_response2 = Mock()
        mock_response2.json.return_value = {
            'status': '1',
            'count': '0',
            'geocodes': []
        }
        mock_response2.raise_for_status = Mock()
        
        # 第一个成功，第二个失败
        mock_get.side_effect = [mock_response1, mock_response2]
        
        geocoder = Geocoder(valid_config)
        addresses = pd.Series(["北京市朝阳区", "无效地址"])
        
        results = geocoder.geocode_batch(addresses)
        
        assert len(results) == 2
        assert results.iloc[0]['status'] == 'success'
        assert results.iloc[1]['status'] == 'failed'
        assert pd.isna(results.iloc[1]['latitude'])  # pandas uses NaN for None
    
    @patch('src.geocoder.requests.get')
    @patch('time.sleep')
    def test_geocode_batch_with_delay(self, mock_sleep, mock_get, valid_config):
        """测试批量处理时添加延迟"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '测试地址',
                'level': '区县'
            }]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        geocoder = Geocoder(valid_config)
        # 创建11个地址以触发延迟
        addresses = pd.Series([f"地址{i}" for i in range(11)])
        
        results = geocoder.geocode_batch(addresses)
        
        assert len(results) == 11
        # 应该在第10个地址后调用sleep
        assert mock_sleep.call_count >= 1


class TestCoordinateValidation:
    """测试坐标有效性"""
    
    @patch('src.geocoder.requests.get')
    def test_valid_coordinates_range(self, mock_get, valid_config):
        """测试返回的坐标在有效范围内"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'status': '1',
            'count': '1',
            'geocodes': [{
                'location': '116.4074,39.9042',
                'formatted_address': '北京市朝阳区',
                'level': '区县'
            }]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        geocoder = Geocoder(valid_config)
        lat, lon, confidence = geocoder.geocode("北京市朝阳区")
        
        # 验证坐标范围
        assert -90 <= lat <= 90
        assert -180 <= lon <= 180
        assert 0 <= confidence <= 1
