"""
Realistic sensor data generator with failure scenarios
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import logging
import random
import math
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

class FailureMode(Enum):
    """Types of turbine failures"""
    NONE = "none"
    BEARING_DEGRADATION = "bearing_degradation"
    GEARBOX_FAILURE = "gearbox_failure"
    GENERATOR_FAULT = "generator_fault"
    BLADE_IMBALANCE = "blade_imbalance"
    ENVIRONMENTAL_STRESS = "environmental_stress"

@dataclass
class SensorReading:
    """Single sensor reading"""
    timestamp: datetime
    temperature: float
    vibration_level: float
    power_output: float
    wind_speed: float
    rotation_speed: float
    pressure: float
    humidity: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'recorded_at': self.timestamp.isoformat(),
            'temperature': round(self.temperature, 2),
            'vibration_level': round(self.vibration_level, 2),
            'power_output': round(self.power_output, 2),
            'wind_speed': round(self.wind_speed, 2),
            'rotation_speed': round(self.rotation_speed, 2),
            'pressure': round(self.pressure, 2),
            'humidity': round(self.humidity, 2)
        }

@dataclass
class TurbineState:
    """Current state of a turbine including failure modes"""
    turbine_id: str
    name: str
    location_type: str = 'inland'
    failure_mode: FailureMode = FailureMode.NONE
    failure_start_time: Optional[datetime] = None
    failure_duration_hours: float = 0.0
    failure_progress: float = 0.0  # 0.0 to 1.0
    base_temperature: float = 45.0
    base_vibration: float = 2.5
    base_power: float = 1800.0
    maintenance_factor: float = 1.0
    age_factor: float = 1.0
    last_reading_time: Optional[datetime] = None
    
    # Failure-specific parameters
    failure_params: Dict[str, Any] = field(default_factory=dict)

class SensorDataGenerator:
    """Generates realistic sensor data with failure scenarios"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.operating_ranges = config.get('operating_ranges', {})
        self.failure_scenarios = config.get('failure_scenarios', {})
        self.enable_failures = config.get('enable_failure_scenarios', True)
        self.failure_probability = config.get('failure_probability', 0.02)
        self.add_noise = config.get('add_noise', True)
        self.noise_level = config.get('noise_level', 0.05)
        
        # Weather and environmental factors
        self.weather_variation = config.get('weather_variation', True)
        self.seasonal_patterns = config.get('seasonal_patterns', True)
        
        # Location-specific settings
        self.location_configs = config.get('turbine_locations', {})
        self.daily_patterns = config.get('daily_patterns', {})
        self.seasonal_patterns_data = config.get('seasonal_patterns_data', {})
        
        # Turbine states
        self.turbine_states: Dict[str, TurbineState] = {}
        
        logger.info("SensorDataGenerator initialized")
    
    def register_turbine(self, turbine_id: str, name: str, location: str) -> None:
        """Register a turbine for simulation"""
        location_type = self._determine_location_type(location)
        
        # Create initial state
        state = TurbineState(
            turbine_id=turbine_id,
            name=name,
            location_type=location_type,
            base_temperature=self._get_base_temperature(location_type),
            base_vibration=random.uniform(1.5, 3.5),  # Individual turbine characteristics
            base_power=random.uniform(1500, 2200),
            maintenance_factor=random.uniform(0.95, 1.05),
            age_factor=random.uniform(0.9, 1.1)
        )
        
        self.turbine_states[turbine_id] = state
        logger.info(f"Registered turbine {name} ({turbine_id}) at {location_type} location")
    
    def generate_reading(self, turbine_id: str, timestamp: Optional[datetime] = None) -> SensorReading:
        """Generate a single sensor reading for a turbine"""
        if timestamp is None:
            timestamp = datetime.now()
        
        if turbine_id not in self.turbine_states:
            raise ValueError(f"Turbine {turbine_id} not registered")
        
        state = self.turbine_states[turbine_id]
        state.last_reading_time = timestamp
        
        # Update failure progression
        self._update_failure_state(state, timestamp)
        
        # Generate base environmental conditions
        wind_speed = self._generate_wind_speed(state, timestamp)
        temperature = self._generate_temperature(state, timestamp, wind_speed)
        humidity = self._generate_humidity(state, timestamp)
        pressure = self._generate_pressure(state, timestamp)
        
        # Generate turbine-specific readings
        power_output = self._generate_power_output(state, wind_speed, timestamp)
        rotation_speed = self._generate_rotation_speed(state, wind_speed, power_output)
        vibration_level = self._generate_vibration_level(state, rotation_speed, timestamp)
        
        # Apply failure modes
        if state.failure_mode != FailureMode.NONE:
            temperature, vibration_level, power_output, rotation_speed = self._apply_failure_effects(
                state, temperature, vibration_level, power_output, rotation_speed
            )
        
        # Add realistic noise
        if self.add_noise:
            temperature = self._add_noise(temperature, self.noise_level)
            vibration_level = self._add_noise(vibration_level, self.noise_level)
            power_output = self._add_noise(power_output, self.noise_level * 0.5)  # Less noise on power
            wind_speed = self._add_noise(wind_speed, self.noise_level * 0.3)
            rotation_speed = self._add_noise(rotation_speed, self.noise_level * 0.4)
            pressure = self._add_noise(pressure, self.noise_level * 0.2)
            humidity = self._add_noise(humidity, self.noise_level * 0.3)
        
        # Ensure values are within valid ranges
        reading = SensorReading(
            timestamp=timestamp,
            temperature=max(0, min(200, temperature)),
            vibration_level=max(0, min(50, vibration_level)),
            power_output=max(0, min(3000, power_output)),
            wind_speed=max(0, min(100, wind_speed)),
            rotation_speed=max(0, min(100, rotation_speed)),
            pressure=max(0, min(5, pressure)),
            humidity=max(0, min(100, humidity))
        )
        
        # Randomly trigger new failures
        if self.enable_failures and state.failure_mode == FailureMode.NONE:
            if random.random() < (self.failure_probability / 60):  # Per-minute probability
                self._trigger_random_failure(state, timestamp)
        
        return reading
    
    def generate_batch_readings(self, turbine_ids: List[str], 
                              timestamp: Optional[datetime] = None,
                              count: int = 1) -> List[Dict[str, Any]]:
        """Generate batch readings for multiple turbines"""
        if timestamp is None:
            timestamp = datetime.now()
        
        readings = []
        for i in range(count):
            reading_time = timestamp + timedelta(minutes=i)
            for turbine_id in turbine_ids:
                try:
                    reading = self.generate_reading(turbine_id, reading_time)
                    reading_dict = reading.to_dict()
                    reading_dict['turbine_id'] = turbine_id
                    readings.append(reading_dict)
                except Exception as e:
                    logger.error(f"Failed to generate reading for {turbine_id}: {e}")
        
        return readings
    
    def _determine_location_type(self, location: str) -> str:
        """Determine location type from location string"""
        location_lower = location.lower()
        if any(keyword in location_lower for keyword in ['coast', 'beach', 'ocean', 'sea']):
            return 'coastal'
        elif any(keyword in location_lower for keyword in ['mountain', 'hill', 'peak', 'ridge']):
            return 'mountain'
        elif any(keyword in location_lower for keyword in ['desert', 'arid', 'dry']):
            return 'desert'
        else:
            return 'inland'
    
    def _get_base_temperature(self, location_type: str) -> float:
        """Get base temperature for location type"""
        base_temps = {
            'coastal': 35.0,
            'mountain': 25.0,
            'desert': 55.0,
            'inland': 45.0
        }
        return base_temps.get(location_type, 45.0)
    
    def _update_failure_state(self, state: TurbineState, timestamp: datetime) -> None:
        """Update failure progression"""
        if state.failure_mode == FailureMode.NONE:
            return
        
        if state.failure_start_time is None:
            state.failure_start_time = timestamp
        
        elapsed_hours = (timestamp - state.failure_start_time).total_seconds() / 3600
        state.failure_progress = min(1.0, elapsed_hours / state.failure_duration_hours)
        
        # Check if failure should end (for some failure types)
        if state.failure_progress >= 1.0 and state.failure_mode in [FailureMode.ENVIRONMENTAL_STRESS]:
            logger.info(f"Failure {state.failure_mode.value} ended for turbine {state.name}")
            state.failure_mode = FailureMode.NONE
            state.failure_start_time = None
            state.failure_progress = 0.0
    
    def _generate_wind_speed(self, state: TurbineState, timestamp: datetime) -> float:
        """Generate realistic wind speed"""
        location_config = self.location_configs.get(state.location_type, {})
        base_wind = 12.0  # Base wind speed
        
        # Apply location factor
        wind_factor = location_config.get('wind_factor', 1.0)
        wind_speed = base_wind * wind_factor
        
        # Apply daily pattern
        if self.daily_patterns and 'wind_speed' in self.daily_patterns:
            hour_factor = self.daily_patterns['wind_speed'][timestamp.hour]
            wind_speed *= hour_factor
        
        # Apply seasonal pattern
        if self.seasonal_patterns and self.seasonal_patterns_data:
            seasonal_data = self.seasonal_patterns_data.get('wind_speed', [1.0] * 12)
            month_factor = seasonal_data[timestamp.month - 1]
            wind_speed *= month_factor
        
        # Add random variation
        wind_speed *= random.uniform(0.7, 1.3)
        
        return max(2.0, min(30.0, wind_speed))
    
    def _generate_temperature(self, state: TurbineState, timestamp: datetime, wind_speed: float) -> float:
        """Generate realistic temperature"""
        base_temp = state.base_temperature
        
        # Apply daily pattern
        if self.daily_patterns and 'temperature' in self.daily_patterns:
            hour_factor = self.daily_patterns['temperature'][timestamp.hour]
            base_temp *= hour_factor
        
        # Wind cooling effect
        wind_cooling = max(0, (wind_speed - 5) * 0.5)
        temperature = base_temp - wind_cooling
        
        # Add random variation
        temperature += random.uniform(-5, 5)
        
        return max(15, min(120, temperature))
    
    def _generate_humidity(self, state: TurbineState, timestamp: datetime) -> float:
        """Generate realistic humidity"""
        location_config = self.location_configs.get(state.location_type, {})
        base_humidity = location_config.get('humidity_base', 55.0)
        
        # Apply daily pattern (inverse of temperature)
        if self.daily_patterns and 'temperature' in self.daily_patterns:
            hour_factor = 2.0 - self.daily_patterns['temperature'][timestamp.hour]  # Inverse
            base_humidity *= (hour_factor * 0.3 + 0.7)  # Moderate the effect
        
        # Add variation
        humidity = base_humidity + random.uniform(-15, 15)
        
        return max(20, min(95, humidity))
    
    def _generate_pressure(self, state: TurbineState, timestamp: datetime) -> float:
        """Generate system pressure"""
        base_pressure = 1.0
        
        # Small random variations
        pressure = base_pressure + random.uniform(-0.1, 0.1)
        
        return max(0.5, min(1.5, pressure))
    
    def _generate_power_output(self, state: TurbineState, wind_speed: float, timestamp: datetime) -> float:
        """Generate power output based on wind speed and turbine characteristics"""
        # Power curve: cubic relationship with wind speed (simplified)
        if wind_speed < 3:  # Cut-in speed
            power = 0
        elif wind_speed > 25:  # Cut-out speed
            power = 0
        else:
            # Simplified power curve
            normalized_wind = (wind_speed - 3) / (25 - 3)
            power = state.base_power * (normalized_wind ** 1.5) * state.maintenance_factor * state.age_factor
        
        # Apply demand patterns
        if self.daily_patterns and 'power_demand' in self.daily_patterns:
            demand_factor = self.daily_patterns['power_demand'][timestamp.hour]
            power *= demand_factor
        
        return max(0, power)
    
    def _generate_rotation_speed(self, state: TurbineState, wind_speed: float, power_output: float) -> float:
        """Generate rotation speed based on wind speed and power"""
        if wind_speed < 3:
            return 0
        
        # Base rotation speed proportional to wind speed
        base_rotation = 8 + (wind_speed - 3) * 1.2
        
        # Adjust for power output (higher power = slightly higher rotation)
        if power_output > 0:
            power_factor = 1 + (power_output / state.base_power) * 0.2
            base_rotation *= power_factor
        
        return max(0, min(40, base_rotation))
    
    def _generate_vibration_level(self, state: TurbineState, rotation_speed: float, timestamp: datetime) -> float:
        """Generate vibration level"""
        base_vibration = state.base_vibration
        
        # Vibration increases with rotation speed
        if rotation_speed > 0:
            speed_factor = 1 + (rotation_speed / 30) * 0.3
            base_vibration *= speed_factor
        
        # Age factor increases vibration
        base_vibration *= state.age_factor
        
        return max(0.1, base_vibration)
    
    def _trigger_random_failure(self, state: TurbineState, timestamp: datetime) -> None:
        """Trigger a random failure mode"""
        failure_modes = [
            FailureMode.BEARING_DEGRADATION,
            FailureMode.GEARBOX_FAILURE,
            FailureMode.GENERATOR_FAULT,
            FailureMode.BLADE_IMBALANCE,
            FailureMode.ENVIRONMENTAL_STRESS
        ]
        
        failure_mode = random.choice(failure_modes)
        
        # Set failure parameters based on type
        if failure_mode == FailureMode.BEARING_DEGRADATION:
            state.failure_duration_hours = random.uniform(24, 72)
            state.failure_params = {
                'vibration_multiplier': random.uniform(2.0, 4.0),
                'temperature_increase': random.uniform(15, 30)
            }
        elif failure_mode == FailureMode.GEARBOX_FAILURE:
            state.failure_duration_hours = random.uniform(12, 48)
            state.failure_params = {
                'temperature_increase': random.uniform(20, 40),
                'vibration_multiplier': random.uniform(2.5, 5.0),
                'power_reduction': random.uniform(0.2, 0.5)
            }
        elif failure_mode == FailureMode.GENERATOR_FAULT:
            state.failure_duration_hours = random.uniform(6, 24)
            state.failure_params = {
                'power_fluctuation': random.uniform(0.3, 0.7),
                'temperature_increase': random.uniform(10, 25)
            }
        elif failure_mode == FailureMode.BLADE_IMBALANCE:
            state.failure_duration_hours = random.uniform(48, 120)
            state.failure_params = {
                'vibration_pattern': 'oscillating',
                'rotation_irregularity': random.uniform(0.1, 0.3)
            }
        elif failure_mode == FailureMode.ENVIRONMENTAL_STRESS:
            state.failure_duration_hours = random.uniform(2, 12)
            state.failure_params = {
                'wind_multiplier': random.uniform(1.5, 2.5),
                'temperature_variation': random.uniform(10, 20)
            }
        
        state.failure_mode = failure_mode
        state.failure_start_time = timestamp
        state.failure_progress = 0.0
        
        logger.warning(f"🚨 Triggered {failure_mode.value} for turbine {state.name} (duration: {state.failure_duration_hours:.1f}h)")
    
    def _apply_failure_effects(self, state: TurbineState, temperature: float, 
                             vibration_level: float, power_output: float, 
                             rotation_speed: float) -> Tuple[float, float, float, float]:
        """Apply failure mode effects to sensor readings"""
        progress = state.failure_progress
        params = state.failure_params
        
        if state.failure_mode == FailureMode.BEARING_DEGRADATION:
            # Progressive increase in vibration and temperature
            vibration_multiplier = params.get('vibration_multiplier', 2.0)
            temp_increase = params.get('temperature_increase', 20)
            
            # Exponential progression
            factor = progress ** 2
            vibration_level *= (1 + (vibration_multiplier - 1) * factor)
            temperature += temp_increase * factor
            
        elif state.failure_mode == FailureMode.GEARBOX_FAILURE:
            # Temperature spike, vibration increase, power reduction
            temp_increase = params.get('temperature_increase', 30)
            vibration_multiplier = params.get('vibration_multiplier', 3.0)
            power_reduction = params.get('power_reduction', 0.3)
            
            temperature += temp_increase * progress
            vibration_level *= (1 + (vibration_multiplier - 1) * progress)
            power_output *= (1 - power_reduction * progress)
            
        elif state.failure_mode == FailureMode.GENERATOR_FAULT:
            # Power fluctuations and temperature increase
            power_fluctuation = params.get('power_fluctuation', 0.5)
            temp_increase = params.get('temperature_increase', 15)
            
            # Random power fluctuations
            fluctuation = math.sin(datetime.now().timestamp() / 10) * power_fluctuation * progress
            power_output *= (1 + fluctuation)
            temperature += temp_increase * progress
            
        elif state.failure_mode == FailureMode.BLADE_IMBALANCE:
            # Oscillating vibration pattern
            rotation_irregularity = params.get('rotation_irregularity', 0.2)
            
            # Oscillating effects
            oscillation = math.sin(datetime.now().timestamp() / 30) * progress
            vibration_level *= (1 + abs(oscillation) * 2)
            rotation_speed *= (1 + oscillation * rotation_irregularity)
            
        elif state.failure_mode == FailureMode.ENVIRONMENTAL_STRESS:
            # Immediate effects from environmental conditions
            temp_variation = params.get('temperature_variation', 15)
            
            # Stress effects
            temperature += random.uniform(-temp_variation, temp_variation) * progress
            vibration_level *= (1 + 0.5 * progress)
        
        return temperature, vibration_level, power_output, rotation_speed
    
    def _add_noise(self, value: float, noise_level: float) -> float:
        """Add realistic noise to sensor readings"""
        noise = random.gauss(0, noise_level * value)
        return value + noise
    
    def get_turbine_status(self, turbine_id: str) -> Dict[str, Any]:
        """Get current status of a turbine"""
        if turbine_id not in self.turbine_states:
            return {}
        
        state = self.turbine_states[turbine_id]
        return {
            'turbine_id': turbine_id,
            'name': state.name,
            'location_type': state.location_type,
            'failure_mode': state.failure_mode.value,
            'failure_progress': state.failure_progress,
            'failure_duration_hours': state.failure_duration_hours,
            'last_reading': state.last_reading_time.isoformat() if state.last_reading_time else None
        }
    
    def get_all_turbine_statuses(self) -> List[Dict[str, Any]]:
        """Get status of all registered turbines"""
        return [self.get_turbine_status(tid) for tid in self.turbine_states.keys()]
