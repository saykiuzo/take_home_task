"""
Weather service layer for World Weather Online API integration.
"""
import requests
from django.conf import settings
from django.core.cache import cache
from typing import Dict, Any, Optional
import hashlib
import json
from math import radians, cos, sin, asin, sqrt


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees).
    Returns distance in kilometers.
    """
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    
    r = 6371
    
    return c * r


def find_nearby_cache_key(latitude: float, longitude: float, 
                          tolerance_km: float = None) -> Optional[str]:
    """
    Find a cache key for a location within the spatial tolerance.
    
    Args:
        latitude: Target latitude
        longitude: Target longitude
        tolerance_km: Maximum distance in km to consider as nearby
    
    Returns:
        Cache key if found, None otherwise
    """
    if tolerance_km is None:
        tolerance_km = settings.CACHE_SPATIAL_TOLERANCE_KM
    
    locations_key = "weather_locations"
    cached_locations = cache.get(locations_key, [])
    
    for cached_loc in cached_locations:
        cached_lat = cached_loc['lat']
        cached_lon = cached_loc['lon']
        distance = haversine_distance(latitude, longitude, cached_lat, cached_lon)
        
        if distance <= tolerance_km:
            return cached_loc['cache_key']
    
    return None


def generate_cache_key(latitude: float, longitude: float, **params) -> str:
    """
    Generate a cache key based on location and parameters.
    
    Args:
        latitude: Latitude
        longitude: Longitude
        **params: Additional parameters (e.g., num_of_days)
    
    Returns:
        Cache key string
    """
    lat_rounded = round(latitude, 4)
    lon_rounded = round(longitude, 4)
    
    params_str = json.dumps(params, sort_keys=True)
    cache_data = f"{lat_rounded}_{lon_rounded}_{params_str}"
    cache_hash = hashlib.md5(cache_data.encode()).hexdigest()
    
    return f"weather_forecast_{cache_hash}"


def register_cache_location(cache_key: str, latitude: float, longitude: float):
    """
    Register a cached location for spatial lookup.
    
    Args:
        cache_key: The cache key used for the forecast
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    locations_key = "weather_locations"
    cached_locations = cache.get(locations_key, [])
    
    cached_locations.append({
        'lat': latitude,
        'lon': longitude,
        'cache_key': cache_key
    })
    
    cache.set(locations_key, cached_locations, settings.CACHE_TIMEOUT_SECONDS)


class WeatherService:
    """
    Service class for fetching weather forecast data from World Weather Online API.
    """
    
    def __init__(self):
        self.api_key = settings.WWO_API_KEY
        self.api_url = settings.WWO_API_URL
    
    def get_forecast(self, latitude: float, longitude: float, 
                     num_of_days: int = 3, use_cache: bool = True) -> Dict[str, Any]:
        """
        Fetch weather forecast for a given location.
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            num_of_days: Number of days to forecast (default: 3)
            use_cache: Whether to use caching (default: True)
        
        Returns:
            Dictionary containing forecast data
        
        Raises:
            requests.RequestException: If API request fails
            ValueError: If API returns an error
        """
        if use_cache:
            nearby_key = find_nearby_cache_key(latitude, longitude)
            if nearby_key:
                cached_data = cache.get(nearby_key)
                if cached_data:
                    return cached_data
        
        cache_key = generate_cache_key(latitude, longitude, num_of_days=num_of_days)
        
        if use_cache:
            cached_data = cache.get(cache_key)
            if cached_data:
                return cached_data
        
        params = {
            'key': self.api_key,
            'q': f"{latitude},{longitude}",
            'format': 'json',
            'num_of_days': num_of_days,
            'tp': 3
        }
        
        try:
            response = requests.get(self.api_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if 'data' in data and 'error' in data['data']:
                error_msg = data['data']['error'][0]['msg']
                raise ValueError(f"API Error: {error_msg}")
            
            if use_cache:
                cache.set(cache_key, data, settings.CACHE_TIMEOUT_SECONDS)
                register_cache_location(cache_key, latitude, longitude)
            
            return data
            
        except requests.RequestException as e:
            raise requests.RequestException(f"Failed to fetch weather data: {str(e)}")
    
    def get_hourly_temperatures(self, latitude: float, longitude: float, 
                                target_date: str) -> list:
        """
        Get 3-hourly temperature data for a specific date.
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            target_date: Date in YYYY-MM-DD format
        
        Returns:
            List of temperature values (in Celsius) for 3-hourly intervals
        """
        forecast_data = self.get_forecast(latitude, longitude)
        
        if 'data' not in forecast_data or 'weather' not in forecast_data['data']:
            return []
        
        weather_days = forecast_data['data']['weather']
        
        for day in weather_days:
            if day['date'] == target_date:
                hourly_data = day.get('hourly', [])
                temperatures = []
                
                for hour in hourly_data:
                    temp_c = float(hour['tempC'])
                    temperatures.append(temp_c)
                
                return temperatures
        
        return []
