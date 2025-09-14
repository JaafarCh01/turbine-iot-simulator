# 🌪️ Turbine IoT Data Simulator

A sophisticated IoT simulator that generates realistic turbine sensor data with failure scenarios and sends it to your Laravel API for ML prediction processing.

## ✨ Features

### 🎯 **Realistic Data Generation**
- **Environmental Factors**: Location-based weather patterns (coastal, mountain, desert, inland)
- **Daily Patterns**: Hour-by-hour variations in wind, temperature, and power demand
- **Seasonal Patterns**: Monthly variations throughout the year
- **Individual Turbine Characteristics**: Each turbine has unique baseline parameters

### 🚨 **Failure Scenarios**
- **Bearing Degradation**: Progressive vibration and temperature increase
- **Gearbox Failure**: Temperature spikes with power reduction
- **Generator Faults**: Power fluctuations and thermal issues
- **Blade Imbalance**: Oscillating vibration patterns
- **Environmental Stress**: Weather-related performance impacts

### 📊 **Data Quality Simulation**
- **Realistic Noise**: Gaussian noise on all sensor readings
- **Missing Data**: Configurable missing data rates
- **Sensor Drift**: Age-related parameter changes
- **Maintenance Effects**: Post-maintenance performance improvements

### 🔄 **Integration Features**
- **Real Turbine Data**: Fetches actual turbine UUIDs from Laravel API
- **Batch Processing**: Efficient data transmission
- **Automatic Predictions**: Triggers ML predictions via Laravel backend
- **Live Monitoring**: Rich console interface with real-time statistics

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Edit `.env` file with your settings:
```env
LARAVEL_API_URL=http://localhost:8000/api
DATA_INTERVAL_SECONDS=60
ENABLE_FAILURE_SCENARIOS=true
```

### 3. Start Laravel API
Make sure your Laravel API is running:
```bash
cd ../turbinecare
php artisan serve --port=8000
```

### 4. Run Simulator

**Test Mode** (single batch):
```bash
python main.py --test
```

**Continuous Mode**:
```bash
python main.py
```

**Show Configuration**:
```bash
python main.py --config
```

**List Available Turbines**:
```bash
python main.py --turbines
```

## 📋 Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LARAVEL_API_URL` | `http://localhost:8000/api` | Laravel API base URL |
| `DATA_INTERVAL_SECONDS` | `60` | Seconds between data transmissions |
| `BATCH_SIZE` | `5` | Number of readings per batch |
| `ENABLE_FAILURE_SCENARIOS` | `true` | Enable failure mode simulation |
| `FAILURE_PROBABILITY` | `0.02` | Probability of failure per hour (2%) |
| `ADD_NOISE` | `true` | Add realistic noise to readings |
| `NOISE_LEVEL` | `0.05` | Noise level (5% of reading) |
| `WEATHER_VARIATION` | `true` | Enable weather-based variations |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Sensor Ranges

| Sensor | Min | Max | Optimal | Critical |
|--------|-----|-----|---------|----------|
| Temperature (°C) | 20 | 85 | 45 | 100+ |
| Vibration (mm/s) | 0.5 | 6.0 | 2.5 | 10+ |
| Power (kW) | 100 | 2500 | 1800 | <50 |
| Wind Speed (m/s) | 3 | 25 | 12 | 30+ |
| Rotation (RPM) | 8 | 35 | 20 | 40+ |
| Pressure (bar) | 0.8 | 1.2 | 1.0 | <0.5 |
| Humidity (%) | 30 | 80 | 55 | 95+ |

## 🏗️ Architecture

```
turbine-iot-simulator/
├── main.py                 # Main application entry point
├── config/
│   ├── __init__.py
│   └── settings.py         # Configuration management
├── utils/
│   ├── __init__.py
│   └── turbine_client.py   # Laravel API client
├── simulators/
│   ├── __init__.py
│   └── sensor_generator.py # Sensor data generation logic
├── data/                   # Generated data storage
├── logs/                   # Application logs
├── requirements.txt        # Python dependencies
├── .env                    # Environment configuration
└── README.md              # This file
```

## 🎮 Usage Examples

### Basic Simulation
```bash
# Run continuous simulation
python main.py

# Run with custom interval (30 seconds)
DATA_INTERVAL_SECONDS=30 python main.py
```

### Testing and Debugging
```bash
# Test single batch
python main.py --test

# Show current configuration
python main.py --config

# List all available turbines
python main.py --turbines

# Enable debug logging
LOG_LEVEL=DEBUG python main.py --test
```

### Failure Testing
```bash
# Disable failure scenarios
ENABLE_FAILURE_SCENARIOS=false python main.py --test

# High failure rate for testing
FAILURE_PROBABILITY=0.5 python main.py --test
```

## 📊 Live Interface

The simulator provides a rich console interface showing:

- **Statistics**: Readings sent, success rate, predictions generated
- **Turbine Status**: Current failure modes and progress
- **Real-time Updates**: Live statistics refresh
- **Failure Alerts**: Visual indicators for turbine issues

## 🔧 Customization

### Adding New Failure Modes

1. Edit `simulators/sensor_generator.py`
2. Add new `FailureMode` enum value
3. Implement failure logic in `_apply_failure_effects()`
4. Configure parameters in `config/settings.py`

### Custom Location Types

1. Edit `config/settings.py`
2. Add new location in `TURBINE_LOCATIONS`
3. Define environmental characteristics
4. Update location detection logic

### Advanced Patterns

1. Modify `DAILY_PATTERNS` for custom hourly variations
2. Update `SEASONAL_PATTERNS` for climate simulation
3. Adjust noise models in sensor generation

## 🚨 Troubleshooting

### Connection Issues
- Ensure Laravel API is running on correct port
- Check `LARAVEL_API_URL` in `.env`
- Verify network connectivity

### No Turbines Found
- Check Laravel database has turbine records
- Verify API endpoints are accessible
- Review Laravel logs for errors

### High Failure Rate
- Reduce `FAILURE_PROBABILITY` in `.env`
- Check ML service is handling predictions
- Monitor Laravel logs for issues

### Performance Issues
- Reduce `BATCH_SIZE` for slower networks
- Increase `DATA_INTERVAL_SECONDS`
- Disable failure scenarios temporarily

## 📈 Integration with ML Pipeline

The simulator integrates seamlessly with your ML prediction pipeline:

1. **Data Generation**: Creates realistic sensor patterns
2. **API Transmission**: Sends data to Laravel IoT endpoints
3. **Automatic Predictions**: Laravel triggers ML predictions
4. **Failure Detection**: ML model identifies anomalies
5. **Alert Generation**: High-risk predictions create alerts

## 🎯 Use Cases

- **Development**: Test ML models with realistic data
- **Demonstration**: Show complete IoT → ML → Alert pipeline
- **Training**: Generate historical data for model training
- **Testing**: Validate system performance under load
- **Monitoring**: Verify end-to-end system functionality

## 📝 Logging

Logs are stored in `logs/simulator.log` and include:
- Data transmission results
- Failure scenario triggers
- API communication status
- Error conditions and recovery

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Submit pull request with description

---

**🌪️ Ready to simulate your wind farm!** Start with `python main.py --test` to verify everything works, then run `python main.py` for continuous simulation.
