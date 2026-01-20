# Smart Address Geocoding Tool

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[中文版](README.md) | **English**

An efficient batch address geocoding tool that supports address cleaning, standardization, geocoding, and visualization. Features 78%+ high success rate and intelligent rate limiting.

## ✨ Core Features

### 🧹 Smart Address Cleaning
- **Phone Number Removal** - Automatically removes mobile numbers, landlines, and area codes
- **Recipient Info Cleaning** - Removes names and titles (Mr., Ms., etc.)
- **Shop Info Cleaning** - Removes convenience store, supermarket, restaurant keywords
- **Delivery Info Cleaning** - Removes courier-related info (SF Express, Cainiao, pickup points)
- **Special Symbol Cleaning** - Removes @, #, *, emoji and other special characters
- **Delivery Instruction Cleaning** - Removes delivery instructions like "leave at door", "contact"

### 🎯 Multi-level Address Simplification
- **Conservative** - Retain to community/building level
- **Moderate** - Retain to street/road level (default)
- **Aggressive** - Retain only to district/county level

### 🌍 Multi-service Geocoding
- **Amap API** - Primary geocoding service (GCJ-02 coordinate system)
- **Baidu Maps API** - Backup service with SN signature verification (BD-09 coordinate system)
- **Smart Rate Limiting** - Configurable request rate to avoid API throttling
- **Auto Retry** - Automatic retry on failures to improve success rate

### 📊 Data Processing & Visualization
- **Excel Import/Export** - Support for .xlsx/.xls formats
- **Heatmap Generation** - Interactive HTML map visualization
- **Caching Mechanism** - Exact + similarity matching to reduce API calls
- **Detailed Statistics** - Success rate, cache hit rate and other metrics

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/address-geocoding-tool.git
cd address-geocoding-tool

# Install dependencies
pip install -r requirements.txt
```

### Configure API Keys

Edit `config.json` and fill in your API keys:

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

### Basic Usage

```python
from src.address_processor import AddressProcessor

# Initialize processor
processor = AddressProcessor('config.json')

# Process addresses
result = processor.process(
    input_file='your_addresses.xlsx',
    output_excel='output/result.xlsx',
    output_map='output/map.html'
)

# View results
print(f"Success rate: {result.success_rate * 100:.2f}%")
print(f"Total processed: {result.total_count}")
```

### Command Line Usage

```bash
python main.py input.xlsx --output ./output
```

## 📋 Configuration

### Geocoding Configuration

```json
{
  "geocoding": {
    "rate_limit_per_second": 3,    // Max requests per second
    "batch_size": 100,             // Batch processing size
    "output_coord_system": "GCJ-02" // Output coordinate system
  }
}
```

### Address Standardization Configuration

```json
{
  "address_standardization": {
    "simplification_level": "moderate",  // Simplification level
    "max_address_length": 50,           // Max address length
    "cleaning": {
      "remove_phone_numbers": true,     // Remove phone numbers
      "remove_recipient_info": true,    // Remove recipient info
      "remove_shop_names": true,        // Remove shop names
      "remove_delivery_info": true,     // Remove delivery info
      "remove_special_symbols": true,   // Remove special symbols
      "remove_delivery_instructions": true // Remove delivery instructions
    }
  }
}
```

### Cache Configuration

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

## 📊 Performance Metrics

### Test Results

- **Test Data**: 1,168 real addresses
- **Success Rate**: 78.25%
- **Cache Hit Rate**: 25%+
- **Processing Speed**: 180 addresses/minute (3 requests/second limit)

### Performance Optimization

| Configuration | Success Rate | Speed | Description |
|---------------|--------------|-------|-------------|
| Conservative simplification | ~75% | Slow | Retains more info, higher precision |
| Moderate simplification | ~78% | Medium | Balanced precision and success rate |
| Aggressive simplification | ~80% | Fast | High simplification, broader coverage |

## 🛠️ Advanced Features

### Failed Address Analysis

```python
# Analyze failure reasons
python analyze_failures.py output/result.xlsx
```

### Cache Repair

```python
# Repair corrupted cache files
python fix_cache.py
```

### Custom Simplification Level

```python
from src.address_standardizer_enhanced import AddressStandardizerEnhanced

# Use conservative level
standardizer = AddressStandardizerEnhanced(
    simplification_level='conservative'
)
```

## 📁 Project Structure

```
├── src/                          # Source code
│   ├── address_processor.py      # Main processing pipeline
│   ├── address_standardizer_enhanced.py  # Enhanced address standardization
│   ├── geocoder.py              # Amap geocoding
│   ├── baidu_geocoder.py        # Baidu Maps geocoding
│   ├── geocoder_manager.py      # Geocoding manager
│   ├── geocode_cache.py         # Cache management
│   └── ...
├── tests/                       # Test files
├── docs/                        # Documentation
├── config.json                  # Configuration file
├── main.py                      # Command line entry
├── analyze_failures.py         # Failure analysis tool
├── fix_cache.py                # Cache repair tool
└── requirements.txt            # Dependencies
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run unit tests
pytest tests/unit/

# View test coverage
pytest --cov=src --cov-report=html
```

## 📖 API Documentation

### AddressProcessor

Main address processing class:

```python
class AddressProcessor:
    def __init__(self, config_path: str)
    def process(self, input_file: str, output_excel: str, output_map: str) -> ProcessingResult
```

### AddressStandardizerEnhanced

Enhanced address standardizer:

```python
class AddressStandardizerEnhanced:
    def __init__(self, simplification_level: str = 'moderate', config: dict = None)
    def standardize(self, address: str) -> str
    def standardize_batch(self, addresses: pd.Series) -> pd.Series
```

## 🤝 Contributing

1. Fork the project
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Amap Open Platform](https://lbs.amap.com/) - Geocoding API service
- [Baidu Maps Open Platform](https://lbsyun.baidu.com/) - Alternative geocoding service
- [cpca](https://github.com/DQinYuan/chinese_province_city_area_mapper) - Chinese address parsing library

## 📞 Support

For questions or suggestions, please:

1. Check [Issues](https://github.com/yourusername/address-geocoding-tool/issues)
2. Create a new Issue
3. Check documentation in the `docs/` directory

---

**⭐ If this project helps you, please give it a Star!**