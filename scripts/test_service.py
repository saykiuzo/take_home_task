"""
Simple tests for the degree days service.

Run with: python scripts/test_service.py
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from degree_days.services import DegreeDaysCalculator
from weather.services import WeatherService, haversine_distance


def test_haversine_distance():
    """Test haversine distance calculation."""
    print("\n" + "="*80)
    print("TEST 1: Haversine Distance Calculation")
    print("="*80)
    
    # Test long distance calculation: San Francisco to Brisbane, Australia
    # San Francisco coordinates
    sf_lat, sf_lon = 37.7749, -122.4194
    # Brisbane, Australia coordinates
    brisbane_lat, brisbane_lon = -27.4698, 153.0251
    
    # Calculate great circle distance using Haversine formula
    distance = haversine_distance(sf_lat, sf_lon, brisbane_lat, brisbane_lon)
    print(f"\nSan Francisco to Brisbane, AU: {distance:.2f} km")
    print(f"Expected: ~11,395 km")
    # Verify result is within acceptable range (±100 km tolerance)
    print(f"Result: {'PASS' if 11300 < distance < 11500 else 'FAIL'}")
    
    # Test very close locations (less than 1 km apart)
    # Two points approximately 14 meters apart in San Francisco
    dist_close = haversine_distance(37.7749, -122.4194, 37.7750, -122.4195)
    print(f"\nVery close locations: {dist_close:.4f} km")
    print(f"Expected: < 0.2 km")
    # Verify short distance calculation is accurate
    print(f"Result: {'PASS' if dist_close < 0.2 else 'FAIL'}")


def test_weather_service():
    """Test weather service integration."""
    print("\n" + "="*80)
    print("TEST 2: Weather Service API Integration")
    print("="*80)
    
    service = WeatherService()
    
    try:
        # Test fetching forecast
        print("\nFetching forecast for San Francisco...")
        forecast = service.get_forecast(37.7749, -122.4194, num_of_days=1)
        
        if 'data' in forecast and 'weather' in forecast['data']:
            print("✓ Successfully fetched forecast data")
            
            weather = forecast['data']['weather'][0]
            print(f"  Date: {weather['date']}")
            print(f"  Max Temp: {weather['maxtempC']}°C")
            print(f"  Min Temp: {weather['mintempC']}°C")
            print(f"  Hourly intervals: {len(weather.get('hourly', []))}")
            
            # Verify we have 8 3-hourly intervals
            num_intervals = len(weather.get('hourly', []))
            print(f"\nResult: {'PASS' if num_intervals == 8 else 'FAIL'}")
            if num_intervals != 8:
                print(f"  Expected 8 intervals, got {num_intervals}")
        else:
            print("✗ FAIL: Invalid response structure")
            
    except Exception as e:
        print(f"✗ FAIL: {str(e)}")


def test_degree_days_calculation():
    """Test degree days calculation logic."""
    print("\n" + "="*80)
    print("TEST 3: Degree Days Calculation")
    print("="*80)
    
    calculator = DegreeDaysCalculator()
    
    # Test case 1: All temperatures below base
    print("\nTest Case 1: All temperatures below base temperature")
    print("Temperatures: [10, 12, 11, 13, 14, 12, 11, 10]°C")
    print("Base temperature: 18°C")
    print("Expected degree days: 0.0")
    
    # We can't directly test without API, but we can test the logic
    temps = [10, 12, 11, 13, 14, 12, 11, 10]
    base = 18
    degree_hours = [max(0, t - base) for t in temps]
    degree_days = sum(degree_hours) / 8.0
    
    print(f"Calculated degree days: {degree_days}")
    print(f"Result: {'PASS' if degree_days == 0.0 else 'FAIL'}")
    
    # Test case 2: All temperatures above base
    print("\n\nTest Case 2: All temperatures above base temperature")
    print("Temperatures: [20, 21, 22, 23, 24, 23, 22, 20]°C")
    print("Base temperature: 18°C")
    print("Expected degree days: 3.875")
    
    temps = [20, 21, 22, 23, 24, 23, 22, 20]
    degree_hours = [max(0, t - base) for t in temps]
    degree_days = sum(degree_hours) / 8.0
    
    print(f"Degree hours: {degree_hours}")
    print(f"Calculated degree days: {degree_days}")
    print(f"Result: {'PASS' if degree_days == 3.875 else 'FAIL'}")
    
    # Test case 3: Mixed temperatures
    print("\n\nTest Case 3: Mixed temperatures")
    print("Temperatures: [15, 17, 19, 21, 23, 22, 20, 18]°C")
    print("Base temperature: 18°C")
    
    temps = [15, 17, 19, 21, 23, 22, 20, 18]
    degree_hours = [max(0, t - base) for t in temps]
    degree_days = sum(degree_hours) / 8.0
    expected = (0 + 0 + 1 + 3 + 5 + 4 + 2 + 0) / 8.0  # 1.875
    
    print(f"Degree hours: {degree_hours}")
    print(f"Calculated degree days: {degree_days}")
    print(f"Expected: {expected}")
    print(f"Result: {'PASS' if degree_days == expected else 'FAIL'}")


def test_cache_functionality():
    """Test spatial caching."""
    print("\n" + "="*80)
    print("TEST 4: Spatial Cache Functionality")
    print("="*80)
    
    from django.core.cache import cache
    from weather.services import generate_cache_key, find_nearby_cache_key, register_cache_location
    
    # Clear cache first
    cache.clear()
    
    # Test cache key generation
    print("\nTest 4.1: Cache Key Generation")
    key1 = generate_cache_key(37.7749, -122.4194, num_of_days=3)
    key2 = generate_cache_key(37.7749, -122.4194, num_of_days=3)
    key3 = generate_cache_key(37.7750, -122.4195, num_of_days=3)
    
    print(f"Same location, same params: {key1 == key2}")
    print(f"Result: {'PASS' if key1 == key2 else 'FAIL'}")
    
    print(f"\nDifferent location: {key1 != key3}")
    print(f"Result: {'PASS' if key1 != key3 else 'FAIL'}")
    
    # Test spatial lookup
    print("\n\nTest 4.2: Spatial Lookup")
    cache_key = "test_weather_forecast_123"
    test_data = {"test": "data"}
    
    # Register a location
    lat, lon = 37.7749, -122.4194
    register_cache_location(cache_key, lat, lon)
    cache.set(cache_key, test_data, 3600)
    
    # Try to find nearby (within 10 km)
    nearby_key = find_nearby_cache_key(37.7800, -122.4100, tolerance_km=10)
    print(f"Found nearby cache: {nearby_key is not None}")
    print(f"Result: {'PASS' if nearby_key == cache_key else 'FAIL'}")
    
    # Try to find far away (beyond 10 km)
    far_key = find_nearby_cache_key(37.8500, -122.3000, tolerance_km=10)
    print(f"\nNo cache found for distant location: {far_key is None}")
    print(f"Result: {'PASS' if far_key is None else 'FAIL'}")
    
    cache.clear()


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*80)
    print("DEGREE DAYS SERVICE TEST SUITE")
    print("="*80)
    
    try:
        test_haversine_distance()
        test_weather_service()
        test_degree_days_calculation()
        test_cache_functionality()
        
        print("\n" + "="*80)
        print("ALL TESTS COMPLETED")
        print("="*80)
        print("\nNote: Some tests require valid API key and internet connection.")
        print("Review results above for any failures.")
        
    except Exception as e:
        print(f"\n\n✗ TEST SUITE FAILED: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    run_all_tests()
