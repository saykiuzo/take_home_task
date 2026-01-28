"""
Degree days computation service.
"""
from datetime import datetime
from typing import List, Optional
from weather.services import WeatherService


class DegreeDaysCalculator:
    """
    Calculator for forecasted degree days based on 3-hourly temperature data.
    """
    
    DEFAULT_BASE_TEMPERATURE = 18.0
    
    def __init__(self):
        self.weather_service = WeatherService()
    
    def calculate_degree_days(self, latitude: float, longitude: float,
                             forecast_date: str, base_temperature: float = None) -> dict:
        """
        Calculate forecasted degree days for a specific date.
        
        Uses the 3-hourly formula:
        - For each 3-hour interval i: dh_i = max(0, T_i - T_base)
        - Daily degree days: DD_day = (1/8) * sum(dh_i over all 8 intervals)
        - Total forecasted: sum over all forecast days
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            forecast_date: Date in YYYY-MM-DD format
            base_temperature: Base temperature in Celsius (default: 18.0)
        
        Returns:
            Dictionary with calculation results
        """
        if base_temperature is None:
            base_temperature = self.DEFAULT_BASE_TEMPERATURE
        
        try:
            datetime.strptime(forecast_date, '%Y-%m-%d')
        except ValueError:
            raise ValueError("forecast_date must be in YYYY-MM-DD format")
        
        temperatures = self.weather_service.get_hourly_temperatures(
            latitude, longitude, forecast_date
        )
        
        if not temperatures:
            raise ValueError(f"No forecast data available for {forecast_date}")
        
        degree_hours = []
        for temp in temperatures:
            dh = max(0, temp - base_temperature)
            degree_hours.append(dh)
        
        num_intervals = len(degree_hours)
        degree_days = sum(degree_hours) / 8.0
        
        return {
            'latitude': latitude,
            'longitude': longitude,
            'forecast_date': forecast_date,
            'base_temperature': base_temperature,
            'temperatures': temperatures,
            'degree_hours': degree_hours,
            'num_intervals': num_intervals,
            'degree_days': round(degree_days, 2),
            'unit': 'degree_days'
        }
    
    def calculate_multi_day_degree_days(self, latitude: float, longitude: float,
                                       start_date: str, num_days: int = 3,
                                       base_temperature: float = None) -> dict:
        """
        Calculate forecasted degree days over multiple days.
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            start_date: Starting date in YYYY-MM-DD format
            num_days: Number of days to forecast
            base_temperature: Base temperature in Celsius
        
        Returns:
            Dictionary with multi-day calculation results
        """
        if base_temperature is None:
            base_temperature = self.DEFAULT_BASE_TEMPERATURE
        
        forecast_data = self.weather_service.get_forecast(
            latitude, longitude, num_of_days=num_days
        )
        
        if 'data' not in forecast_data or 'weather' not in forecast_data['data']:
            raise ValueError("No forecast data available")
        
        weather_days = forecast_data['data']['weather']
        daily_results = []
        total_degree_days = 0.0
        
        for day in weather_days:
            date = day['date']
            hourly_data = day.get('hourly', [])
            
            temperatures = [float(hour['tempC']) for hour in hourly_data]
            
            degree_hours = [max(0, temp - base_temperature) for temp in temperatures]
            
            daily_dd = sum(degree_hours) / 8.0
            total_degree_days += daily_dd
            
            daily_results.append({
                'date': date,
                'temperatures': temperatures,
                'degree_hours': degree_hours,
                'degree_days': round(daily_dd, 2)
            })
        
        return {
            'latitude': latitude,
            'longitude': longitude,
            'base_temperature': base_temperature,
            'num_days': len(daily_results),
            'daily_results': daily_results,
            'total_degree_days': round(total_degree_days, 2),
            'unit': 'degree_days'
        }
