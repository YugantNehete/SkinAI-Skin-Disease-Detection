
import streamlit as st
import requests
import numpy as np
import sys
import uuid
import re
import math

from PIL import Image
from io import BytesIO
from pathlib import Path
from datetime import date, datetime, timezone


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Skin Analysis | SkinAI",
    page_icon="🔬",
    layout="wide"
)


# ============================================================
# SHARED DESIGN SYSTEM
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
# BACKEND CONFIGURATION
# ============================================================

BACKEND_URL = "http://127.0.0.1:8001"

MAX_IMAGE_SIZE_MB = 10
MIN_IMAGE_WIDTH = 256
MIN_IMAGE_HEIGHT = 256

ORIGINAL_IMAGE_DIR = (
    PROJECT_ROOT / "data" / "uploads" / "xai_original"
)


# ============================================================
# WEATHER API CONFIGURATION
# ============================================================

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


# ============================================================
# SAFE HELPERS
# ============================================================

def safe_float(value):

    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    except (TypeError, ValueError, OverflowError):
        return None


def safe_text(value, fallback="Not available"):

    if value is None:
        return fallback

    text = str(value).strip()

    return text if text else fallback


def safe_response_json(response):

    try:
        data = response.json()
        return data if isinstance(data, dict) else {}

    except (ValueError, TypeError):
        return {}


# ============================================================
# MEDICAL INFORMATION MODULE
# ============================================================

try:
    from app.chatbot.chatbot import get_medical_information

    MEDICAL_MODULE_AVAILABLE = True
    MEDICAL_IMPORT_ERROR = None

except Exception as error:
    MEDICAL_MODULE_AVAILABLE = False
    MEDICAL_IMPORT_ERROR = str(error)


def display_medical_information(prediction):

    st.markdown("---")
    st.markdown("### 11. Medical Information & Recommendations")

    if not MEDICAL_MODULE_AVAILABLE:
        st.error("Medical information module could not be loaded.")
        st.caption(f"Import error: {MEDICAL_IMPORT_ERROR}")
        return

    try:
        information = get_medical_information(str(prediction))

        if not isinstance(information, dict):
            st.warning("Medical information is currently unavailable.")
            return

        st.info(
            "The following information is educational and based on "
            "the AI-predicted category. It is not a confirmed diagnosis."
        )

        st.markdown(f"### 🩺 {prediction}")

        sections = [
            ("📖 Condition Overview", "description"),
            ("🔍 Symptoms and Appearance", "symptoms"),
            ("🧬 Possible Causes", "causes"),
            ("🌿 Care and Prevention", "care"),
        ]

        for heading, key in sections:
            with st.container(border=True):
                st.markdown(f"#### {heading}")
                st.write(
                    safe_text(
                        information.get(key),
                        "Information is not available."
                    )
                )

        with st.container(border=True):
            st.markdown("#### ⚠️ Warning Signs")
            st.warning(
                safe_text(
                    information.get("warning"),
                    "Consult a qualified healthcare professional."
                )
            )

        with st.container(border=True):
            st.markdown("#### 👨‍⚕️ Medical Recommendations")
            st.write(
                safe_text(
                    information.get("doctor"),
                    "Consult a qualified healthcare professional."
                )
            )

        st.markdown(
            """
            **Important:** Do not start medication, remove a lesion,
            or delay medical care based only on an AI prediction.

            A qualified dermatologist should evaluate suspicious,
            changing, bleeding, painful, or non-healing lesions.
            """
        )

    except Exception as error:
        st.error(f"Unable to display medical information: {error}")


# ============================================================
# WEATHER: LOCATION SEARCH
# ============================================================

def get_weather_location(city):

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

    locations = response.json().get("results", [])

    if not locations:
        return None

    return locations[0]


# ============================================================
# WEATHER: CURRENT CONDITIONS
# ============================================================

def get_live_weather(latitude, longitude):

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
        timeout=20
    )

    response.raise_for_status()
    return response.json()


# ============================================================
# AIR QUALITY
# ============================================================

def get_live_air_quality(latitude, longitude):

    response = requests.get(
        AIR_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "us_aqi,pm2_5,pm10",
            "timezone": "auto",
            "forecast_days": 1
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()


# ============================================================
# WEATHER DESCRIPTION
# ============================================================

def get_weather_description(code):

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
        99: "Severe thunderstorm with hail"
    }

    try:
        return descriptions.get(
            int(code),
            "Weather information unavailable"
        )

    except (TypeError, ValueError):
        return "Weather information unavailable"


# ============================================================
# TIMEZONE-SAFE DATETIME CONVERSION
# ============================================================

def parse_datetime(value):

    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (TypeError, ValueError, OverflowError):
        return None


# ============================================================
# AIR QUALITY: NEAREST HOURLY READING
# ============================================================

def get_nearest_air_quality_value(
    air_data,
    key,
    weather_time
):

    if not isinstance(air_data, dict):
        return None

    hourly = air_data.get("hourly", {})

    if not isinstance(hourly, dict):
        return None

    times = hourly.get("time", [])
    values = hourly.get(key, [])

    if not isinstance(times, list) or not isinstance(values, list):
        return None

    if not times or not values or not weather_time:
        return None

    target = parse_datetime(weather_time)

    if target is None:
        return None

    valid_values = []

    for time_value, value in zip(times, values):

        numeric_value = safe_float(value)
        reading_time = parse_datetime(time_value)

        if numeric_value is None or reading_time is None:
            continue

        difference = abs(
            (reading_time - target).total_seconds()
        )

        valid_values.append((difference, numeric_value))

    if not valid_values:
        return None

    return min(valid_values, key=lambda item: item[0])[1]


# ============================================================
# AIR QUALITY DESCRIPTION
# ============================================================

def get_aqi_description(aqi):

    aqi = safe_float(aqi)

    if aqi is None:
        return (
            "Unavailable",
            "Air quality information is unavailable."
        )

    if aqi <= 50:
        return "Good", "Air quality is generally satisfactory."

    if aqi <= 100:
        return (
            "Moderate",
            "Sensitive individuals may experience some effects."
        )

    if aqi <= 150:
        return (
            "Unhealthy for sensitive groups",
            "Sensitive individuals should reduce prolonged outdoor exposure."
        )

    if aqi <= 200:
        return (
            "Unhealthy",
            "Consider reducing prolonged outdoor exposure."
        )

    if aqi <= 300:
        return (
            "Very unhealthy",
            "Avoid prolonged outdoor exposure where possible."
        )

    return (
        "Hazardous",
        "Avoid outdoor exposure where possible."
    )


# ============================================================
# ENVIRONMENTAL SKIN-CARE RECOMMENDATIONS
# ============================================================

def generate_environmental_recommendations(
    temperature,
    humidity,
    uv_index,
    aqi,
    pm25
):

    temperature = safe_float(temperature)
    humidity = safe_float(humidity)
    uv_index = safe_float(uv_index)
    aqi = safe_float(aqi)
    pm25 = safe_float(pm25)

    recommendations = []

    if uv_index is not None:

        if uv_index >= 8:
            recommendations.append(
                "Very high UV exposure: use broad-spectrum SPF 30+ "
                "sunscreen, protective clothing and shade."
            )

        elif uv_index >= 6:
            recommendations.append(
                "High UV exposure: apply broad-spectrum SPF 30+ "
                "sunscreen and limit direct midday sunlight."
            )

        elif uv_index >= 3:
            recommendations.append(
                "Moderate UV exposure: consider sunscreen and "
                "sun protection when outdoors."
            )

    if humidity is not None:

        if humidity < 35:
            recommendations.append(
                "Low humidity: use a gentle moisturizer to help "
                "reduce skin dryness."
            )

        elif humidity > 75:
            recommendations.append(
                "High humidity: cleanse gently after sweating and "
                "avoid heavy products if they irritate your skin."
            )

    if temperature is not None:

        if temperature >= 35:
            recommendations.append(
                "High temperature: stay hydrated, avoid excessive "
                "heat exposure and cleanse gently after sweating."
            )

        elif temperature <= 10:
            recommendations.append(
                "Cold conditions: use moisturizer and avoid "
                "excessively hot showers."
            )

    if aqi is not None and aqi > 100:
        recommendations.append(
            "Elevated air pollution: reduce prolonged outdoor "
            "exposure if possible and cleanse gently after returning."
        )

    if pm25 is not None and pm25 > 35:
        recommendations.append(
            "Elevated PM2.5: consider limiting outdoor exposure "
            "during periods of poor air quality."
        )

    if not recommendations:
        recommendations.append(
            "No major environmental warning was identified from "
            "the available readings. Continue your regular skin-care routine."
        )

    return recommendations


# ============================================================
# COMPLETE ENVIRONMENTAL ANALYSIS DISPLAY
# ============================================================

def display_environmental_analysis(city):

    st.markdown("---")
    st.markdown("### 12. Environmental Skin Health Analysis")

    st.info(
        "SkinAI uses current environmental readings to provide "
        "additional skin-care guidance. Weather conditions do not "
        "confirm, diagnose or explain the cause of a skin disease."
    )

    try:

        with st.spinner(
            f"Retrieving environmental information for {city}..."
        ):

            location = get_weather_location(city)

            if not location:
                st.warning(
                    f"Could not find the city '{city}'. "
                    "Check the spelling or try another city."
                )
                return

            latitude = safe_float(location.get("latitude"))
            longitude = safe_float(location.get("longitude"))

            if latitude is None or longitude is None:
                st.warning(
                    "The location service did not return valid coordinates."
                )
                return

            weather_data = get_live_weather(latitude, longitude)

        if not isinstance(weather_data, dict):
            st.warning("Weather service returned an invalid response.")
            return

        current = weather_data.get("current", {})
        daily = weather_data.get("daily", {})

        if not isinstance(current, dict) or not current:
            st.warning("Current weather information is unavailable.")
            return

        if not isinstance(daily, dict):
            daily = {}

        temperature = safe_float(current.get("temperature_2m"))
        humidity = safe_float(current.get("relative_humidity_2m"))
        apparent_temperature = safe_float(current.get("apparent_temperature"))
        precipitation = safe_float(current.get("precipitation"))
        wind_speed = safe_float(current.get("wind_speed_10m"))

        weather_code = current.get("weather_code")
        weather_time = current.get("time")

        uv_values = daily.get("uv_index_max", [])
        max_values = daily.get("temperature_2m_max", [])
        min_values = daily.get("temperature_2m_min", [])

        uv_index = safe_float(uv_values[0]) if isinstance(uv_values, list) and uv_values else None
        max_temp = safe_float(max_values[0]) if isinstance(max_values, list) and max_values else None
        min_temp = safe_float(min_values[0]) if isinstance(min_values, list) and min_values else None

        # AIR QUALITY

        air_data = {}

        try:
            air_data = get_live_air_quality(latitude, longitude)

        except requests.exceptions.RequestException:
            st.warning(
                "Air-quality service is temporarily unavailable. "
                "Weather information is still displayed."
            )

        aqi = get_nearest_air_quality_value(
            air_data, "us_aqi", weather_time
        )

        pm25 = get_nearest_air_quality_value(
            air_data, "pm2_5", weather_time
        )

        pm10 = get_nearest_air_quality_value(
            air_data, "pm10", weather_time
        )

        aqi_label, aqi_explanation = get_aqi_description(aqi)

        # LOCATION

        st.markdown("#### 📍 Environmental Conditions")

        st.write(
            f"**Location:** {location.get('name', city)}, "
            f"{location.get('country', '')}"
        )

        weather_description = get_weather_description(weather_code)

        st.write(f"**Weather:** {weather_description}")

        st.caption(
            f"Weather reading time: {weather_time or 'Unavailable'}"
        )

        # WEATHER METRICS

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "🌡️ Temperature",
            f"{temperature} °C" if temperature is not None else "N/A"
        )

        col2.metric(
            "💧 Humidity",
            f"{humidity}%" if humidity is not None else "N/A"
        )

        col3.metric(
            "☀️ UV Index",
            f"{uv_index}" if uv_index is not None else "N/A"
        )

        col4.metric("🌫️ Air Quality", aqi_label)

        # ADDITIONAL INFORMATION

        with st.expander("View additional environmental readings"):

            extra1, extra2, extra3 = st.columns(3)

            extra1.metric(
                "Feels Like",
                f"{apparent_temperature} °C"
                if apparent_temperature is not None else "N/A"
            )

            extra2.metric(
                "Wind Speed",
                f"{wind_speed} km/h"
                if wind_speed is not None else "N/A"
            )

            extra3.metric(
                "Precipitation",
                f"{precipitation} mm"
                if precipitation is not None else "N/A"
            )

            st.write(
                f"**Today's maximum temperature:** "
                f"{max_temp if max_temp is not None else 'N/A'} °C"
            )

            st.write(
                f"**Today's minimum temperature:** "
                f"{min_temp if min_temp is not None else 'N/A'} °C"
            )

            st.write(
                f"**US AQI:** {aqi if aqi is not None else 'Unavailable'}"
            )

            st.write(
                f"**PM2.5:** {pm25 if pm25 is not None else 'Unavailable'}"
            )

            st.write(
                f"**PM10:** {pm10 if pm10 is not None else 'Unavailable'}"
            )

            st.caption(aqi_explanation)

        # RECOMMENDATIONS

        st.markdown("#### 🌿 Environmental Skin-Care Recommendations")

        recommendations = generate_environmental_recommendations(
            temperature,
            humidity,
            uv_index,
            aqi,
            pm25
        )

        for recommendation in recommendations:
            st.success(recommendation)

        st.caption(
            "Source: Open-Meteo weather, geocoding and air-quality "
            "services. Readings are environmental estimates and may "
            "not represent conditions at the patient's exact location."
        )

        st.session_state["last_environmental_analysis"] = {
            "city": location.get("name", city),
            "country": location.get("country", ""),
            "temperature": temperature,
            "humidity": humidity,
            "uv_index": uv_index,
            "aqi": aqi,
            "pm25": pm25,
            "pm10": pm10,
            "weather_description": weather_description,
            "recommendations": recommendations
        }

    except requests.exceptions.Timeout:
        st.warning(
            "The weather service took too long to respond. "
            "Please try again later."
        )

    except requests.exceptions.RequestException as error:
        st.warning(
            f"Unable to retrieve environmental information: {error}"
        )

    except Exception as error:
        st.warning(
            f"Environmental analysis could not be completed: {error}"
        )


# ============================================================
# IMAGE QUALITY CHECKER
# ============================================================

def check_image_quality(image_bytes):

    if not isinstance(image_bytes, (bytes, bytearray)) or not image_bytes:
        return {
            "valid": False,
            "warnings": [],
            "errors": ["The selected image is empty or invalid."],
            "width": 0,
            "height": 0,
            "format": "Unknown",
            "size_mb": 0.0,
            "brightness": None,
            "sharpness_score": None
        }

    result = {
        "valid": True,
        "warnings": [],
        "errors": [],
        "width": 0,
        "height": 0,
        "format": "Unknown",
        "size_mb": len(image_bytes) / (1024 * 1024),
        "brightness": None,
        "sharpness_score": None
    }

    if result["size_mb"] > MAX_IMAGE_SIZE_MB:
        result["valid"] = False
        result["errors"].append(
            f"Image exceeds the {MAX_IMAGE_SIZE_MB} MB limit."
        )
        return result

    try:

        with Image.open(BytesIO(image_bytes)) as img:
            result["format"] = img.format or "Unknown"
            result["width"], result["height"] = img.size
            img.verify()

        if result["format"] not in ("JPEG", "PNG"):
            result["valid"] = False
            result["errors"].append(
                "Unsupported format. Please upload JPG or PNG."
            )
            return result

        if (
            result["width"] < MIN_IMAGE_WIDTH
            or result["height"] < MIN_IMAGE_HEIGHT
        ):
            result["valid"] = False
            result["errors"].append(
                f"Minimum resolution is {MIN_IMAGE_WIDTH} x "
                f"{MIN_IMAGE_HEIGHT} pixels."
            )
            return result

        with Image.open(BytesIO(image_bytes)) as img:
            grayscale = img.convert("L")
            grayscale.thumbnail((800, 800))

            pixels = np.asarray(grayscale, dtype=np.float32)

        if pixels.size == 0:
            result["valid"] = False
            result["errors"].append(
                "The selected image contains no readable pixel data."
            )
            return result

        result["brightness"] = float(np.mean(pixels))

        if result["brightness"] < 35:
            result["warnings"].append(
                "Image appears very dark. Try better lighting."
            )

        elif result["brightness"] > 220:
            result["warnings"].append(
                "Image appears very bright. Avoid glare or direct flash."
            )

        if pixels.shape[0] >= 3 and pixels.shape[1] >= 3:

            laplacian = (
                -4 * pixels[1:-1, 1:-1]
                + pixels[:-2, 1:-1]
                + pixels[2:, 1:-1]
                + pixels[1:-1, :-2]
                + pixels[1:-1, 2:]
            )

            result["sharpness_score"] = float(np.var(laplacian))

            if result["sharpness_score"] < 80:
                result["warnings"].append(
                    "Image may be blurry. Hold the camera steady "
                    "and retake it."
                )

    except Exception as error:
        result["valid"] = False
        result["errors"].append(
            f"Unable to read image: {error}"
        )

    return result


# ============================================================
# SAVE ORIGINAL IMAGE FOR XAI
# ============================================================

def save_original_image(image_bytes, filename, analysis_id):

    try:

        ORIGINAL_IMAGE_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        safe_name = re.sub(
            r"[^A-Za-z0-9_-]",
            "_",
            Path(filename).stem
        )

        extension = Path(filename).suffix.lower()

        if extension not in (".jpg", ".jpeg", ".png"):
            extension = ".jpg"

        analysis_name = re.sub(
            r"[^A-Za-z0-9_-]",
            "_",
            str(analysis_id)
        )

        unique_id = uuid.uuid4().hex[:8]

        saved_filename = (
            f"analysis_{analysis_name}_{safe_name}_{unique_id}"
            f"{extension}"
        )

        saved_path = ORIGINAL_IMAGE_DIR / saved_filename
        saved_path.write_bytes(image_bytes)

        return saved_path

    except Exception as error:
        st.warning(
            f"Could not save original image for XAI: {error}"
        )
        return None


# ============================================================
# FILE PATH RESOLVER
# ============================================================

def resolve_project_file(file_path):

    if not file_path:
        return None

    try:

        path = Path(str(file_path).replace("\\", "/"))

        if path.is_absolute():
            return path if path.is_file() else None

        resolved = PROJECT_ROOT / path

        if resolved.is_file():
            return resolved

    except (OSError, ValueError, TypeError):
        pass

    return None


# ============================================================
# IMAGE DISPLAY
# ============================================================

def prepare_display_image(image_path, size=(500, 400)):

    with Image.open(image_path) as source:

        image = source.convert("RGB")

        image.thumbnail(
            size,
            Image.Resampling.LANCZOS
        )

        canvas = Image.new(
            "RGB",
            size,
            (245, 247, 250)
        )

        x = (size[0] - image.width) // 2
        y = (size[1] - image.height) // 2

        canvas.paste(image, (x, y))

    return canvas


# ============================================================
# PREDICTION SCORE DISPLAY
# ============================================================

def display_prediction_scores(all_predictions):

    if not isinstance(all_predictions, list) or not all_predictions:
        st.info("Prediction score details are not available.")
        return

    scores = []

    for item in all_predictions:

        if not isinstance(item, dict):
            continue

        name = (
            item.get("class")
            or item.get("prediction")
            or item.get("disease")
            or item.get("label")
            or item.get("name")
            or "Unknown"
        )

        raw_score = item.get("confidence")

        if raw_score is None:
            raw_score = item.get("probability")

        if raw_score is None:
            raw_score = item.get("score")

        score = safe_float(raw_score)

        if score is None:
            continue

        scores.append({
            "name": str(name),
            "score": score
        })

    if not scores:
        st.info("No valid prediction scores were returned.")
        return

    total = sum(item["score"] for item in scores)

    all_nonnegative = all(item["score"] >= 0 for item in scores)

    percentage_distribution = (
        all_nonnegative and 95 <= total <= 105
    )

    fractional_distribution = (
        all_nonnegative and 0.95 <= total <= 1.05
    )

    if percentage_distribution:
        st.caption(
            "The returned class scores form an approximately "
            "normalized percentage distribution."
        )

    elif fractional_distribution:
        st.caption(
            "The returned class scores form an approximately "
            "normalized distribution. Values are converted to "
            "percentages for display."
        )

    else:
        st.warning(
            "The returned class scores do not add up to approximately "
            "100% or 1.0. They are displayed as API-reported values and "
            "are not presented as a normalized percentage distribution."
        )

    for item in scores:

        score = item["score"]

        if percentage_distribution:
            display_score = score

        elif fractional_distribution:
            display_score = score * 100

        else:
            st.markdown(
                f"**{item['name']} — {score:.4f}**"
            )
            continue

        st.markdown(
            f"**{item['name']} — {display_score:.2f}%**"
        )

        st.progress(
            min(max(display_score / 100, 0.0), 1.0)
        )


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "🔬 Skin Image Analysis",
    "Upload a skin image and analyze it using the trained "
    "SkinAI Vision Transformer model."
)


# ============================================================
# 1. PATIENT INFORMATION
# ============================================================

st.markdown("### 1. Patient Information")

with st.container(border=True):

    default_patient_id = st.session_state.get(
        "last_patient_id", 10
    )

    try:
        default_patient_id = max(1, int(default_patient_id))
    except (TypeError, ValueError, OverflowError):
        default_patient_id = 10

    patient_id = st.number_input(
        "Patient ID",
        min_value=1,
        value=default_patient_id,
        step=1,
        key="analysis_patient_id"
    )

    st.caption(
        "Enter the ID of an already registered patient."
    )


# ============================================================
# 2. PATIENT SYMPTOM HISTORY
# ============================================================

st.markdown("### 2. Patient Symptom History")

with st.container(border=True):

    st.markdown("#### When did you first notice the skin problem?")

    onset_known = st.checkbox(
        "I know the approximate date",
        key="symptom_onset_known"
    )

    symptom_onset_date = None

    if onset_known:

        symptom_onset_date = st.date_input(
            "First noticed date",
            value=date.today(),
            max_value=date.today(),
            key="symptom_onset_date"
        )

    st.markdown(
        "#### Which city or region were you living in during that period?"
    )

    symptom_region = st.text_input(
        "City or region during symptom onset",
        placeholder="Example: Mumbai, Maharashtra",
        key="symptom_region"
    )

    st.markdown("#### How long have you experienced the symptoms?")

    symptom_duration = st.selectbox(
        "Duration of symptoms",
        options=[
            "Not specified",
            "Less than 1 week",
            "1–4 weeks",
            "1–3 months",
            "3–6 months",
            "6–12 months",
            "More than 1 year"
        ],
        key="symptom_duration"
    )

    st.caption(
        "These questions are optional. Historical symptom location "
        "is separate from the current weather city."
    )


# ============================================================
# 3. ENVIRONMENTAL LOCATION
# ============================================================

st.markdown("### 3. Environmental Location")

with st.container(border=True):

    weather_city = st.text_input(
        "Patient's current city",
        placeholder="Enter city, for example Pune",
        help=(
            "Used to retrieve current weather and "
            "air-quality information."
        ),
        key="analysis_weather_city"
    )

    st.caption(
        "Optional: enter the patient's current city to include "
        "environmental conditions in the skin analysis."
    )


# ============================================================
# 4. IMAGE UPLOAD OR CAMERA CAPTURE
# ============================================================

st.markdown("### 4. Upload or Capture Skin Image")

if "skinai_camera_open" not in st.session_state:
    st.session_state["skinai_camera_open"] = False

if "skinai_captured_image" not in st.session_state:
    st.session_state["skinai_captured_image"] = None

if "skinai_camera_generation" not in st.session_state:
    st.session_state["skinai_camera_generation"] = 0


with st.container(border=True):

    upload_col, camera_col = st.columns(2, gap="large")

    with upload_col:

        st.markdown("#### 📁 Upload Image")

        uploaded_file = st.file_uploader(
            "Choose a skin image",
            type=["jpg", "jpeg", "png"],
            help="Upload a clear JPG, JPEG or PNG skin image.",
            key="analysis_image_upload"
        )

    with camera_col:

        st.markdown("#### 📷 Use Camera")

        if not st.session_state["skinai_camera_open"]:

            st.caption(
                "Camera is currently closed. "
                "Click below when you want to take a photo."
            )

            if st.button(
                "📷 Open Camera",
                use_container_width=True,
                key="open_skinai_camera"
            ):

                st.session_state["skinai_captured_image"] = None
                st.session_state["skinai_camera_generation"] += 1
                st.session_state["skinai_camera_open"] = True

                st.rerun()

        else:

            st.caption(
                "Position the skin area and click Take Photo."
            )

            camera_key = (
                f"analysis_camera_input_"
                f"{st.session_state['skinai_camera_generation']}"
            )

            camera_file = st.camera_input(
                "Take Photo",
                key=camera_key
            )

            if camera_file is not None:
                st.session_state["skinai_captured_image"] = camera_file

            if st.button(
                "✖ Close Camera",
                use_container_width=True,
                key="close_skinai_camera"
            ):

                st.session_state["skinai_camera_open"] = False
                st.session_state["skinai_captured_image"] = None
                st.session_state["skinai_camera_generation"] += 1

                st.rerun()

    captured_image = st.session_state.get("skinai_captured_image")

    if captured_image is not None:

        selected_image = captured_image
        image_source = "Camera Capture"

        if uploaded_file is not None:
            st.info(
                "Both images are available. "
                "The camera-captured image will be used."
            )

    elif uploaded_file is not None:

        selected_image = uploaded_file
        image_source = "Uploaded Image"

    else:

        selected_image = None
        image_source = None

    if selected_image is not None:
        st.success(f"Selected image source: {image_source}")


# ============================================================
# 5. IMAGE PREVIEW AND QUALITY REPORT
# ============================================================

quality_result = None
quality_acknowledged = False

if selected_image is not None:

    image_bytes = selected_image.getvalue()

    quality_result = check_image_quality(image_bytes)

    st.markdown("### 5. Image Preview")

    try:

        image = Image.open(BytesIO(image_bytes)).convert("RGB")

        preview_col1, preview_col2, preview_col3 = st.columns([1, 2, 1])

        with preview_col2:
            st.image(
                image,
                caption=image_source,
                width=500
            )

        st.markdown("### Image Quality Check")

        if quality_result["valid"]:

            st.success("Basic image checks passed.")

            q1, q2, q3 = st.columns(3)

            q1.metric(
                "Resolution",
                f'{quality_result["width"]} x {quality_result["height"]}'
            )

            q2.metric(
                "File Size",
                f'{quality_result["size_mb"]:.2f} MB'
            )

            q3.metric("Format", quality_result["format"])

        else:

            st.error("This image cannot be submitted for analysis.")

            for error in quality_result["errors"]:
                st.error(error)

        if quality_result["valid"] and quality_result["warnings"]:

            st.warning("Image quality warnings detected.")

            for warning in quality_result["warnings"]:
                st.warning(warning)

            st.info(
                "Retaking the image is recommended. "
                "Try better lighting, hold the camera steady "
                "and keep the skin area in focus."
            )

            quality_acknowledged = st.checkbox(
                "I understand the image quality warnings "
                "and want to continue.",
                key="analysis_quality_acknowledged"
            )

        elif quality_result["valid"]:

            st.success(
                "No major brightness or blur warning was detected."
            )

    except Exception as error:

        st.error(f"Unable to display the selected image: {error}")

        quality_result = {
            "valid": False,
            "warnings": [],
            "errors": [str(error)]
        }

    st.caption(
        "Brightness and blur checks are technical estimates only. "
        "They do not determine whether an image is medically suitable."
    )


# ============================================================
# 6. RUN ANALYSIS
# ============================================================

st.markdown("### 6. Run Analysis")

analyze_button = st.button(
    "🔬 Analyze Image",
    type="primary",
    use_container_width=True,
    key="analyze_image_button"
)


# ============================================================
# ANALYSIS PROCESS
# ============================================================

if analyze_button:

    if selected_image is None:

        st.warning(
            "Please upload a skin image or capture a photo first."
        )

    else:

        try:

            image_bytes = selected_image.getvalue()

            quality_result = check_image_quality(image_bytes)

            if not quality_result["valid"]:

                for error in quality_result["errors"]:
                    st.error(error)

                st.stop()

            if (
                quality_result["warnings"]
                and not quality_acknowledged
            ):

                st.warning(
                    "Please acknowledge the image quality warnings "
                    "or upload a clearer image before continuing."
                )

                st.stop()

            st.session_state.pop(
                "last_environmental_analysis",
                None
            )

            st.session_state.pop(
                "last_analysis",
                None
            )

            original_filename = getattr(
                selected_image,
                "name",
                None
            ) or "skin_image.jpg"

            original_content_type = getattr(
                selected_image,
                "type",
                None
            ) or "image/jpeg"

            files = {
                "file": (
                    original_filename,
                    BytesIO(image_bytes),
                    original_content_type
                )
            }

            data = {
                "patient_id": str(int(patient_id)),

                "symptom_onset_date": (
                    symptom_onset_date.isoformat()
                    if symptom_onset_date is not None
                    else ""
                ),

                "symptom_region": symptom_region.strip(),

                "symptom_duration": (
                    symptom_duration
                    if symptom_duration != "Not specified"
                    else ""
                )
            }

            with st.spinner("Analyzing image using SkinAI..."):

                response = requests.post(
                    f"{BACKEND_URL}/upload-image",
                    files=files,
                    data=data,
                    timeout=120
                )

            # SUCCESS

            if response.status_code == 200:

                result = safe_response_json(response)

                if not result:
                    st.error(
                        "The backend returned an invalid or empty JSON response."
                    )
                    st.stop()

                analysis_id = result.get(
                    "analysis_id",
                    uuid.uuid4().hex[:8]
                )

                saved_original = save_original_image(
                    image_bytes,
                    original_filename,
                    analysis_id
                )

                if saved_original:

                    relative_original = saved_original.relative_to(
                        PROJECT_ROOT
                    ).as_posix()

                    result["original_image_path"] = relative_original

                    if not result.get("image_path"):
                        result["image_path"] = relative_original

                st.session_state["last_analysis"] = result
                st.session_state["last_patient_id"] = int(patient_id)

                st.success("Image analysis completed successfully.")

                # 7. SAVED PATIENT SYMPTOM HISTORY

                st.markdown("### 7. Patient Symptom History")

                saved_symptoms = result.get("symptom_history", {})

                if not isinstance(saved_symptoms, dict):
                    saved_symptoms = {}

                with st.container(border=True):

                    st.write(
                        "**First noticed:**",
                        safe_text(
                            saved_symptoms.get("symptom_onset_date")
                        )
                    )

                    st.write(
                        "**Historical location:**",
                        safe_text(
                            saved_symptoms.get("symptom_region")
                        )
                    )

                    st.write(
                        "**Symptom duration:**",
                        safe_text(
                            saved_symptoms.get("symptom_duration")
                        )
                    )

                # 8. ANALYSIS RESULT

                st.markdown("### 8. Analysis Result")

                prediction = safe_text(
                    result.get("prediction"),
                    "N/A"
                )

                confidence = safe_float(result.get("confidence"))

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Patient ID",
                    result.get("patient_id", int(patient_id))
                )

                col2.metric("Prediction", prediction)

                col3.metric(
                    "Confidence",
                    f"{confidence:.2f}%"
                    if confidence is not None and 0 <= confidence <= 100
                    else "N/A"
                )

                st.caption(
                    "This is an AI-generated prediction, not a confirmed "
                    "medical diagnosis. Confidence is the model's reported "
                    "score and does not represent diagnostic certainty."
                )

                # 9. PREDICTION SCORES

                st.markdown("### 9. Prediction Scores")

                with st.container(border=True):
                    display_prediction_scores(
                        result.get("all_predictions", [])
                    )

                # 10. EXPLAINABLE AI

                st.markdown("---")
                st.markdown("### 10. Explainable AI")

                st.info(
                    "Grad-CAM highlights image regions that contributed "
                    "to the model prediction. It is an explanation aid, "
                    "not proof of disease."
                )

                original_file = resolve_project_file(
                    result.get("original_image_path")
                    or result.get("image_path")
                )

                heatmap_file = resolve_project_file(
                    result.get("heatmap_path")
                )

                image_col, heatmap_col = st.columns(
                    2,
                    gap="large"
                )

                with image_col:

                    st.markdown("#### 🖼️ Original Skin Image")

                    if original_file:

                        try:

                            original_display = prepare_display_image(
                                original_file,
                                size=(500, 400)
                            )

                            st.image(
                                original_display,
                                caption="Original uploaded image",
                                width="stretch"
                            )

                        except Exception as error:
                            st.error(
                                f"Could not display original image: {error}"
                            )

                    else:
                        st.warning(
                            "Original image could not be located."
                        )

                with heatmap_col:

                    st.markdown("#### 🧠 Grad-CAM Heatmap")

                    if heatmap_file:

                        try:

                            heatmap_display = prepare_display_image(
                                heatmap_file,
                                size=(500, 400)
                            )

                            st.image(
                                heatmap_display,
                                caption="Grad-CAM explanation",
                                width="stretch"
                            )

                            st.success(
                                "Grad-CAM heatmap loaded successfully."
                            )

                        except Exception as error:
                            st.error(
                                f"Could not display heatmap: {error}"
                            )

                    else:

                        st.warning(
                            "Heatmap file could not be located."
                        )

                        if result.get("heatmap_path"):
                            st.caption(
                                f"Backend path: {result.get('heatmap_path')}"
                            )

                # 11. MEDICAL INFORMATION

                display_medical_information(prediction)

                # 12. ENVIRONMENTAL SKIN HEALTH

                if weather_city.strip():

                    display_environmental_analysis(
                        weather_city.strip()
                    )

                else:

                    st.markdown("---")

                    st.markdown(
                        "### 12. Environmental Skin Health Analysis"
                    )

                    st.info(
                        "Environmental analysis was skipped because "
                        "no city was entered."
                    )

            # ERROR HANDLING

            elif response.status_code == 404:

                st.error(
                    "Patient not found. "
                    "Please register the patient first."
                )

            elif response.status_code == 400:

                error_data = safe_response_json(response)

                st.error(
                    safe_text(
                        error_data.get("detail"),
                        "Invalid request."
                    )
                )

            else:

                st.error(
                    f"Analysis failed. Server returned "
                    f"{response.status_code}."
                )

                error_data = safe_response_json(response)

                if error_data:
                    st.json(error_data)
                else:
                    st.write(response.text[:2000])

        except requests.exceptions.ConnectionError:

            st.error(
                "Backend server is not running. "
                "Please start FastAPI on port 8001."
            )

        except requests.exceptions.Timeout:

            st.error(
                "The analysis took too long. Please try again."
            )

        except requests.exceptions.RequestException as error:

            st.error(
                f"Backend communication error: {error}"
            )

        except Exception as error:

            st.error(
                f"An error occurred: {error}"
            )


# ============================================================
# MEDICAL DISCLAIMER AND FOOTER
# ============================================================

medical_disclaimer()

footer()
