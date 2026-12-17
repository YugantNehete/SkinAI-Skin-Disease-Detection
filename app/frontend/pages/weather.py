
import streamlit as st
import requests
from datetime import datetime

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Weather & Skin Health | SkinAI",
    page_icon="🌤️",
    layout="wide"
)

apply_skinai_style()
sidebar_navigation()


# ============================================================
# API CONFIGURATION
# ============================================================

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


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
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Thunderstorm with heavy hail"
    }

    return descriptions.get(code, "Weather information unavailable")


# ============================================================
# LOCATION SEARCH
# ============================================================

def get_location(city):

    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        },
        timeout=15
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    return results[0]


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
            "daily": "uv_index_max,temperature_2m_max,temperature_2m_min",
            "forecast_days": 1,
            "timezone": "auto"
        },
        timeout=20
    )

    response.raise_for_status()

    return response.json()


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
        timeout=20
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# FIND CURRENT AIR QUALITY VALUE
# ============================================================

def get_nearest_hourly_value(data, variable, target_time):

    hourly = data.get("hourly", {})

    times = hourly.get("time", [])
    values = hourly.get(variable, [])

    if not times or not values:
        return None

    try:
        target = datetime.fromisoformat(
            target_time.replace("Z", "+00:00")
        )

        closest_index = min(
            range(len(times)),
            key=lambda i: abs(
                (
                    datetime.fromisoformat(
                        times[i].replace("Z", "+00:00")
                    ) - target
                ).total_seconds()
            )
        )

        value = values[closest_index]

        return float(value) if value is not None else None

    except (ValueError, TypeError, IndexError):
        return None


# ============================================================
# AQI DESCRIPTION
# ============================================================

def aqi_description(aqi):

    if aqi is None:
        return "Unavailable", "Air-quality information is unavailable."

    if aqi <= 50:
        return "Good", "Air quality is generally satisfactory."

    elif aqi <= 100:
        return "Moderate", "Sensitive individuals may notice effects."

    elif aqi <= 150:
        return "Unhealthy for sensitive groups", (
            "Sensitive individuals should consider reducing prolonged outdoor exposure."
        )

    elif aqi <= 200:
        return "Unhealthy", (
            "Consider limiting prolonged outdoor activities."
        )

    elif aqi <= 300:
        return "Very Unhealthy", (
            "Reduce outdoor exposure where possible."
        )

    else:
        return "Hazardous", (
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

    # UV guidance

    if uv_index is not None:

        if uv_index >= 11:
            recommendations.append(
                "☀️ **Extreme UV:** Seek shade, cover exposed skin "
                "and use broad-spectrum SPF 30+ sunscreen. "
                "Reapply as directed."
            )

        elif uv_index >= 8:
            recommendations.append(
                "☀️ **Very high UV:** Minimize midday sun exposure, "
                "wear protective clothing and use SPF 30+ sunscreen."
            )

        elif uv_index >= 6:
            recommendations.append(
                "🌞 **High UV:** Apply broad-spectrum SPF 30+ sunscreen "
                "and consider a hat and shade."
            )

        elif uv_index >= 3:
            recommendations.append(
                "🌤️ **Moderate UV:** Use sun protection when spending "
                "time outdoors."
            )

        else:
            recommendations.append(
                "🌥️ **Low UV:** UV exposure is lower, but sun protection "
                "may still be appropriate during prolonged outdoor activity."
            )

    # Humidity guidance

    if humidity < 35:

        recommendations.append(
            "💧 **Low humidity:** Dry air may increase skin dryness. "
            "Use a gentle moisturizer and avoid excessively hot showers."
        )

    elif humidity > 75:

        recommendations.append(
            "💦 **High humidity:** Sweat may accumulate. Cleanse gently "
            "after sweating and choose lightweight, non-comedogenic products."
        )

    else:

        recommendations.append(
            "💧 **Moderate humidity:** Maintain regular gentle cleansing "
            "and moisturizing."
        )

    # Temperature guidance

    if temperature >= 35:

        recommendations.append(
            "🌡️ **High temperature:** Stay hydrated, avoid overheating "
            "and rinse sweat from the skin gently."
        )

    elif temperature <= 10:

        recommendations.append(
            "❄️ **Cold conditions:** Protect exposed skin and use a "
            "moisturizer to help reduce dryness."
        )

    # Air quality guidance

    if aqi is not None and aqi > 100:

        recommendations.append(
            "🌫️ **Poor air quality:** Reduce prolonged outdoor exposure "
            "when possible. Gently cleanse exposed skin after returning indoors."
        )

    if pm25 is not None and pm25 > 35:

        recommendations.append(
            "⚠️ **Elevated PM2.5:** Fine particulate pollution is elevated. "
            "Follow local air-quality guidance and avoid unnecessary exposure."
        )

    if not recommendations:

        recommendations.append(
            "Maintain regular skin hygiene, moisturize when needed "
            "and use suitable sun protection."
        )

    return recommendations


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "🌤️ Weather & Skin Health",
    "Understand how temperature, humidity, UV exposure and air quality "
    "may influence everyday skin care."
)


st.info(
    "This page provides environmental skin-care guidance. "
    "Weather information cannot diagnose a skin disease or determine "
    "the cause of an individual skin condition."
)


# ============================================================
# LOCATION INPUT
# ============================================================

st.markdown("### 1. Select Your Location")

with st.form("weather_location_form"):

    city = st.text_input(
        "Enter city name",
        placeholder="Example: Pune, Mumbai, Delhi"
    )

    submitted = st.form_submit_button(
        "🌍 Get Weather & Skin Report",
        use_container_width=True
    )


# ============================================================
# FETCH AND DISPLAY WEATHER
# ============================================================

if submitted:

    if not city.strip():

        st.warning("Please enter a city name.")

    else:

        try:

            with st.spinner("Fetching live weather information..."):

                location = get_location(city.strip())

                if not location:
                    st.error("City not found. Please try another city.")
                    st.stop()

                latitude = location["latitude"]
                longitude = location["longitude"]

                weather_data = get_weather(
                    latitude,
                    longitude
                )

                air_data = None

                try:
                    air_data = get_air_quality(
                        latitude,
                        longitude
                    )

                except requests.exceptions.RequestException:
                    air_data = None

            # -----------------------------------------------
            # LOCATION DETAILS
            # -----------------------------------------------

            location_name = location.get("name", city)

            country = location.get("country", "")

            timezone = weather_data.get(
                "timezone",
                "Local time unavailable"
            )

            current = weather_data.get("current", {})
            daily = weather_data.get("daily", {})

            if not current:
                st.error("Weather service returned no current data.")
                st.stop()

            temperature = float(
                current.get("temperature_2m", 0)
            )

            humidity = float(
                current.get("relative_humidity_2m", 0)
            )

            feels_like = float(
                current.get("apparent_temperature", temperature)
            )

            wind_speed = float(
                current.get("wind_speed_10m", 0)
            )

            precipitation = float(
                current.get("precipitation", 0)
            )

            weather_code = int(
                current.get("weather_code", -1)
            )

            uv_values = daily.get("uv_index_max", [])

            uv_index = (
                float(uv_values[0])
                if uv_values and uv_values[0] is not None
                else None
            )

            current_time = current.get("time", "")

            # -----------------------------------------------
            # AIR QUALITY VALUES
            # -----------------------------------------------

            aqi = None
            pm25 = None
            pm10 = None

            if air_data:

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

            # -----------------------------------------------
            # LOCATION HEADER
            # -----------------------------------------------

            st.divider()

            st.markdown("### 2. Current Weather")

            st.markdown(
                f"**📍 {location_name}, {country}**"
            )

            st.caption(
                f"Local time: {current_time} | Time zone: {timezone}"
            )

            st.markdown(
                f"### {weather_description(weather_code)}"
            )

            # -----------------------------------------------
            # WEATHER METRICS
            # -----------------------------------------------

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "🌡️ Temperature",
                    f"{temperature:.1f} °C"
                )

            with col2:
                st.metric(
                    "💧 Humidity",
                    f"{humidity:.0f}%"
                )

            with col3:
                st.metric(
                    "🌡️ Feels Like",
                    f"{feels_like:.1f} °C"
                )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "☀️ Daily Maximum UV",
                    f"{uv_index:.1f}" if uv_index is not None else "N/A"
                )

            with col2:
                st.metric(
                    "💨 Wind Speed",
                    f"{wind_speed:.1f} km/h"
                )

            with col3:
                st.metric(
                    "🌧️ Precipitation",
                    f"{precipitation:.1f} mm"
                )

            # -----------------------------------------------
            # AIR QUALITY
            # -----------------------------------------------

            st.divider()

            st.markdown("### 3. Air Quality")

            col1, col2, col3 = st.columns(3)

            with col1:

                if aqi is not None:

                    aqi_label, aqi_info = aqi_description(aqi)

                    st.metric(
                        "Air Quality Index (US AQI)",
                        f"{aqi:.0f}"
                    )

                    st.caption(aqi_label)

                else:

                    st.metric(
                        "Air Quality Index",
                        "Unavailable"
                    )

            with col2:

                st.metric(
                    "PM2.5",
                    f"{pm25:.1f} µg/m³" if pm25 is not None else "N/A"
                )

            with col3:

                st.metric(
                    "PM10",
                    f"{pm10:.1f} µg/m³" if pm10 is not None else "N/A"
                )

            if aqi is not None:
                st.info(aqi_info)
            else:
                st.warning(
                    "Air-quality data is currently unavailable "
                    "for this location."
                )

            # -----------------------------------------------
            # SKIN HEALTH ANALYSIS
            # -----------------------------------------------

            st.divider()

            st.markdown("### 4. Environmental Skin Health Guidance")

            recommendations = generate_skin_recommendations(
                temperature,
                humidity,
                uv_index,
                aqi,
                pm25
            )

            for recommendation in recommendations:
                st.markdown(f"- {recommendation}")

            # -----------------------------------------------
            # WEATHER SUMMARY
            # -----------------------------------------------

            st.divider()

            st.markdown("### 5. Daily Environmental Summary")

            max_temp = daily.get("temperature_2m_max", [])
            min_temp = daily.get("temperature_2m_min", [])

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Expected Maximum Temperature",
                    f"{max_temp[0]:.1f} °C"
                    if max_temp and max_temp[0] is not None
                    else "N/A"
                )

            with col2:

                st.metric(
                    "Expected Minimum Temperature",
                    f"{min_temp[0]:.1f} °C"
                    if min_temp and min_temp[0] is not None
                    else "N/A"
                )

            # -----------------------------------------------
            # GENERAL SKIN CARE TIPS
            # -----------------------------------------------

            st.divider()

            st.markdown("### 6. General Skin Protection Tips")

            tips = [
                "Use broad-spectrum SPF 30 or higher sunscreen when appropriate.",
                "Drink enough water throughout the day.",
                "Use a gentle cleanser suitable for your skin.",
                "Apply moisturizer when your skin feels dry.",
                "Avoid harsh scrubbing and excessive washing.",
                "Wear protective clothing during strong sun exposure.",
                "Seek medical advice for persistent irritation or unusual skin changes."
            ]

            for tip in tips:
                st.markdown(f"- {tip}")

            # -----------------------------------------------
            # DATA SOURCE AND TIME
            # -----------------------------------------------

            st.divider()

            st.caption(
                f"Weather data retrieved: "
                f"{datetime.now().strftime('%d-%m-%Y %I:%M:%S %p')}"
            )

            st.caption(
                "Weather and air-quality data: "
                "Open-Meteo | "
                "https://open-meteo.com/"
            )

        except requests.exceptions.Timeout:

            st.error(
                "The weather service took too long to respond. "
                "Please try again."
            )

        except requests.exceptions.RequestException as error:

            st.error(
                f"Could not retrieve weather information: {error}"
            )

        except (ValueError, KeyError, TypeError, IndexError) as error:

            st.error(
                f"Unable to process the weather information: {error}"
            )

        except Exception as error:

            st.error(
                f"An unexpected error occurred: {error}"
            )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

st.divider()

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
