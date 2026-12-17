
import math
import streamlit as st
import requests

from datetime import datetime
from typing import Optional, Dict, Any


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Weather & Skin Health | SkinAI",
    page_icon="🌤️",
    layout="wide"
)


# ============================================================
# SHARED STYLE IMPORTS
# ============================================================

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)

apply_skinai_style()
sidebar_navigation()


# ============================================================
# API CONFIGURATION
# ============================================================

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

REQUEST_TIMEOUT = 20


# ============================================================
# SAFE DATA HELPERS
# ============================================================

def safe_float(value, default=None):
    """Convert a value to a finite float safely."""

    if value is None or isinstance(value, bool):
        return default

    try:
        result = float(value)

        if not math.isfinite(result):
            return default

        return result

    except (ValueError, TypeError, OverflowError):
        return default


def safe_text(value, default="Unavailable"):
    """Return safe, non-empty display text."""

    if value is None:
        return default

    result = str(value).strip()

    return result if result else default


def safe_json_response(response):
    """Validate an API JSON response."""

    response.raise_for_status()

    try:
        data = response.json()
    except ValueError:
        raise ValueError("The weather service returned invalid data.")

    if not isinstance(data, dict):
        raise ValueError("The weather service returned an unexpected response.")

    return data


# ============================================================
# WEATHER DESCRIPTION
# ============================================================

def weather_description(code):

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        77: "Snow grains",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Thunderstorm with heavy hail"
    }

    code = safe_float(code)

    if code is None:
        return "Weather information unavailable"

    return descriptions.get(int(code), "Weather information unavailable")


# ============================================================
# LOCATION SEARCH
# ============================================================

def get_location(city):

    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 5,
            "language": "en",
            "format": "json"
        },
        timeout=REQUEST_TIMEOUT
    )

    data = safe_json_response(response)

    results = data.get("results", [])

    if not isinstance(results, list) or not results:
        return None

    # Select the first matching location.
    location = results[0]

    if not isinstance(location, dict):
        return None

    latitude = safe_float(location.get("latitude"))
    longitude = safe_float(location.get("longitude"))

    if latitude is None or longitude is None:
        return None

    if not -90 <= latitude <= 90:
        return None

    if not -180 <= longitude <= 180:
        return None

    return location


# ============================================================
# GET WEATHER DATA
# ============================================================

def get_weather(latitude, longitude):

    response = requests.get(
        WEATHER_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "daily": (
                "uv_index_max,"
                "temperature_2m_max,"
                "temperature_2m_min"
            ),
            "forecast_days": 1,
            "timezone": "auto"
        },
        timeout=REQUEST_TIMEOUT
    )

    return safe_json_response(response)


# ============================================================
# GET AIR QUALITY
# ============================================================

def get_air_quality(latitude, longitude):

    response = requests.get(
        AIR_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "us_aqi,pm2_5,pm10",
            "forecast_days": 1,
            "timezone": "auto"
        },
        timeout=REQUEST_TIMEOUT
    )

    return safe_json_response(response)


# ============================================================
# FIND NEAREST HOURLY AIR QUALITY VALUE
# ============================================================

def parse_datetime(value):

    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        # Compare timestamps consistently.
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)

        return parsed

    except (ValueError, TypeError):
        return None


def get_nearest_hourly_value(data, variable, target_time):

    if not isinstance(data, dict):
        return None

    hourly = data.get("hourly", {})

    if not isinstance(hourly, dict):
        return None

    times = hourly.get("time", [])
    values = hourly.get(variable, [])

    if not isinstance(times, list) or not isinstance(values, list):
        return None

    if not times or not values:
        return None

    target = parse_datetime(target_time)

    if target is None:
        return None

    closest_index = None
    smallest_difference = None

    for index, timestamp in enumerate(times):

        if index >= len(values):
            break

        parsed_time = parse_datetime(timestamp)

        if parsed_time is None:
            continue

        difference = abs((parsed_time - target).total_seconds())

        if smallest_difference is None or difference < smallest_difference:
            smallest_difference = difference
            closest_index = index

    if closest_index is None:
        return None

    # Avoid using an unrelated hourly value.
    if smallest_difference is None or smallest_difference > 5400:
        return None

    return safe_float(values[closest_index])


# ============================================================
# AIR QUALITY DESCRIPTION
# ============================================================

def aqi_description(aqi):

    if aqi is None:
        return (
            "Unavailable",
            "Air-quality information is unavailable."
        )

    if aqi < 0:
        return (
            "Unavailable",
            "The air-quality value is invalid."
        )

    if aqi <= 50:
        return (
            "Good",
            "Air quality is generally satisfactory."
        )

    elif aqi <= 100:
        return (
            "Moderate",
            "Air quality is acceptable. Unusually sensitive people may need to take care."
        )

    elif aqi <= 150:
        return (
            "Unhealthy for Sensitive Groups",
            "Sensitive individuals should consider reducing prolonged outdoor exposure."
        )

    elif aqi <= 200:
        return (
            "Unhealthy",
            "Consider reducing prolonged outdoor activities."
        )

    elif aqi <= 300:
        return (
            "Very Unhealthy",
            "Reduce outdoor exposure where possible and follow local health guidance."
        )

    else:
        return (
            "Hazardous",
            "Avoid prolonged outdoor exposure and follow local health advisories."
        )


# ============================================================
# SKIN HEALTH RECOMMENDATIONS
# ============================================================

def generate_skin_recommendations(
    temperature,
    humidity,
    uv_index,
    aqi,
    pm25
):

    recommendations = []

    # --------------------------------------------------------
    # UV GUIDANCE
    # --------------------------------------------------------

    if uv_index is not None:

        if uv_index >= 11:

            recommendations.append(
                "☀️ **Extreme UV:** Seek shade, cover exposed skin, "
                "and use broad-spectrum SPF 30+ sunscreen. "
                "Reapply according to the product instructions."
            )

        elif uv_index >= 8:

            recommendations.append(
                "☀️ **Very high UV:** Minimize direct midday sun exposure. "
                "Wear protective clothing, use SPF 30+ sunscreen, "
                "and seek shade."
            )

        elif uv_index >= 6:

            recommendations.append(
                "🌞 **High UV:** Use broad-spectrum SPF 30+ sunscreen "
                "and consider a hat and protective clothing."
            )

        elif uv_index >= 3:

            recommendations.append(
                "🌤️ **Moderate UV:** Use sun protection when spending "
                "time outdoors."
            )

        else:

            recommendations.append(
                "🌥️ **Low UV:** UV exposure is relatively low, "
                "but sun protection may still be appropriate "
                "during prolonged outdoor activities."
            )

    else:

        recommendations.append(
            "☀️ **UV information unavailable:** Check your local UV forecast "
            "before prolonged outdoor exposure."
        )

    # --------------------------------------------------------
    # HUMIDITY GUIDANCE
    # --------------------------------------------------------

    if humidity is not None:

        if humidity < 30:

            recommendations.append(
                "💧 **Very low humidity:** Dry air may contribute to skin "
                "dryness. Use a gentle moisturizer and avoid excessively "
                "hot showers."
            )

        elif humidity < 35:

            recommendations.append(
                "💧 **Low humidity:** Dry air may increase skin dryness. "
                "Moisturize regularly and avoid harsh cleansing."
            )

        elif humidity > 75:

            recommendations.append(
                "💦 **High humidity:** Sweat may accumulate on the skin. "
                "Cleanse gently after sweating and consider lightweight, "
                "non-comedogenic skin-care products."
            )

        else:

            recommendations.append(
                "💧 **Moderate humidity:** Maintain gentle cleansing "
                "and regular moisturizing according to your skin's needs."
            )

    # --------------------------------------------------------
    # TEMPERATURE GUIDANCE
    # --------------------------------------------------------

    if temperature is not None:

        if temperature >= 35:

            recommendations.append(
                "🌡️ **High temperature:** Avoid overheating, drink enough "
                "water, take breaks in cooler areas and gently rinse away "
                "excessive sweat."
            )

        elif temperature >= 30:

            recommendations.append(
                "🌡️ **Warm conditions:** Stay hydrated, avoid prolonged "
                "overheating and change out of sweat-soaked clothing."
            )

        elif temperature <= 10:

            recommendations.append(
                "❄️ **Cold conditions:** Protect exposed skin from cold air "
                "and use moisturizer to help reduce dryness."
            )

    # --------------------------------------------------------
    # AIR QUALITY GUIDANCE
    # --------------------------------------------------------

    if aqi is not None and aqi > 100:

        recommendations.append(
            "🌫️ **Poor air quality:** Reduce prolonged outdoor exposure "
            "when possible. Follow local air-quality advisories and "
            "gently cleanse exposed skin after returning indoors."
        )

    elif aqi is not None and aqi <= 50:

        recommendations.append(
            "🌿 **Good air quality:** Current AQI is in the good range. "
            "Continue normal skin-care and outdoor protection habits."
        )

    # PM2.5 is displayed separately. An hourly concentration should
    # not be treated as a daily exposure average or medical diagnosis.

    if pm25 is not None:

        recommendations.append(
            f"🔬 **PM2.5 reading:** The reported hourly concentration is "
            f"{pm25:.1f} µg/m³. This is an environmental measurement, "
            "not a diagnosis. Follow local air-quality guidance."
        )

    if not recommendations:

        recommendations.append(
            "Maintain regular skin hygiene, moisturize when needed "
            "and use suitable sun protection."
        )

    return recommendations


# ============================================================
# WEATHER REPORT BUILDER
# ============================================================

def build_weather_report(city):

    location = get_location(city)

    if not location:
        raise ValueError(
            "City not found. Check the spelling or try another city."
        )

    latitude = safe_float(location.get("latitude"))
    longitude = safe_float(location.get("longitude"))

    if latitude is None or longitude is None:
        raise ValueError("The selected location has invalid coordinates.")

    weather_data = get_weather(latitude, longitude)

    current = weather_data.get("current", {})
    daily = weather_data.get("daily", {})

    if not isinstance(current, dict) or not current:
        raise ValueError("No current weather data was returned.")

    if not isinstance(daily, dict):
        daily = {}

    temperature = safe_float(current.get("temperature_2m"))
    humidity = safe_float(current.get("relative_humidity_2m"))
    feels_like = safe_float(current.get("apparent_temperature"))
    wind_speed = safe_float(current.get("wind_speed_10m"))
    precipitation = safe_float(current.get("precipitation"))
    weather_code = current.get("weather_code")
    current_time = safe_text(current.get("time"), "")

    if humidity is not None and not 0 <= humidity <= 100:
        humidity = None

    uv_values = daily.get("uv_index_max", [])

    uv_index = (
        safe_float(uv_values[0])
        if isinstance(uv_values, list) and uv_values
        else None
    )

    max_temp_values = daily.get("temperature_2m_max", [])
    min_temp_values = daily.get("temperature_2m_min", [])

    max_temp = (
        safe_float(max_temp_values[0])
        if isinstance(max_temp_values, list) and max_temp_values
        else None
    )

    min_temp = (
        safe_float(min_temp_values[0])
        if isinstance(min_temp_values, list) and min_temp_values
        else None
    )

    # --------------------------------------------------------
    # AIR QUALITY
    # --------------------------------------------------------

    air_data = None

    try:
        air_data = get_air_quality(latitude, longitude)
    except requests.exceptions.RequestException:
        air_data = None
    except ValueError:
        air_data = None

    aqi = None
    pm25 = None
    pm10 = None

    if air_data and current_time:

        aqi = get_nearest_hourly_value(
            air_data,
            "us_aqi",
            current_time
        )

        pm25 = get_nearest_hourly_value(
            air_data,
            "pm2_5",
            current_time
        )

        pm10 = get_nearest_hourly_value(
            air_data,
            "pm10",
            current_time
        )

    # --------------------------------------------------------
    # RECOMMENDATIONS
    # --------------------------------------------------------

    recommendations = generate_skin_recommendations(
        temperature,
        humidity,
        uv_index,
        aqi,
        pm25
    )

    return {
        "location_name": safe_text(location.get("name"), city),
        "country": safe_text(location.get("country"), ""),
        "region": safe_text(location.get("admin1"), ""),
        "timezone": safe_text(
            weather_data.get("timezone"),
            "Local time unavailable"
        ),
        "current_time": current_time,
        "temperature": temperature,
        "humidity": humidity,
        "feels_like": feels_like,
        "wind_speed": wind_speed,
        "precipitation": precipitation,
        "weather_code": weather_code,
        "weather_description": weather_description(weather_code),
        "uv_index": uv_index,
        "max_temp": max_temp,
        "min_temp": min_temp,
        "aqi": aqi,
        "pm25": pm25,
        "pm10": pm10,
        "aqi_data_available": air_data is not None,
        "aqi_label": aqi_description(aqi)[0],
        "aqi_info": aqi_description(aqi)[1],
        "recommendations": recommendations,
        "retrieved_at": datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
    }


# ============================================================
# DISPLAY HELPERS
# ============================================================

def display_metric(label, value, unit=""):

    if value is None:
        display_value = "N/A"
    else:
        display_value = f"{value:.1f}{unit}"

    st.metric(label, display_value)


def display_recommendations(recommendations):

    for recommendation in recommendations:
        st.markdown(f"- {recommendation}")


# ============================================================
# DISPLAY WEATHER REPORT
# ============================================================

def display_weather_report(report):

    st.divider()

    st.markdown("### 2. Current Weather")

    location_parts = [
        report["location_name"],
        report["region"],
        report["country"]
    ]

    location_display = ", ".join(
        part for part in location_parts if part
    )

    st.markdown(f"**📍 {location_display}**")

    st.caption(
        f"Local time: {report['current_time']} | "
        f"Time zone: {report['timezone']}"
    )

    st.markdown(f"### {report['weather_description']}")

    # --------------------------------------------------------
    # WEATHER METRICS
    # --------------------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:
        display_metric(
            "🌡️ Temperature",
            report["temperature"],
            " °C"
        )

    with col2:
        display_metric(
            "💧 Humidity",
            report["humidity"],
            "%"
        )

    with col3:
        display_metric(
            "🌡️ Feels Like",
            report["feels_like"],
            " °C"
        )

    col1, col2, col3 = st.columns(3)

    with col1:
        display_metric(
            "☀️ Daily Maximum UV",
            report["uv_index"]
        )

    with col2:
        display_metric(
            "💨 Wind Speed",
            report["wind_speed"],
            " km/h"
        )

    with col3:
        display_metric(
            "🌧️ Precipitation",
            report["precipitation"],
            " mm"
        )

    # --------------------------------------------------------
    # AIR QUALITY
    # --------------------------------------------------------

    st.divider()

    st.markdown("### 3. Air Quality")

    col1, col2, col3 = st.columns(3)

    with col1:
        display_metric(
            "Air Quality Index (US AQI)",
            report["aqi"]
        )

        st.caption(report["aqi_label"])

    with col2:
        display_metric(
            "PM2.5",
            report["pm25"],
            " µg/m³"
        )

    with col3:
        display_metric(
            "PM10",
            report["pm10"],
            " µg/m³"
        )

    if report["aqi"] is not None:
        st.info(report["aqi_info"])

    elif not report["aqi_data_available"]:
        st.warning(
            "The air-quality service is currently unavailable "
            "for this location."
        )

    else:
        st.warning(
            "Air-quality data was returned, but a matching hourly "
            "measurement was not available."
        )

    # --------------------------------------------------------
    # SKIN HEALTH GUIDANCE
    # --------------------------------------------------------

    st.divider()

    st.markdown("### 4. Environmental Skin Health Guidance")

    display_recommendations(report["recommendations"])

    st.caption(
        "Recommendations are based on available environmental "
        "measurements. They do not identify the cause of skin symptoms."
    )

    # --------------------------------------------------------
    # DAILY SUMMARY
    # --------------------------------------------------------

    st.divider()

    st.markdown("### 5. Daily Environmental Summary")

    col1, col2 = st.columns(2)

    with col1:
        display_metric(
            "Expected Maximum Temperature",
            report["max_temp"],
            " °C"
        )

    with col2:
        display_metric(
            "Expected Minimum Temperature",
            report["min_temp"],
            " °C"
        )

    # --------------------------------------------------------
    # GENERAL SKIN CARE
    # --------------------------------------------------------

    st.divider()

    st.markdown("### 6. General Skin Protection Tips")

    tips = [
        "Use broad-spectrum SPF 30 or higher sunscreen when appropriate.",
        "Drink enough water throughout the day.",
        "Use a gentle cleanser suitable for your skin.",
        "Apply moisturizer when your skin feels dry.",
        "Avoid harsh scrubbing and excessive washing.",
        "Wear protective clothing during strong sun exposure.",
        "Avoid prolonged overheating and excessive sweating.",
        "Seek medical advice for persistent irritation or unusual skin changes."
    ]

    for tip in tips:
        st.markdown(f"- {tip}")

    # --------------------------------------------------------
    # DATA SOURCE
    # --------------------------------------------------------

    st.divider()

    st.caption(
        f"Weather data retrieved: {report['retrieved_at']}"
    )

    st.caption(
        "Weather and air-quality data: Open-Meteo | "
        "https://open-meteo.com/"
    )


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "🌤️ Weather & Skin Health",
    "Understand how temperature, humidity, UV exposure and "
    "air quality may influence everyday skin care."
)

st.info(
    "This page provides environmental skin-care guidance. "
    "Weather information cannot diagnose a skin disease, "
    "confirm a skin condition, or determine the cause of "
    "an individual's symptoms."
)


# ============================================================
# LOCATION SEARCH
# ============================================================

st.markdown("### 1. Select Your Location")

with st.form("weather_location_form"):

    city = st.text_input(
        "Enter city name",
        placeholder="Example: Pune, Mumbai, Delhi",
        max_chars=100
    )

    submitted = st.form_submit_button(
        "🌍 Get Weather & Skin Report",
        use_container_width=True
    )


# ============================================================
# FETCH WEATHER REPORT
# ============================================================

if submitted:

    city = city.strip()

    if not city:

        st.warning("Please enter a city name.")

    else:

        try:

            with st.spinner(
                "Fetching live weather and environmental information..."
            ):

                report = build_weather_report(city)

                # Preserve report across Streamlit reruns.
                st.session_state["weather_report"] = report
                st.session_state["weather_city"] = city

        except requests.exceptions.Timeout:

            st.error(
                "The weather service took too long to respond. "
                "Please try again."
            )

            st.session_state.pop("weather_report", None)

        except requests.exceptions.RequestException:

            st.error(
                "Could not connect to the weather service. "
                "Check your internet connection and try again."
            )

            st.session_state.pop("weather_report", None)

        except ValueError as error:

            st.error(str(error))

            st.session_state.pop("weather_report", None)

        except (KeyError, TypeError, IndexError):

            st.error(
                "The weather service returned incomplete or "
                "unexpected information. Please try again later."
            )

            st.session_state.pop("weather_report", None)

        except Exception:

            st.error(
                "An unexpected error occurred while generating "
                "the weather report."
            )

            st.session_state.pop("weather_report", None)


# ============================================================
# DISPLAY SAVED REPORT
# ============================================================

saved_report = st.session_state.get("weather_report")

if isinstance(saved_report, dict):

    st.markdown(
        f"## Weather Report: {saved_report['location_name']}"
    )

    display_weather_report(saved_report)

    if st.button(
        "Clear Weather Report",
        use_container_width=False
    ):

        st.session_state.pop("weather_report", None)
        st.session_state.pop("weather_city", None)
        st.rerun()


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

st.divider()

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
