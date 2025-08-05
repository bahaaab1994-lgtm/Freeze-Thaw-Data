# -*- coding: utf-8 -*-
"""
Created on Mon Aug  4 20:45:38 2025

@author: bahaa
"""

import streamlit as st
import pandas as pd
import numpy as np
import glob
import re

# --- Haversine distance function ---
def haversine_distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    r = 6371  # Earth radius in km
    return c * r

# --- Find nearest location within max_distance_km ---
def find_nearest_location(target_lat, target_lon, data, max_distance_km=50):
    if data.empty:
        return None, None
    distances = data.apply(
        lambda row: haversine_distance(target_lat, target_lon, row['Latitude'], row['Longitude']),
        axis=1
    )
    min_distance = distances.min()
    if min_distance <= max_distance_km:
        nearest_idx = distances.idxmin()
        return data.loc[nearest_idx], min_distance
    else:
        return None, None

# --- Validate coordinates ---
def validate_coordinates(lat, lon):
    try:
        lat = float(lat)
        lon = float(lon)
    except Exception:
        return False, "Coordinates must be numeric."
    if not (-90 <= lat <= 90):
        return False, "Latitude must be between -90 and 90."
    if not (-180 <= lon <= 180):
        return False, "Longitude must be between -180 and 180."
    return True, ""

# --- Get list of available seasons based on Excel files with parentheses ---
def get_available_seasons():
    excel_files = glob.glob('Predicted Freeze-Thaw Cycles (*.xlsx')
    seasons = []
    for file in excel_files:
        match = re.search(r'\((\d{4}-\d{4})\)', file)
        if match:
            seasons.append(match.group(1))
    return sorted(seasons)

# --- Load data for a specific season ---
@st.cache_data(show_spinner=False)
def load_freeze_thaw_data_by_season(season):
    file_pattern = f'Predicted Freeze-Thaw Cycles ({season}).xlsx'
    matching_files = glob.glob(file_pattern)
    if not matching_files:
        return pd.DataFrame()
    file_path = matching_files[0]
    df = pd.read_excel(file_path)
    df.columns = df.columns.str.strip()
    return df

# --- Streamlit app starts here ---
st.set_page_config(page_title="Freeze-Thaw Cycle Lookup", page_icon="❄️")

st.title("Freeze-Thaw Cycle Lookup App")

# Season selection
st.subheader("📅 Select Season")
available_seasons = get_available_seasons()

if not available_seasons:
    st.error("No freeze-thaw data files found. Please add Excel files named like 'Predicted Freeze-Thaw Cycles (YYYY-YYYY).xlsx'")
    st.stop()

col1, col2 = st.columns([2, 1])
with col1:
    selected_season = st.selectbox(
        "Choose a season:",
        available_seasons,
        index=len(available_seasons) - 1,
        help="Select the season for which you want to query freeze-thaw data"
    )
with col2:
    st.metric("Available Seasons", len(available_seasons))

# Load data for selected season
data = load_freeze_thaw_data_by_season(selected_season)

if not data.empty:
    st.success(f"Successfully loaded {len(data)} records for season {selected_season}")
    with st.expander("📊 Data Summary"):
        st.write(data.describe(include='all'))
else:
    st.warning(f"No data available for season {selected_season}")

st.markdown("---")

# Location Query form
st.subheader("🔍 Location Query")

with st.form("location_form"):
    col_state, col_lat, col_lon = st.columns([2, 2, 2])
    with col_state:
        state_input = st.text_input("State", help="Enter full state name (e.g., Oklahoma)")
    with col_lat:
        lat_input = st.number_input("Latitude", format="%.6f", help="Decimal degrees latitude")
    with col_lon:
        lon_input = st.number_input("Longitude", format="%.6f", help="Decimal degrees longitude")
    
    search_button = st.form_submit_button("Search for Freeze-Thaw Data")

if search_button:
    if not state_input:
        st.error("Please enter a state.")
    else:
        valid, msg = validate_coordinates(lat_input, lon_input)
        if not valid:
            st.error(f"Input Error: {msg}")
        else:
            data_state = data[data['State'].str.lower() == state_input.strip().lower()]
            if data_state.empty:
                st.warning(f"No data found for state '{state_input}' in season {selected_season}.")
            else:
                nearest_location, distance_km = find_nearest_location(lat_input, lon_input, data_state)
                if nearest_location is None:
                    st.warning(f"No monitoring location found within 50 km of ({lat_input}, {lon_input}) in {state_input}.")
                else:
                    st.success(f"Nearest location found at {distance_km:.2f} km distance:")
                    st.write(f"**State:** {nearest_location['State']}")
                    st.write(f"**County:** {nearest_location['County']}")
                    st.write(f"**Coordinates:** ({nearest_location['Latitude']}, {nearest_location['Longitude']})")
                    st.write(f"**Degree of Saturation (DOS) Category:** {nearest_location.get('DOS MAP Values', 'N/A')}")
                    st.write(f"**Total Freeze-Thaw Cycles:** {nearest_location.get('Total Freeze Thaw Cycles', 'N/A')}")
                    st.write(f"**Damaging Freeze-Thaw Cycles:** {nearest_location.get('Damaging Freeze Thaw Cycles', 'N/A')}")
                    
                    st.map(pd.DataFrame({
                        'lat': [nearest_location['Latitude'], lat_input],
                        'lon': [nearest_location['Longitude'], lon_input]
                    }))

st.markdown("---")
st.write(
    """
    **Notes:**  
    - Total Freeze-Thaw Cycles represent all freezing events recorded at the monitoring location.  
    - Damaging Freeze-Thaw Cycles represent events where Degree of Saturation (DOS) exceeds 80%, indicating potential concrete damage risk.  
    - Use decimal degrees for coordinates, with latitude between -90 and 90, longitude between -180 and 180.
    """
)



