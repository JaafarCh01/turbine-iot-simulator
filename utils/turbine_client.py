"""
Client for fetching real turbine data from Laravel API
"""
import requests
import json
import logging
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import time

logger = logging.getLogger(__name__)

@dataclass
class TurbineInfo:
    """Turbine information from Laravel API"""
    id: str
    name: str
    location: str
    status: str
    created_at: str
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TurbineInfo':
        return cls(
            id=data['id'],
            name=data['name'],
            location=data['location'],
            status=data['status'],
            created_at=data.get('created_at', '')
        )
    
    def get_location_type(self) -> str:
        """Determine location type based on location string"""
        location_lower = self.location.lower()
        
        if any(keyword in location_lower for keyword in ['coast', 'beach', 'ocean', 'sea']):
            return 'coastal'
        elif any(keyword in location_lower for keyword in ['mountain', 'hill', 'peak', 'ridge']):
            return 'mountain'
        elif any(keyword in location_lower for keyword in ['desert', 'arid', 'dry']):
            return 'desert'
        else:
            return 'inland'

class TurbineClient:
    """Client for interacting with Laravel turbine API"""
    
    def __init__(self, base_url: str = 'http://localhost:8000/api', timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'TurbineIoTSimulator/1.0'
        })
        
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Make HTTP request with error handling and retries"""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(3):  # 3 attempts
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=self.timeout,
                    **kwargs
                )
                
                if response.status_code in [200, 201]:
                    return response.json()
                elif response.status_code == 422:
                    # Validation error - API is working
                    return {'validation_error': True, 'response': response.json()}
                elif response.status_code == 401:
                    logger.warning(f"Authentication required for {endpoint}")
                    return None
                elif response.status_code == 405:
                    logger.debug(f"Method {method} not allowed for {endpoint}")
                    return None
                else:
                    logger.warning(f"HTTP {response.status_code} for {endpoint}: {response.text[:200]}")
                    
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"Connection error (attempt {attempt + 1}/3): {e}")
                if attempt < 2:  # Don't sleep on last attempt
                    time.sleep(1 * (attempt + 1))  # Exponential backoff
            except requests.exceptions.Timeout as e:
                logger.warning(f"Timeout error (attempt {attempt + 1}/3): {e}")
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                break
                
        return None
    
    def get_all_turbines(self) -> List[TurbineInfo]:
        """Fetch all turbines from the API"""
        logger.info("Fetching turbines from Laravel API...")
        
        # Try the public endpoint first (if it exists)
        endpoints_to_try = [
            '/turbines',  # Public endpoint (might not exist)
            '/v1/turbines',  # Protected endpoint (will need auth)
        ]
        
        for endpoint in endpoints_to_try:
            response_data = self._make_request('GET', endpoint)
            if response_data and 'data' in response_data:
                turbines = []
                turbine_list = response_data['data']
                
                # Handle both direct list and paginated response
                if isinstance(turbine_list, dict) and 'data' in turbine_list:
                    turbine_list = turbine_list['data']
                
                for turbine_data in turbine_list:
                    try:
                        turbine = TurbineInfo.from_dict(turbine_data)
                        turbines.append(turbine)
                    except KeyError as e:
                        logger.warning(f"Skipping turbine with missing field: {e}")
                        continue
                
                logger.info(f"Successfully fetched {len(turbines)} turbines")
                return turbines
        
        # If API is not available, return mock turbines based on common patterns
        logger.warning("Could not fetch turbines from API, generating mock turbines...")
        return self._generate_mock_turbines()
    
    def _generate_mock_turbines(self) -> List[TurbineInfo]:
        """Generate mock turbines when API is not available"""
        from faker import Faker
        fake = Faker()
        
        mock_turbines = []
        locations = [
            "Wind Farm Alpha - Coastal California",
            "Mountain Ridge Wind Park - Colorado",
            "Prairie Winds - Kansas Plains", 
            "Desert Breeze - Nevada",
            "Coastal Winds - Oregon Coast",
            "Highland Turbines - Montana",
            "Valley Wind - Texas",
            "Ocean View Wind Farm - Maine"
        ]
        
        for i in range(min(len(locations), 8)):  # Limit to 8 mock turbines
            turbine_id = fake.uuid4()
            mock_turbines.append(TurbineInfo(
                id=turbine_id,
                name=f"Turbine {fake.company()} {fake.random_int(100, 999)}",
                location=locations[i],
                status='ACTIVE',
                created_at=fake.date_time_between(start_date='-2y', end_date='now').isoformat()
            ))
        
        logger.info(f"Generated {len(mock_turbines)} mock turbines")
        return mock_turbines
    
    def send_sensor_data(self, turbine_id: str, sensor_data: Dict[str, Any]) -> bool:
        """Send sensor data for a single turbine"""
        payload = {
            'turbine_id': turbine_id,
            **sensor_data
        }
        
        response_data = self._make_request('POST', '/iot/public/sensor-data', json=payload)
        
        if response_data and response_data.get('status') == 'success':
            # Log if prediction was generated
            prediction = response_data.get('data', {}).get('prediction')
            if prediction:
                logger.info(f"Prediction generated for {turbine_id}: {prediction['risk_level']} risk")
            return True
        
        return False
    
    def send_batch_sensor_data(self, readings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send multiple sensor readings in batch"""
        payload = {'readings': readings}
        
        response_data = self._make_request('POST', '/iot/public/sensor-data/batch', json=payload)
        
        if response_data and response_data.get('status') == 'success':
            return response_data.get('data', {})
        
        return {'successful': 0, 'errors': len(readings)}
    
    def get_system_status(self) -> Optional[Dict[str, Any]]:
        """Get system status from the API"""
        return self._make_request('GET', '/iot/public/status')
    
    def test_connection(self) -> bool:
        """Test if the Laravel API is accessible"""
        logger.info("Testing connection to Laravel API...")
        
        # Try a simple POST to the sensor data endpoint with minimal data
        test_payload = {
            'turbine_id': 'test-connection-id',
            'temperature': 25.0,
            'vibration_level': 1.0,
            'power_output': 1000.0,
            'wind_speed': 10.0,
            'rotation_speed': 15.0,
            'pressure': 1.0,
            'humidity': 50.0
        }
        
        response_data = self._make_request('POST', '/iot/public/sensor-data', json=test_payload)
        
        # A validation error (422) means the API is working correctly
        if response_data is not None:
            if response_data.get('validation_error'):
                logger.info("✅ Laravel API is accessible (validation working)")
                return True
            elif response_data.get('status') == 'success':
                logger.info("✅ Laravel API is accessible (test successful)")
                return True
        
        logger.warning("❌ Laravel API is not accessible")
        return False

# Utility functions
def get_turbines_by_status(turbines: List[TurbineInfo], status: str = 'ACTIVE') -> List[TurbineInfo]:
    """Filter turbines by status"""
    return [t for t in turbines if t.status == status]

def get_turbines_by_location_type(turbines: List[TurbineInfo], location_type: str) -> List[TurbineInfo]:
    """Filter turbines by location type"""
    return [t for t in turbines if t.get_location_type() == location_type]

def print_turbine_summary(turbines: List[TurbineInfo]) -> None:
    """Print a summary of turbines"""
    if not turbines:
        print("No turbines found")
        return
    
    print(f"\n📊 Turbine Summary ({len(turbines)} total):")
    print("-" * 60)
    
    # Group by status
    status_counts = {}
    location_counts = {}
    
    for turbine in turbines:
        status_counts[turbine.status] = status_counts.get(turbine.status, 0) + 1
        location_type = turbine.get_location_type()
        location_counts[location_type] = location_counts.get(location_type, 0) + 1
    
    print("Status Distribution:")
    for status, count in status_counts.items():
        print(f"  {status}: {count}")
    
    print("\nLocation Distribution:")
    for location_type, count in location_counts.items():
        print(f"  {location_type.title()}: {count}")
    
    print("\nSample Turbines:")
    for turbine in turbines[:5]:  # Show first 5
        print(f"  • {turbine.name} ({turbine.get_location_type()}) - {turbine.status}")
    
    if len(turbines) > 5:
        print(f"  ... and {len(turbines) - 5} more")
    
    print("-" * 60)
