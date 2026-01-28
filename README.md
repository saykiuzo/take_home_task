# Django Weather & Forecasted Degree Days Service

A Django-based service that integrates with the World Weather Online API to fetch weather forecasts and compute forecasted degree days using 3-hourly temperature data.

## Features

- **World Weather Online API Integration**: Fetches 3-day weather forecasts with 3-hourly granularity
- **Spatially-Aware Caching**: Implements intelligent caching based on geographic proximity using Haversine distance
- **Degree Days Calculation**: Computes forecasted degree days using the 3-hourly formula
- **REST API**: Clean REST endpoint for degree days queries
- **Spatial Resolution Testing**: Standalone script to evaluate API spatial resolution

## Project Structure

```
take_home_task/
├── config/                 # Django project settings
├── weather/               # Weather API integration app
│   └── services.py       # Weather service layer with caching
├── degree_days/          # Degree days calculation app
│   ├── services.py       # Degree days calculator
│   ├── views.py          # REST API views
│   └── urls.py           # URL routing
├── scripts/              # Utility scripts
│   └── spatial_resolution_test.py
├── manage.py
├── requirements.txt
├── .env                  # Environment configuration (not in git)
└── .env.example         # Example environment file
```

## Setup Instructions

### 1. Prerequisites

- Python 3.8+
- World Weather Online API key (get one at https://www.worldweatheronline.com/)

### 2. Installation

```bash
# Clone the repository
cd take_home_task

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\Activate.ps1
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Copy `.env.example` to `.env` and configure:

```env
# World Weather Online API Configuration
WWO_API_KEY=your_api_key_here

# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True

# Cache Settings
CACHE_SPATIAL_TOLERANCE_KM=10
CACHE_TIMEOUT_SECONDS=3600
```

### 4. Database Setup

```bash
python manage.py migrate
```

### 5. Run Development Server

```bash
python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`

## API Documentation

### Interactive Swagger UI

Access the interactive API documentation at:

- **Swagger UI**: http://127.0.0.1:8000/swagger/
- **ReDoc**: http://127.0.0.1:8000/redoc/
- **OpenAPI Schema (JSON)**: http://127.0.0.1:8000/swagger.json
- **OpenAPI Schema (YAML)**: http://127.0.0.1:8000/swagger.yaml

The Swagger UI allows you to:
- View all available endpoints
- See detailed parameter descriptions
- Try out API calls directly from the browser
- View request/response examples
- Understand the degree days calculation formula

## API Usage

### Endpoint: GET /degree-days

Calculate forecasted degree days for a specific location and date.

**Query Parameters:**

- `latitude` (required): Latitude of the location (float, -90 to 90)
- `longitude` (required): Longitude of the location (float, -180 to 180)
- `forecast_date` (required): Date in YYYY-MM-DD format
- `base_temperature` (optional): Base temperature in Celsius (default: 18.0)

**Example Request:**

```bash
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7749&longitude=-122.4194&forecast_date=2026-01-28"
```

**Example Response:**

```json
{
    "latitude": 37.7749,
    "longitude": -122.4194,
    "forecast_date": "2026-01-28",
    "base_temperature": 18.0,
    "temperatures": [12.5, 11.8, 11.2, 10.9, 11.5, 13.2, 15.8, 17.3],
    "degree_hours": [0, 0, 0, 0, 0, 0, 0, 0],
    "num_intervals": 8,
    "degree_days": 0.0,
    "unit": "degree_days"
}
```

## Degree Days Calculation

The service uses the **3-hourly formula** as specified:

For each 3-hour interval `i`:
```
dh_i = max(0, T_i - T_base)
```

Daily degree days:
```
DD_day = (1/8) * sum(dh_i over all 8 intervals in the day)
```

Where:
- `T_i` = temperature at 3-hour interval i (from API)
- `T_base` = base temperature (default: 18°C)
- There are 8 intervals per day (24 hours / 3 hours = 8)

## Caching Strategy

### Spatial Tolerance

The service implements **spatially-aware caching** with the following logic:

1. **Exact Match Check**: First checks for cached data with identical coordinates
2. **Nearby Location Check**: If no exact match, searches for cached data within the spatial tolerance (default: 10 km)
3. **Haversine Distance**: Uses the Haversine formula to calculate great-circle distances
4. **Parameter Validation**: Cache is invalidated if any non-spatial parameter differs

### Design Decisions

**Why 10 km tolerance?**

- Based on empirical testing (see Spatial Resolution Test)
- Balances cache efficiency with data accuracy
- World Weather Online API often returns the same data for locations within ~10 km
- Conservative enough to avoid serving incorrect data for diverse microclimates

**Cache Invalidation:**

- Time-based: Data expires after 1 hour (configurable via `CACHE_TIMEOUT_SECONDS`)
- Parameter-based: Different `num_of_days` or other parameters create separate cache entries

**Cache Storage:**

- Uses Django's Local Memory Cache (`LocMemCache`) for simplicity
- Production deployments should use Redis or Memcached

## Spatial Resolution Test

Run the spatial resolution test to evaluate the WWO API's spatial granularity:

```bash
python scripts/spatial_resolution_test.py
```

### What It Tests

1. **Fine Grid (1 km steps)**: Tests a 5x5 grid around San Francisco with 1 km spacing
2. **Medium Grid (5 km steps)**: Tests a 5x5 grid around Los Angeles with 5 km spacing
3. **Coarse Grid (10 km steps)**: Tests a 5x5 grid around Sacramento with 10 km spacing
4. **Linear Transect**: Tests 10 points along a line from San Diego to San Francisco

### Test Results

The script will output:
- Which nearby locations return identical vs. different weather data
- Distance thresholds where data changes
- Recommendations for cache spatial tolerance

**Expected Findings:**

- API resolution varies by region (finer in urban areas, coarser in rural areas)
- Data typically identical within 5-15 km in most California locations
- The API likely uses a grid-based model with nearest-neighbor lookups

## Design Decisions

### Architecture

**Service Layer Pattern:**
- Weather fetching logic isolated in `weather/services.py`
- Degree days calculation in `degree_days/services.py`
- Views remain thin, delegating to service classes

**Separation of Concerns:**
- `weather` app: API integration and caching only
- `degree_days` app: Business logic for degree days calculation
- Each app can be tested and modified independently

### API Design

**REST Principles:**
- GET endpoint for read-only queries
- Query parameters for filtering
- JSON responses
- Proper HTTP status codes (200, 400, 500)

**Error Handling:**
- Comprehensive input validation
- Descriptive error messages
- Graceful handling of API failures

### Technology Choices

**Django REST Framework:**
- Provides `@api_view` decorator for simple endpoints
- Automatic request parsing and response serialization
- Built-in content negotiation

**Requests Library:**
- Industry-standard HTTP client
- Simple, readable API for external requests
- Good error handling

**Python Decouple:**
- Clean separation of settings from code
- Easy environment variable management
- Secure API key handling

## Testing the Service

### Manual Testing

```bash
# Test with default base temperature (18°C)
curl "http://127.0.0.1:8000/degree-days/?latitude=34.0522&longitude=-118.2437&forecast_date=2026-01-28"

# Test with custom base temperature (20°C)
curl "http://127.0.0.1:8000/degree-days/?latitude=34.0522&longitude=-118.2437&forecast_date=2026-01-28&base_temperature=20"

# Test caching (run twice, second should be faster)
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7749&longitude=-122.4194&forecast_date=2026-01-28"
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7749&longitude=-122.4194&forecast_date=2026-01-28"

# Test spatial caching (slightly different coordinates, should use cache)
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7750&longitude=-122.4195&forecast_date=2026-01-28"
```

### Error Cases

```bash
# Missing required parameter
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7749"

# Invalid date format
curl "http://127.0.0.1:8000/degree-days/?latitude=37.7749&longitude=-122.4194&forecast_date=2026/01/28"

# Invalid latitude
curl "http://127.0.0.1:8000/degree-days/?latitude=95&longitude=-122.4194&forecast_date=2026-01-28"
```

## World Weather Online API

### API Documentation

- Base URL: `https://api.worldweatheronline.com/premium/v1/weather.ashx`
- Free tier: 500 requests/day
- Requires API key authentication

### Request Parameters Used

- `key`: API key
- `q`: Location (latitude,longitude format)
- `format`: Response format (json)
- `num_of_days`: Number of forecast days (1-7)
- `tp`: Time interval in hours (3 for 3-hourly)

### Response Structure

```json
{
  "data": {
    "request": [{
      "query": "37.7749,-122.4194",
      "type": "LatLon"
    }],
    "weather": [{
      "date": "2026-01-28",
      "maxtempC": "18",
      "mintempC": "10",
      "hourly": [
        {
          "time": "0",
          "tempC": "12",
          "humidity": "75",
          ...
        },
        ...
      ]
    }]
  }
}
```

## Future Enhancements

1. **Persistent Cache**: Implement Redis/Memcached for production
2. **Database Storage**: Store historical calculations for analysis
3. **Batch Endpoint**: Support multiple locations in one request
4. **Authentication**: Add API key authentication for endpoint access
5. **Rate Limiting**: Implement rate limiting to protect the service
6. **Monitoring**: Add logging and metrics for cache hit rates
7. **Testing**: Add comprehensive unit and integration tests
8. **Documentation**: Generate API docs with Swagger/OpenAPI

## License

This project is created for test purposes.

## Contact

For questions or issues, please contact me.

