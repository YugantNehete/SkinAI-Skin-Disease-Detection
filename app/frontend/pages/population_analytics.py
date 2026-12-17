
import math
from datetime import datetime

import altair as alt
import pandas as pd
import requests
import streamlit as st

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    footer
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Population Health Analytics | SkinAI",
    page_icon="📊",
    layout="wide"
)

apply_skinai_style()
sidebar_navigation()

BACKEND_URL = "http://127.0.0.1:8001"


# ============================================================
# PAGE-SPECIFIC STYLING
# ============================================================

st.markdown(
    """
    <style>
    .population-section {
        padding-top: 12px;
        padding-bottom: 8px;
    }

    .population-caption {
        color: var(--text-color);
        opacity: 0.75;
        font-size: 0.88rem;
    }

    .population-disclaimer {
        border: 1px solid rgba(220, 160, 65, 0.55);
        border-left: 5px solid #D99B38;
        border-radius: 10px;
        padding: 18px;
        background: var(--secondary-background-color);
        color: var(--text-color);
    }

    .population-disclaimer p {
        color: var(--text-color) !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# SAFE DATA HELPERS
# ============================================================

def safe_text(value, default="Unknown"):
    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    result = str(value).strip()

    return result if result else default


def safe_number(value, default=0.0):
    if isinstance(value, bool):
        return default

    try:
        result = float(value)

        if not math.isfinite(result):
            return default

        return result

    except (TypeError, ValueError, OverflowError):
        return default


def safe_count(value, default=0):
    number = safe_number(value, default)

    if number < 0:
        return default

    return number


def safe_records(value):
    if not isinstance(value, list):
        return []

    return [
        item for item in value
        if isinstance(item, dict)
    ]


def safe_api_data(value):
    if not isinstance(value, dict):
        raise ValueError(
            "The analytics backend returned an invalid response."
        )

    if value.get("status") != "success":
        raise ValueError(
            "The backend returned an unsuccessful analytics response."
        )

    return value


# ============================================================
# DATA LOADING
# ============================================================

@st.cache_data(ttl=30)
def load_population_analytics(params):

    response = requests.get(
        f"{BACKEND_URL}/analytics/population",
        params=dict(params),
        timeout=30
    )

    response.raise_for_status()

    try:
        result = response.json()
    except ValueError as error:
        raise ValueError(
            "The analytics backend returned invalid JSON."
        ) from error

    return safe_api_data(result)


# ============================================================
# CSV EXPORT
# ============================================================

def download_analytics_csv(params):

    response = requests.get(
        f"{BACKEND_URL}/analytics/population/export",
        params=dict(params),
        timeout=30
    )

    response.raise_for_status()

    content_type = response.headers.get(
        "Content-Type",
        ""
    ).lower()

    content = response.content

    if not content:
        raise ValueError(
            "The backend returned an empty export."
        )

    if "text/csv" not in content_type:
        raise ValueError(
            "The backend did not return a CSV file. "
            "Please check the export endpoint."
        )

    return content


# ============================================================
# CHART DATA PREPARATION
# ============================================================

def prepare_chart_dataframe(
    records,
    category_column,
    value_column
):

    df = pd.DataFrame(safe_records(records))

    required = {
        category_column,
        value_column
    }

    if not required.issubset(df.columns):
        return pd.DataFrame()

    df = df[
        [category_column, value_column]
    ].copy()

    df[category_column] = df[category_column].apply(
        lambda value: safe_text(value, "")
    )

    df[value_column] = pd.to_numeric(
        df[value_column],
        errors="coerce"
    )

    df = df.dropna(
        subset=[category_column, value_column]
    )

    df = df[
        (df[category_column] != "")
        & (df[value_column] >= 0)
    ]

    return df


# ============================================================
# HORIZONTAL BAR CHART
# ============================================================

def show_horizontal_chart(
    records,
    category_column,
    value_column,
    title
):

    df = prepare_chart_dataframe(
        records,
        category_column,
        value_column
    )

    if df.empty:
        st.info(
            f"No valid data available for {title.lower()}."
        )
        return

    chart = (
        alt.Chart(df)
        .mark_bar(
            cornerRadiusEnd=5,
            color="#3998DF"
        )
        .encode(
            x=alt.X(
                f"{value_column}:Q",
                title="Number of records",
                scale=alt.Scale(zero=True),
                axis=alt.Axis(tickMinStep=1)
            ),
            y=alt.Y(
                f"{category_column}:N",
                title=None,
                sort="-x"
            ),
            tooltip=[
                alt.Tooltip(
                    f"{category_column}:N",
                    title="Category"
                ),
                alt.Tooltip(
                    f"{value_column}:Q",
                    title="Count"
                )
            ]
        )
        .properties(
            title=title,
            height=max(160, len(df) * 42)
        )
        .configure_view(
            strokeOpacity=0
        )
        .configure_axis(
            labelFontSize=12,
            titleFontSize=12
        )
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


# ============================================================
# GROUPED HORIZONTAL COMPARISON CHART
# ============================================================

def show_grouped_horizontal_chart(
    records,
    group_column,
    category_column,
    value_column,
    title
):

    df = pd.DataFrame(safe_records(records))

    required = {
        group_column,
        category_column,
        value_column
    }

    if not required.issubset(df.columns):
        st.warning(
            f"Unexpected data format for {title}."
        )
        return

    df = df[
        [group_column, category_column, value_column]
    ].copy()

    df[group_column] = df[group_column].apply(
        lambda value: safe_text(value, "")
    )

    df[category_column] = df[category_column].apply(
        lambda value: safe_text(value, "")
    )

    df[value_column] = pd.to_numeric(
        df[value_column],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            group_column,
            category_column,
            value_column
        ]
    )

    df = df[
        (df[group_column] != "")
        & (df[category_column] != "")
        & (df[value_column] >= 0)
    ]

    if df.empty:
        st.info(
            f"No valid data available for {title.lower()}."
        )
        return

    # Aggregate duplicate group/category combinations.
    df = (
        df.groupby(
            [group_column, category_column],
            as_index=False
        )[value_column]
        .sum()
    )

    group_order = (
        df.groupby(group_column)[value_column]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )

    chart = (
        alt.Chart(df)
        .mark_bar(
            cornerRadiusEnd=3
        )
        .encode(
            x=alt.X(
                f"{value_column}:Q",
                title="Number of analyses",
                scale=alt.Scale(zero=True)
            ),
            y=alt.Y(
                f"{group_column}:N",
                title=None,
                sort=group_order,
                axis=alt.Axis(
                    labelFontSize=12,
                    labelLimit=250
                )
            ),
            color=alt.Color(
                f"{category_column}:N",
                title="Prediction Category",
                legend=alt.Legend(
                    orient="bottom",
                    titleFontSize=12,
                    labelFontSize=11
                )
            ),
            tooltip=[
                alt.Tooltip(
                    f"{group_column}:N",
                    title=group_column.replace("_", " ").title()
                ),
                alt.Tooltip(
                    f"{category_column}:N",
                    title="Prediction Category"
                ),
                alt.Tooltip(
                    f"{value_column}:Q",
                    title="Number of Analyses"
                )
            ]
        )
        .properties(
            title=title,
            height=max(220, len(group_order) * 65)
        )
        .configure_view(
            strokeOpacity=0
        )
        .configure_axis(
            titleFontSize=12,
            labelFontSize=12
        )
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


# ============================================================
# DATA TABLE
# ============================================================

def show_dataframe(records):

    records = safe_records(records)

    if not records:
        st.info("No records are available.")
        return

    df = pd.DataFrame(records)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# PERCENTAGE CALCULATION
# ============================================================

def calculate_percentage(count, total):

    count = safe_count(count)
    total = safe_count(total)

    if total <= 0:
        return 0.0

    return min(
        (count / total) * 100,
        100.0
    )


# ============================================================
# FILTER STATE INITIALIZATION
# ============================================================

if "population_filters" not in st.session_state:
    st.session_state.population_filters = {}

if "population_start_date" not in st.session_state:
    st.session_state.population_start_date = None

if "population_end_date" not in st.session_state:
    st.session_state.population_end_date = None

if "population_region" not in st.session_state:
    st.session_state.population_region = "All regions"


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "Population Health Analytics",
    "Explore aggregated skin-analysis records, demographics, "
    "regional patterns and seasonal trends."
)

st.info(
    "This dashboard analyses stored SkinAI records. "
    "Results describe AI-generated predictions and reported "
    "symptom history, not confirmed population disease prevalence."
)

st.caption(
    "Analytics are based on records currently stored "
    "in the SkinAI database."
)


# ============================================================
# INITIAL DATA LOAD
# ============================================================

try:

    initial_data = load_population_analytics({})

except requests.exceptions.ConnectionError:

    st.error(
        "Cannot connect to SkinAI backend. "
        "Start FastAPI on port 8001."
    )

    st.stop()

except requests.exceptions.Timeout:

    st.error(
        "The analytics backend took too long to respond."
    )

    st.stop()

except requests.exceptions.RequestException as error:

    st.error(
        f"Unable to load analytics: {error}"
    )

    st.stop()

except ValueError as error:

    st.error(str(error))

    st.stop()


available_regions = initial_data.get(
    "available_regions",
    []
)

if not isinstance(available_regions, list):
    available_regions = []

available_regions = [
    safe_text(region, "")
    for region in available_regions
]

available_regions = [
    region for region in available_regions
    if region
]

available_regions = sorted(
    set(available_regions)
)

region_options = [
    "All regions"
] + available_regions


# ============================================================
# ANALYTICS FILTERS
# ============================================================

st.divider()

st.subheader("🔎 Analytics Filters")

st.caption(
    "Date filters use reported symptom-onset dates. "
    "Records without onset dates are excluded when a date filter "
    "is applied."
)

# Keep the selected region valid if backend options change.
if st.session_state.population_region not in region_options:
    st.session_state.population_region = "All regions"


with st.form("population_filter_form"):

    date_col1, date_col2 = st.columns(2)

    with date_col1:

        start_date = st.date_input(
            "Start symptom-onset date",
            value=st.session_state.population_start_date,
            key="population_start_date"
        )

    with date_col2:

        end_date = st.date_input(
            "End symptom-onset date",
            value=st.session_state.population_end_date,
            key="population_end_date"
        )

    selected_region = st.selectbox(
        "Historical symptom region",
        options=region_options,
        key="population_region"
    )

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        apply_filters = st.form_submit_button(
            "🔍 Apply Filters",
            use_container_width=True
        )

    with filter_col2:

        clear_filters = st.form_submit_button(
            "Clear Filters",
            use_container_width=True
        )


# ============================================================
# APPLY FILTERS
# ============================================================

if apply_filters:

    if start_date and end_date and start_date > end_date:

        st.error(
            "Start date cannot be later than end date."
        )

    else:

        new_filters = {}

        if start_date:
            new_filters["start_date"] = start_date.isoformat()

        if end_date:
            new_filters["end_date"] = end_date.isoformat()

        if selected_region != "All regions":
            new_filters["region"] = selected_region

        st.session_state.population_filters = new_filters

        st.rerun()


# ============================================================
# CLEAR FILTERS
# ============================================================

if clear_filters:

    st.session_state.population_filters = {}

    # Reset widget values before the next rerun.
    st.session_state.population_start_date = None
    st.session_state.population_end_date = None
    st.session_state.population_region = "All regions"

    st.rerun()


# ============================================================
# ACTIVE FILTERS
# ============================================================

params = dict(
    st.session_state.population_filters
)

if params:

    st.success(
        "Active filters: "
        + " | ".join(
            f"{key.replace('_', ' ').title()}: {value}"
            for key, value in params.items()
        )
    )

else:

    st.caption(
        "Showing all available records."
    )


# ============================================================
# FILTERED ANALYTICS
# ============================================================

try:

    data = load_population_analytics(params)

except requests.exceptions.ConnectionError:

    st.error(
        "Cannot connect to the analytics backend."
    )

    st.stop()

except requests.exceptions.Timeout:

    st.error(
        "The filtered analytics request timed out."
    )

    st.stop()

except requests.exceptions.RequestException as error:

    st.error(
        f"Unable to load filtered analytics: {error}"
    )

    st.stop()

except ValueError as error:

    st.error(str(error))

    st.stop()


# ============================================================
# REFRESH ANALYTICS
# ============================================================

if st.button(
    "🔄 Refresh Analytics",
    use_container_width=False
):

    load_population_analytics.clear()

    st.rerun()


# ============================================================
# POPULATION OVERVIEW
# ============================================================

st.divider()

st.subheader("📊 Population Overview")

metric1, metric2, metric3, metric4 = st.columns(4)

metrics = [
    (
        "Patients",
        safe_count(data.get("total_patients", 0)),
        "Registered in database"
    ),
    (
        "Analyses",
        safe_count(data.get("total_analyses", 0)),
        "Matching filters"
    ),
    (
        "Unique Patients",
        safe_count(data.get("filtered_unique_patients", 0)),
        "Represented in results"
    ),
    (
        "Onset Records",
        safe_count(data.get("records_with_onset_date", 0)),
        "Reported onset dates"
    )
]

for column, (label, value, description) in zip(
    [metric1, metric2, metric3, metric4],
    metrics
):

    with column:

        with st.container(border=True):

            st.metric(
                label,
                int(value) if float(value).is_integer() else value
            )

            st.caption(description)


# ============================================================
# DATA QUALITY
# ============================================================

st.divider()

st.subheader("⚠️ Data Quality and Sample Size")

warnings = data.get("warnings", [])

if isinstance(warnings, list) and warnings:

    for warning in warnings:

        st.warning(
            safe_text(warning, "Data quality warning.")
        )

else:

    st.success(
        "No additional data-coverage warnings were returned."
    )


# ============================================================
# SYMPTOM HISTORY COVERAGE
# ============================================================

st.divider()

st.subheader("📋 Symptom History Data Coverage")

total = safe_count(
    data.get("total_analyses", 0)
)

coverage_items = [
    (
        "Onset Date",
        data.get("records_with_onset_date", 0)
    ),
    (
        "Historical Region",
        data.get("records_with_region", 0)
    ),
    (
        "Symptom Duration",
        data.get("records_with_duration", 0)
    )
]

coverage_columns = st.columns(3)

for column, (label, raw_count) in zip(
    coverage_columns,
    coverage_items
):

    count = safe_count(raw_count)
    percentage = calculate_percentage(count, total)

    with column:

        with st.container(border=True):

            st.metric(
                label,
                int(count) if float(count).is_integer() else count,
                f"{percentage:.1f}%"
            )

            st.progress(
                percentage / 100
            )

st.caption(
    "Coverage percentages use filtered analysis records as the denominator."
)


# ============================================================
# AI PREDICTION DISTRIBUTION
# ============================================================

st.divider()

st.subheader("🔬 AI Prediction Category Distribution")

st.caption(
    "These are AI-generated prediction records, "
    "not independently confirmed diagnoses."
)

prediction_data = safe_records(
    data.get("prediction_distribution", [])
)

if prediction_data:

    prediction_df = pd.DataFrame(prediction_data)

    required = {"condition", "count"}

    if required.issubset(prediction_df.columns):

        prediction_df = prediction_df.rename(
            columns={
                "condition": "Prediction Category",
                "count": "Number of Analyses"
            }
        )

        prediction_df["Prediction Category"] = (
            prediction_df["Prediction Category"].apply(
                lambda value: safe_text(value, "")
            )
        )

        prediction_df["Number of Analyses"] = pd.to_numeric(
            prediction_df["Number of Analyses"],
            errors="coerce"
        )

        prediction_df = prediction_df.dropna(
            subset=["Number of Analyses"]
        )

        prediction_df = prediction_df[
            (prediction_df["Prediction Category"] != "")
            & (prediction_df["Number of Analyses"] >= 0)
        ]

        if not prediction_df.empty:

            chart_col, table_col = st.columns([1.4, 1])

            with chart_col:

                show_horizontal_chart(
                    prediction_df.to_dict("records"),
                    "Prediction Category",
                    "Number of Analyses",
                    "Prediction Category Distribution"
                )

            with table_col:

                st.markdown("**Prediction Summary**")

                st.dataframe(
                    prediction_df,
                    use_container_width=True,
                    hide_index=True
                )

        else:

            st.info(
                "No valid prediction records match the selected filters."
            )

    else:

        st.warning(
            "Prediction distribution data has an unexpected format."
        )

else:

    st.info(
        "No prediction records match the selected filters."
    )


# ============================================================
# AGE DISTRIBUTION
# ============================================================

st.divider()

st.subheader("👥 Age Group Distribution")

st.caption(
    "Counts represent unique patients, not image analyses."
)

age_data = safe_records(
    data.get("age_distribution", [])
)

if age_data:

    age_df = pd.DataFrame(age_data)

    if {"age_group", "patient_count"}.issubset(age_df.columns):

        age_df = age_df.rename(
            columns={
                "age_group": "Age Group",
                "patient_count": "Unique Patients"
            }
        )

        chart_col, table_col = st.columns([1.4, 1])

        with chart_col:

            show_horizontal_chart(
                age_df.to_dict("records"),
                "Age Group",
                "Unique Patients",
                "Patients by Age Group"
            )

        with table_col:

            show_dataframe(
                age_df.to_dict("records")
            )

    else:

        st.warning(
            "Age distribution data has an unexpected format."
        )

else:

    st.info(
        "No age-group data is available."
    )


# ============================================================
# GENDER DISTRIBUTION
# ============================================================

st.divider()

st.subheader("Gender Distribution")

gender_data = safe_records(
    data.get("gender_distribution", [])
)

if gender_data:

    gender_df = pd.DataFrame(gender_data)

    if {"gender", "patient_count"}.issubset(gender_df.columns):

        gender_df = gender_df.rename(
            columns={
                "gender": "Gender",
                "patient_count": "Unique Patients"
            }
        )

        chart_col, table_col = st.columns([1.4, 1])

        with chart_col:

            show_horizontal_chart(
                gender_df.to_dict("records"),
                "Gender",
                "Unique Patients",
                "Patients by Gender"
            )

        with table_col:

            show_dataframe(
                gender_df.to_dict("records")
            )

    else:

        st.warning(
            "Gender distribution data has an unexpected format."
        )

else:

    st.info(
        "No gender data is available."
    )


# ============================================================
# MONTHLY TRENDS
# ============================================================

st.divider()

st.subheader("📅 Monthly Symptom Onset Trends")

st.caption(
    "Based on reported symptom-onset dates, not image-upload dates."
)

monthly_data = safe_records(
    data.get("monthly_trends", [])
)

if monthly_data:

    monthly_df = pd.DataFrame(monthly_data)

    if {"month", "count"}.issubset(monthly_df.columns):

        monthly_df["month"] = pd.to_datetime(
            monthly_df["month"],
            format="%Y-%m",
            errors="coerce"
        )

        monthly_df["count"] = pd.to_numeric(
            monthly_df["count"],
            errors="coerce"
        )

        monthly_df = monthly_df.dropna(
            subset=["month", "count"]
        )

        monthly_df = monthly_df[
            monthly_df["count"] >= 0
        ]

        monthly_df = monthly_df.sort_values("month")

        if len(monthly_df) == 1:

            row = monthly_df.iloc[0]

            month_label = row["month"].strftime("%B %Y")

            col1, col2 = st.columns([1, 2])

            with col1:

                with st.container(border=True):

                    st.metric(
                        month_label,
                        int(row["count"])
                    )

                    st.caption(
                        "Reported symptom-onset records"
                    )

            with col2:

                st.info(
                    "Only one month currently has symptom-onset data. "
                    "A trend cannot be established until more months "
                    "contain records."
                )

        elif len(monthly_df) > 1:

            monthly_chart = (
                alt.Chart(monthly_df)
                .mark_line(
                    point=True,
                    strokeWidth=3,
                    color="#3998DF"
                )
                .encode(
                    x=alt.X(
                        "month:T",
                        title="Month",
                        axis=alt.Axis(format="%b %Y")
                    ),
                    y=alt.Y(
                        "count:Q",
                        title="Reported analyses",
                        scale=alt.Scale(zero=True)
                    ),
                    tooltip=[
                        alt.Tooltip(
                            "month:T",
                            title="Month",
                            format="%B %Y"
                        ),
                        alt.Tooltip(
                            "count:Q",
                            title="Count"
                        )
                    ]
                )
                .properties(
                    height=280,
                    title="Monthly Symptom Onset"
                )
            )

            st.altair_chart(
                monthly_chart,
                use_container_width=True
            )

        else:

            st.info(
                "No valid monthly symptom-onset records are available."
            )

    else:

        st.warning(
            "Monthly trend data has an unexpected format."
        )

else:

    st.info(
        "No monthly symptom-onset records are available."
    )


# ============================================================
# SEASONAL TRENDS
# ============================================================

st.divider()

st.subheader("🌦️ Seasonal Symptom Onset Distribution")

seasonal_data = safe_records(
    data.get("seasonal_trends", [])
)

if seasonal_data:

    seasonal_df = pd.DataFrame(seasonal_data)

    if {"season", "count"}.issubset(seasonal_df.columns):

        seasonal_df = seasonal_df.rename(
            columns={
                "season": "Season",
                "count": "Reported Analyses"
            }
        )

        show_horizontal_chart(
            seasonal_df.to_dict("records"),
            "Season",
            "Reported Analyses",
            "Seasonal Distribution"
        )

        with st.expander("View seasonal data table"):

            show_dataframe(
                seasonal_df.to_dict("records")
            )

        st.caption(
            "Winter: Dec–Feb | Summer: Mar–May | "
            "Monsoon: Jun–Sep | Post-monsoon: Oct–Nov."
        )

    else:

        st.warning(
            "Seasonal trend data has an unexpected format."
        )

else:

    st.info(
        "No seasonal symptom-onset data is available."
    )


# ============================================================
# HISTORICAL REGIONS
# ============================================================

st.divider()

st.subheader("📍 Historical Symptom Regions")

region_data = safe_records(
    data.get("region_distribution", [])
)

if region_data:

    region_df = pd.DataFrame(region_data)

    if {"region", "count"}.issubset(region_df.columns):

        region_df = region_df.rename(
            columns={
                "region": "Reported Region",
                "count": "Number of Analyses"
            }
        )

        chart_col, table_col = st.columns([1.4, 1])

        with chart_col:

            show_horizontal_chart(
                region_df.to_dict("records"),
                "Reported Region",
                "Number of Analyses",
                "Reported Historical Regions"
            )

        with table_col:

            show_dataframe(
                region_df.to_dict("records")
            )

        st.caption(
            "These are historical symptom locations, "
            "not necessarily the patient's current location."
        )

    else:

        st.warning(
            "Historical region data has an unexpected format."
        )

else:

    st.info(
        "No historical region records are available."
    )


# ============================================================
# REGION VS PREDICTION CATEGORY
# ============================================================

st.divider()

st.subheader("🗺️ Regional Prediction Category Comparison")

region_condition_data = safe_records(
    data.get("region_condition_distribution", [])
)

if region_condition_data:

    required = {
        "region",
        "condition",
        "count"
    }

    region_condition_df = pd.DataFrame(
        region_condition_data
    )

    if required.issubset(region_condition_df.columns):

        show_grouped_horizontal_chart(
            records=region_condition_df.to_dict("records"),
            group_column="region",
            category_column="condition",
            value_column="count",
            title="Regional Prediction Category Comparison"
        )

        with st.expander("View regional comparison table"):

            show_dataframe(
                region_condition_df.to_dict("records")
            )

    else:

        st.warning(
            "Regional comparison data has an unexpected format."
        )

else:

    st.info(
        "Regional category comparison data is unavailable."
    )


# ============================================================
# SEASON VS PREDICTION CATEGORY
# ============================================================

st.divider()

st.subheader("🌤️ Seasonal Prediction Category Comparison")

seasonal_condition_data = safe_records(
    data.get("seasonal_condition_distribution", [])
)

if seasonal_condition_data:

    required = {
        "season",
        "condition",
        "count"
    }

    seasonal_condition_df = pd.DataFrame(
        seasonal_condition_data
    )

    if required.issubset(seasonal_condition_df.columns):

        show_grouped_horizontal_chart(
            records=seasonal_condition_df.to_dict("records"),
            group_column="season",
            category_column="condition",
            value_column="count",
            title="Seasonal Prediction Category Comparison"
        )

        with st.expander("View seasonal comparison table"):

            show_dataframe(
                seasonal_condition_df.to_dict("records")
            )

    else:

        st.warning(
            "Seasonal comparison data has an unexpected format."
        )

else:

    st.info(
        "Seasonal category comparison data is unavailable."
    )


# ============================================================
# SYMPTOM DURATION
# ============================================================

st.divider()

st.subheader("⏱️ Symptom Duration Analysis")

duration_data = safe_records(
    data.get("duration_distribution", [])
)

if duration_data:

    duration_df = pd.DataFrame(duration_data)

    if {"duration", "count"}.issubset(duration_df.columns):

        duration_df = duration_df.rename(
            columns={
                "duration": "Reported Duration",
                "count": "Number of Analyses"
            }
        )

        chart_col, table_col = st.columns([1.4, 1])

        with chart_col:

            show_horizontal_chart(
                duration_df.to_dict("records"),
                "Reported Duration",
                "Number of Analyses",
                "Symptom Duration Distribution"
            )

        with table_col:

            show_dataframe(
                duration_df.to_dict("records")
            )

    else:

        st.warning(
            "Symptom duration data has an unexpected format."
        )

else:

    st.info(
        "No symptom-duration records are available."
    )


# ============================================================
# ENVIRONMENTAL HEALTH
# ============================================================

st.divider()

st.subheader("🌡️ Environmental Health Relationship")

if data.get("weather_data_available") is True:

    st.success(
        "Historical environmental data is available."
    )

else:

    st.warning(
        "Historical weather readings are not currently stored "
        "with patient analysis records."
    )

    st.write(
        safe_text(
            data.get(
                "weather_message",
                "Historical weather information is unavailable."
            ),
            "Historical weather information is unavailable."
        )
    )

    st.info(
        "Current weather data cannot substitute for historical "
        "environmental readings during a patient's symptom period."
    )


# ============================================================
# CSV EXPORT
# ============================================================

st.divider()

st.subheader("📥 Export Population Analytics")

st.write(
    "Download aggregated analytics for the currently applied filters. "
    "The export should contain aggregated results rather than "
    "patient-identifiable information."
)

try:

    csv_content = download_analytics_csv(params)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M"
    )

    st.download_button(
        label="📥 Download Analytics CSV",
        data=csv_content,
        file_name=(
            f"skinai_population_analytics_{timestamp}.csv"
        ),
        mime="text/csv",
        use_container_width=True
    )

    st.caption(
        "The export uses the same filters as the dashboard."
    )

except requests.exceptions.RequestException as error:

    st.warning(
        f"CSV export is currently unavailable: {error}"
    )

except ValueError as error:

    st.warning(str(error))


# ============================================================
# RESEARCH INTERPRETATION
# ============================================================

st.divider()

st.subheader("🧠 Research Interpretation")

with st.container(border=True):

    st.markdown(
        """
        **Important interpretation guidelines**

        - Prediction category charts represent AI-generated predictions,
          not confirmed medical diagnoses.
        - The current ViT model has eight prediction categories.
          Fungal infections and eczema are not separate classes.
        - Demographic charts count unique patients.
        - Disease, regional and seasonal charts count analysis records.
        - Monthly and seasonal charts use reported symptom-onset dates.
        - Regional charts use historical symptom locations.
        - A higher recorded count does not necessarily mean higher
          disease prevalence in the general population.
        - Regional and seasonal associations do not establish causation.
        - Small sample sizes and incomplete symptom histories can make
          apparent patterns unreliable.
        - Historical weather readings are required for reliable
          environmental comparisons.
        """
    )

    st.info(
        safe_text(
            data.get(
                "interpretation_note",
                "These results are exploratory summaries of stored records."
            ),
            "These results are exploratory summaries of stored records."
        )
    )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

st.divider()

st.markdown(
    """
    <div class="population-disclaimer">
        <p><strong>⚠️ Medical Disclaimer</strong></p>
        <p>
            SkinAI is an AI-based research and educational
            application. Its predictions are not medical diagnoses
            and should not replace evaluation by a qualified
            healthcare professional. AI-generated results should
            be reviewed by an appropriate medical professional
            before clinical use.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)


# ============================================================
# FOOTER
# ============================================================

footer()
