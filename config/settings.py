"""
IoT Simulator Configuration Settings
"""
import os
from typing import Dict, List, Any
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class APIConfig:
    """API endpoint configuration"""
    base_url: str = os.getenv('LARAVEL_API_URL', 'http://localhost:8000/api')
    sensor_data_endpoint: str = '/iot/public/sensor-data'
    batch_sensor_data_endpoint: str = '/iot/public/sensor-data/batch'
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0

@dataclass
class SimulatorConfig:
    """Simulator behavior configuration"""
    # Timing settings
    data_interval_seconds: int = int(os.getenv('DATA_INTERVAL_SECONDS', '60'))  # 1 minute
    batch_size: int = int(os.getenv('BATCH_SIZE', '10'))
    max_concurrent_turbines: int = int(os.getenv('MAX_CONCURRENT_TURBINES', '50'))
    
    # Simulation settings
    enable_failure_scenarios: bool = os.getenv('ENABLE_FAILURE_SCENARIOS', 'true').lower() == 'true'
    failure_probability: float = float(os.getenv('FAILURE_PROBABILITY', '0.02'))  # 2% chance per hour
    weather_variation: bool = os.getenv('WEATHER_VARIATION', 'true').lower() == 'true'
    seasonal_patterns: bool = os.getenv('SEASONAL_PATTERNS', 'true').lower() == 'true'
    
    # Data quality settings
    add_noise: bool = os.getenv('ADD_NOISE', 'true').lower() == 'true'
    noise_level: float = float(os.getenv('NOISE_LEVEL', '0.05'))  # 5% noise
    missing_data_rate: float = float(os.getenv('MISSING_DATA_RATE', '0.001'))  # 0.1% missing
    
    # Logging
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    log_to_file: bool = os.getenv('LOG_TO_FILE', 'true').lower() == 'true'
    
@dataclass
class TurbineOperatingRanges:
    """Normal operating ranges for turbine sensors"""
    temperature: Dict[str, float] = None
    vibration_level: Dict[str, float] = None
    power_output: Dict[str, float] = None
    wind_speed: Dict[str, float] = None
    rotation_speed: Dict[str, float] = None
    pressure: Dict[str, float] = None
    humidity: Dict[str, float] = None
    
    def __post_init__(self):
        if self.temperature is None:
            self.temperature = {'min': 20.0, 'max': 85.0, 'optimal': 45.0, 'critical': 100.0}
        if self.vibration_level is None:
            self.vibration_level = {'min': 0.5, 'max': 6.0, 'optimal': 2.5, 'critical': 10.0}
        if self.power_output is None:
            self.power_output = {'min': 100.0, 'max': 2500.0, 'optimal': 1800.0, 'critical': 50.0}
        if self.wind_speed is None:
            self.wind_speed = {'min': 3.0, 'max': 25.0, 'optimal': 12.0, 'critical': 30.0}
        if self.rotation_speed is None:
            self.rotation_speed = {'min': 8.0, 'max': 35.0, 'optimal': 20.0, 'critical': 40.0}
        if self.pressure is None:
            self.pressure = {'min': 0.8, 'max': 1.2, 'optimal': 1.0, 'critical': 0.5}
        if self.humidity is None:
            self.humidity = {'min': 30.0, 'max': 80.0, 'optimal': 55.0, 'critical': 95.0}

@dataclass
class FailureScenarios:
    """Configuration for different failure scenarios"""
    
    # Bearing failure - gradual increase in vibration and temperature
    bearing_failure: Dict[str, Any] = None
    
    # Gearbox issues - temperature and vibration spikes
    gearbox_failure: Dict[str, Any] = None
    
    # Generator problems - power output irregularities
    generator_failure: Dict[str, Any] = None
    
    # Blade imbalance - vibration patterns
    blade_imbalance: Dict[str, Any] = None
    
    # Environmental stress - extreme weather response
    environmental_stress: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.bearing_failure is None:
            self.bearing_failure = {
                'duration_hours': 48,
                'vibration_multiplier': 2.5,
                'temperature_increase': 25.0,
                'progression_rate': 'exponential'
            }
        
        if self.gearbox_failure is None:
            self.gearbox_failure = {
                'duration_hours': 24,
                'temperature_increase': 35.0,
                'vibration_multiplier': 3.0,
                'power_reduction': 0.3,
                'progression_rate': 'linear'
            }
        
        if self.generator_failure is None:
            self.generator_failure = {
                'duration_hours': 12,
                'power_fluctuation': 0.4,
                'temperature_increase': 20.0,
                'progression_rate': 'sudden'
            }
        
        if self.blade_imbalance is None:
            self.blade_imbalance = {
                'duration_hours': 72,
                'vibration_pattern': 'oscillating',
                'rotation_irregularity': 0.15,
                'progression_rate': 'gradual'
            }
        
        if self.environmental_stress is None:
            self.environmental_stress = {
                'duration_hours': 6,
                'wind_multiplier': 1.8,
                'temperature_variation': 15.0,
                'humidity_increase': 20.0,
                'progression_rate': 'immediate'
            }

# Global configuration instances
api_config = APIConfig()
simulator_config = SimulatorConfig()
operating_ranges = TurbineOperatingRanges()
failure_scenarios = FailureScenarios()

# Turbine locations for realistic weather patterns
TURBINE_LOCATIONS = {
    'coastal': {
        'wind_factor': 1.2,
        'humidity_base': 70.0,
        'temperature_variation': 8.0,
        'weather_patterns': ['windy', 'calm', 'stormy']
    },
    'inland': {
        'wind_factor': 0.9,
        'humidity_base': 45.0,
        'temperature_variation': 15.0,
        'weather_patterns': ['calm', 'moderate', 'gusty']
    },
    'mountain': {
        'wind_factor': 1.4,
        'humidity_base': 35.0,
        'temperature_variation': 20.0,
        'weather_patterns': ['windy', 'extreme', 'calm']
    },
    'desert': {
        'wind_factor': 0.8,
        'humidity_base': 25.0,
        'temperature_variation': 25.0,
        'weather_patterns': ['calm', 'dusty', 'hot']
    }
}

# Time-based patterns (hourly multipliers for different metrics)
DAILY_PATTERNS = {
    'wind_speed': [0.7, 0.6, 0.6, 0.7, 0.8, 0.9, 1.1, 1.3, 1.2, 1.1, 1.0, 1.0,
                   1.0, 1.0, 1.1, 1.2, 1.3, 1.4, 1.3, 1.2, 1.0, 0.9, 0.8, 0.7],
    'temperature': [0.8, 0.7, 0.7, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.3, 1.4,
                    1.4, 1.3, 1.3, 1.2, 1.1, 1.0, 0.9, 0.9, 0.9, 0.8, 0.8, 0.8],
    'power_demand': [0.6, 0.5, 0.5, 0.5, 0.6, 0.8, 1.0, 1.2, 1.1, 1.0, 1.0, 1.0,
                     1.0, 1.0, 1.0, 1.1, 1.3, 1.4, 1.3, 1.2, 1.0, 0.8, 0.7, 0.6]
}

# Seasonal patterns (monthly multipliers)
SEASONAL_PATTERNS = {
    'wind_speed': [1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2],
    'temperature': [0.6, 0.7, 0.8, 1.0, 1.2, 1.4, 1.5, 1.4, 1.2, 1.0, 0.8, 0.6],
    'humidity': [0.9, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.3, 1.2, 1.1, 1.0, 0.9]
}

def get_config_summary() -> Dict[str, Any]:
    """Return a summary of current configuration"""
    return {
        'api': {
            'base_url': api_config.base_url,
            'timeout': api_config.timeout,
            'max_retries': api_config.max_retries
        },
        'simulator': {
            'data_interval': simulator_config.data_interval_seconds,
            'batch_size': simulator_config.batch_size,
            'failure_scenarios': simulator_config.enable_failure_scenarios,
            'weather_variation': simulator_config.weather_variation
        },
        'turbine_count': simulator_config.max_concurrent_turbines,
        'failure_probability': simulator_config.failure_probability
    }
