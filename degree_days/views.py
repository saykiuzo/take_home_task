"""
Views for the degree_days app.
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .services import DegreeDaysCalculator


@swagger_auto_schema(
    method='get',
    operation_description="""
    Calculate forecasted degree days for a specific location and date.
    
    Uses 3-hourly temperature data from World Weather Online API.
    Implements the formula: DD = (1/8) × Σ max(0, T_i - T_base) for all 8 intervals.
    
    Spatially-aware caching is applied automatically (10km tolerance).
    """,
    manual_parameters=[
        openapi.Parameter(
            'latitude',
            openapi.IN_QUERY,
            description="Latitude of the location (decimal degrees, -90 to 90)",
            type=openapi.TYPE_NUMBER,
            required=True,
            example=37.7749
        ),
        openapi.Parameter(
            'longitude',
            openapi.IN_QUERY,
            description="Longitude of the location (decimal degrees, -180 to 180)",
            type=openapi.TYPE_NUMBER,
            required=True,
            example=-122.4194
        ),
        openapi.Parameter(
            'forecast_date',
            openapi.IN_QUERY,
            description="Target date for forecast (format: YYYY-MM-DD)",
            type=openapi.TYPE_STRING,
            required=True,
            example="2026-01-28"
        ),
        openapi.Parameter(
            'base_temperature',
            openapi.IN_QUERY,
            description="Base temperature in Celsius (default: 18.0)",
            type=openapi.TYPE_NUMBER,
            required=False,
            example=18.0
        ),
    ],
    responses={
        200: openapi.Response(
            description="Degree days calculated successfully",
            examples={
                "application/json": {
                    "latitude": 37.7749,
                    "longitude": -122.4194,
                    "forecast_date": "2026-01-28",
                    "base_temperature": 18.0,
                    "temperatures": [12.0, 11.0, 11.0, 10.0, 11.0, 11.0, 12.0, 12.0],
                    "degree_hours": [0, 0, 0, 0, 0, 0, 0, 0],
                    "num_intervals": 8,
                    "degree_days": 0.0,
                    "unit": "degree_days"
                }
            }
        ),
        400: openapi.Response(
            description="Bad request - invalid parameters",
            examples={
                "application/json": {
                    "error": "latitude parameter is required"
                }
            }
        ),
        500: openapi.Response(
            description="Internal server error",
            examples={
                "application/json": {
                    "error": "Internal server error: ..."
                }
            }
        ),
    }
)
@api_view(['GET'])
def degree_days_view(request):
    """
    GET /degree-days
    
    Calculate forecasted degree days for a specific location and date.
    
    Query Parameters:
        - latitude (required): Latitude of the location
        - longitude (required): Longitude of the location
        - forecast_date (required): Date in YYYY-MM-DD format
        - base_temperature (optional): Base temperature in Celsius (default: 18.0)
    
    Returns:
        JSON response with degree days calculation
    """
    latitude = request.GET.get('latitude')
    longitude = request.GET.get('longitude')
    forecast_date = request.GET.get('forecast_date')
    base_temperature = request.GET.get('base_temperature')
    
    if not latitude:
        return Response(
            {'error': 'latitude parameter is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not longitude:
        return Response(
            {'error': 'longitude parameter is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not forecast_date:
        return Response(
            {'error': 'forecast_date parameter is required (format: YYYY-MM-DD)'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        latitude = float(latitude)
        longitude = float(longitude)
        
        if base_temperature is not None:
            base_temperature = float(base_temperature)
        
    except ValueError as e:
        return Response(
            {'error': f'Invalid parameter format: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not (-90 <= latitude <= 90):
        return Response(
            {'error': 'latitude must be between -90 and 90'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not (-180 <= longitude <= 180):
        return Response(
            {'error': 'longitude must be between -180 and 180'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        calculator = DegreeDaysCalculator()
        result = calculator.calculate_degree_days(
            latitude=latitude,
            longitude=longitude,
            forecast_date=forecast_date,
            base_temperature=base_temperature
        )
        
        return Response(result, status=status.HTTP_200_OK)
        
    except ValueError as e:
        return Response(
            {'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    except Exception as e:
        return Response(
            {'error': f'Internal server error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
