# Django Weather & Forecasted Degree Days Task

## Getting Started
Before you begin, please email robert@rapidaim.io with subject "Exercise Started - [Your Name]" 
to confirm you've received the instructions. This starts your timer.

## Objective

Build a Django service that:

- Integrates with the World Weather Online API.
- Fetches weather forecasts.
- Computes **forecasted degree days** using 3-hourly data.
- Implements spatially-aware caching.
- Evaluates the spatial resolution of the weather API.

---

## External API Requirement (World Weather Online)

You must use the **World Weather Online (WWO)** API.

Steps required:

1. Create a free account at https://www.worldweatheronline.com/
2. Generate an API key in your dashboard.
3. Configure the API key in your project (environment variable or config file).

Your solution must clearly document how the API key is configured and used.

---

## Project Structure

Create a Django project with two apps:

- `weather`
- `degree_days`

---

## Weather App

Implement integration with World Weather Online.

Requirements:

- Fetch 3-day forecast by latitude/longitude.
- Use **3-hourly forecast data** from the API.
- Expose a reusable service layer for forecast retrieval.
- Implement caching with spatial tolerance.

Caching rules:

- If a request is spatially close to a previous request, return cached data.
- Cache must be invalidated if any non-spatial parameter differs.
- Spatial tolerance must be defined and justified.

---

## Spatial Resolution Test

Create a standalone script:

```
scripts/spatial_resolution_test.py
```

Requirements:

- Assess the spatial resolution of the World Weather Online API in California.
- Produce reproducible results.
- Document findings.

---

## Degree Days App (Forecast-Based, 3-Hourly)

Implement a single endpoint:

```
GET /degree-days
```

### Inputs

- latitude
- longitude
- forecast_date (YYYY-MM-DD)
- optional base_temperature (default must be documented)

### Requirements

- Use **forecast data only** (no historical data available in free tier).
- Use **3-hourly temperature data** from the weather API.
- Compute degree days with **3-hourly accuracy**.
- Reuse the weather service and caching layer.

---

## Degree Day Computation (3-Hourly Formula)

Let:

- T_i = temperature at 3-hour interval i
- T_base = base temperature
- There are 8 intervals per day (24 / 3 = 8)

For each 3-hour interval:

```
dh_i = max(0, T_i - T_base)
```

Daily degree days:

```
DD_day = (1 / 8) * sum(dh_i over all 3-hour intervals in the day)
```

Total forecasted degree days:

```
DD_total = sum(DD_day over forecast horizon)
```

Your implementation must follow this logic.

---

## Deliverables

Repository must contain:

- Working Django project.
- Spatial resolution script.
- Clear documentation of design decisions.
- Instructions to run the project.

---

## Evaluation Criteria

We will evaluate:

- System design and architecture
- API design
- Correctness
- Caching strategy
- Spatial reasoning
- Code quality
- Documentation clarity

---

## Time Expectation

Designed for ~4–5 hours of work.
