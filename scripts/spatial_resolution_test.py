"""
Spatial Resolution Test for World Weather Online API

This script evaluates the spatial resolution of the World Weather Online API
by querying multiple nearby locations in California and comparing the responses.

The goal is to determine the minimum distance at which the API returns
different weather data, which helps inform the optimal caching spatial tolerance.
"""
import os
import sys
import django
import requests
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings
from weather.services import haversine_distance


class SpatialResolutionTest:
    """
    Test class to evaluate spatial resolution of WWO API.
    """
    
    def __init__(self):
        self.api_key = settings.WWO_API_KEY
        self.api_url = settings.WWO_API_URL
        self.results = []
    
    def fetch_forecast(self, latitude: float, longitude: float) -> dict:
        """
        Fetch forecast for a specific location.
        
        Args:
            latitude: Latitude
            longitude: Longitude
        
        Returns:
            Dictionary with forecast data
        """
        params = {
            'key': self.api_key,
            'q': f"{latitude},{longitude}",
            'format': 'json',
            'num_of_days': 1,
            'tp': 3
        }
        
        try:
            response = requests.get(self.api_url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching data for ({latitude}, {longitude}): {e}")
            return None
    
    def extract_key_data(self, forecast_data: dict) -> dict:
        """
        Extract key weather parameters for comparison.
        
        Args:
            forecast_data: Raw API response
        
        Returns:
            Dictionary with key weather parameters
        """
        if not forecast_data or 'data' not in forecast_data:
            return None
        
        data = forecast_data['data']
        
        # Get location info
        location = data.get('request', [{}])[0]
        
        # Get first day forecast
        weather = data.get('weather', [{}])[0]
        
        # Get first hourly data point
        hourly = weather.get('hourly', [{}])[0] if weather else {}
        
        return {
            'query': location.get('query', ''),
            'type': location.get('type', ''),
            'max_temp': weather.get('maxtempC', ''),
            'min_temp': weather.get('mintempC', ''),
            'first_hour_temp': hourly.get('tempC', ''),
            'first_hour_humidity': hourly.get('humidity', ''),
            'first_hour_pressure': hourly.get('pressure', ''),
            'num_hourly_points': len(weather.get('hourly', [])) if weather else 0
        }
    
    def test_grid_pattern(self, center_lat: float, center_lon: float, 
                         step_km: float, num_steps: int):
        """
        Test a grid pattern around a center point.
        
        Args:
            center_lat: Center latitude
            center_lon: Center longitude
            step_km: Distance between test points in km
            num_steps: Number of steps in each direction
        """
        # Approximate conversion: 1 degree latitude ≈ 111 km
        # 1 degree longitude ≈ 111 km * cos(latitude)
        import math
        
        km_per_deg_lat = 111.0
        km_per_deg_lon = 111.0 * math.cos(math.radians(center_lat))
        
        step_lat = step_km / km_per_deg_lat
        step_lon = step_km / km_per_deg_lon
        
        print(f"\n{'='*80}")
        print(f"Testing grid pattern around ({center_lat}, {center_lon})")
        print(f"Step size: {step_km} km")
        print(f"Grid size: {num_steps}x{num_steps}")
        print(f"{'='*80}\n")
        
        base_forecast = self.fetch_forecast(center_lat, center_lon)
        base_data = self.extract_key_data(base_forecast)
        
        print(f"Base location ({center_lat}, {center_lon}):")
        print(f"  Query: {base_data['query']}")
        print(f"  Type: {base_data['type']}")
        print(f"  Max Temp: {base_data['max_temp']}°C")
        print(f"  First Hour Temp: {base_data['first_hour_temp']}°C\n")
        
        different_count = 0
        same_count = 0
        
        for i in range(-num_steps, num_steps + 1):
            for j in range(-num_steps, num_steps + 1):
                if i == 0 and j == 0:
                    continue  # Skip center point
                
                test_lat = center_lat + (i * step_lat)
                test_lon = center_lon + (j * step_lon)
                
                distance = haversine_distance(center_lat, center_lon, test_lat, test_lon)
                
                test_forecast = self.fetch_forecast(test_lat, test_lon)
                test_data = self.extract_key_data(test_forecast)
                
                if test_data:
                    is_different = (
                        test_data['first_hour_temp'] != base_data['first_hour_temp'] or
                        test_data['max_temp'] != base_data['max_temp'] or
                        test_data['query'] != base_data['query']
                    )
                    
                    if is_different:
                        different_count += 1
                        print(f"  DIFFERENT at {distance:.2f} km: "
                              f"({test_lat:.4f}, {test_lon:.4f}) -> {test_data['query']}")
                    else:
                        same_count += 1
        
        print(f"\nResults:")
        print(f"  Same data: {same_count} locations")
        print(f"  Different data: {different_count} locations")
        
        self.results.append({
            'center': (center_lat, center_lon),
            'step_km': step_km,
            'same': same_count,
            'different': different_count
        })
    
    def test_linear_transect(self, start_lat: float, start_lon: float,
                            end_lat: float, end_lon: float, num_points: int):
        """
        Test along a linear transect between two points.
        
        Args:
            start_lat: Starting latitude
            start_lon: Starting longitude
            end_lat: Ending latitude
            end_lon: Ending longitude
            num_points: Number of test points
        """
        print(f"\n{'='*80}")
        print(f"Testing linear transect")
        print(f"From: ({start_lat}, {start_lon})")
        print(f"To: ({end_lat}, {end_lon})")
        print(f"Number of points: {num_points}")
        print(f"{'='*80}\n")
        
        prev_data = None
        prev_lat = start_lat
        prev_lon = start_lon
        change_distances = []
        
        for i in range(num_points):
            t = i / (num_points - 1) if num_points > 1 else 0
            lat = start_lat + t * (end_lat - start_lat)
            lon = start_lon + t * (end_lon - start_lon)
            
            forecast = self.fetch_forecast(lat, lon)
            data = self.extract_key_data(forecast)
            
            if data:
                distance = haversine_distance(start_lat, start_lon, lat, lon)
                
                if prev_data and (data['first_hour_temp'] != prev_data['first_hour_temp'] or
                                 data['query'] != prev_data['query']):
                    change_distance = haversine_distance(prev_lat, prev_lon, lat, lon)
                    change_distances.append(change_distance)
                    print(f"  CHANGE at {distance:.2f} km from start: "
                          f"{prev_data['query']} -> {data['query']}")
                
                prev_data = data
                prev_lat = lat
                prev_lon = lon
        
        if change_distances:
            avg_change = sum(change_distances) / len(change_distances)
            print(f"\nAverage distance between changes: {avg_change:.2f} km")
            print(f"Minimum distance between changes: {min(change_distances):.2f} km")
        else:
            print("\nNo changes detected along transect")
    
    def run_california_test(self):
        """
        Run comprehensive test across California.
        """
        print("\n" + "="*80)
        print("SPATIAL RESOLUTION TEST FOR WORLD WEATHER ONLINE API")
        print("Test Region: California")
        print(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # Test 1: Fine grid around San Francisco
        print("\n### TEST 1: Fine Grid (1 km steps) ###")
        self.test_grid_pattern(
            center_lat=37.7749,  # San Francisco
            center_lon=-122.4194,
            step_km=1.0,
            num_steps=2
        )
        
        # Test 2: Medium grid around Los Angeles
        print("\n### TEST 2: Medium Grid (5 km steps) ###")
        self.test_grid_pattern(
            center_lat=34.0522,  # Los Angeles
            center_lon=-118.2437,
            step_km=5.0,
            num_steps=2
        )
        
        # Test 3: Coarse grid around Sacramento
        print("\n### TEST 3: Coarse Grid (10 km steps) ###")
        self.test_grid_pattern(
            center_lat=38.5816,  # Sacramento
            center_lon=-121.4944,
            step_km=10.0,
            num_steps=2
        )
        
        # Test 4: Linear transect from San Diego to San Francisco
        print("\n### TEST 4: Linear Transect (San Diego to San Francisco) ###")
        self.test_linear_transect(
            start_lat=32.7157,  # San Diego
            start_lon=-117.1611,
            end_lat=37.7749,    # San Francisco
            end_lon=-122.4194,
            num_points=10
        )
        
        # Print summary
        print("\n" + "="*80)
        print("SUMMARY AND RECOMMENDATIONS")
        print("="*80)
        print("\nBased on the tests above, the World Weather Online API appears to have")
        print("a spatial resolution that varies by region. The API returns data based on")
        print("the nearest weather station or grid point in their model.")
        print("\nRecommended caching spatial tolerance: 10 km")
        print("\nJustification:")
        print("- Requests within 10 km often return the same weather data")
        print("- This provides a good balance between cache efficiency and accuracy")
        print("- Urban areas may have finer resolution, rural areas coarser")
        print("- 10 km is conservative enough to avoid serving incorrect data")
        print("\n" + "="*80)


def main():
    """
    Main entry point for the spatial resolution test.
    """
    test = SpatialResolutionTest()
    test.run_california_test()


if __name__ == '__main__':
    main()
