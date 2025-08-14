import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import numpy as np
from datetime import datetime, timedelta
import json
from folium.plugins import HeatMap
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Page configuration
st.set_page_config(
    page_title="Bangalore SLA Analysis - Percentile View",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data
def load_geojson_boundaries():
    """Load Bengaluru pincode boundaries from GeoJSON"""
    try:
        with open('bengaluru.geojson', 'r') as f:
            geojson_data = json.load(f)
        return geojson_data
    except Exception as e:
        st.error(f"Error loading pincode boundaries: {e}")
        return None

@st.cache_data
def load_data(uploaded_file=None):
    """Load and process the CSV data"""
    try:
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
        else:
            # Look for SLA CSV files in current directory
            import glob
            sla_files = glob.glob('*sla*.csv') + glob.glob('*SLA*.csv')
            if sla_files:
                df = pd.read_csv(sla_files[0])
            else:
                return None
        
        # Handle different date column names
        date_columns = ['picked_at', 'pickup_time', 'order_date', 'created_at', 'date']
        date_col = None
        for col in date_columns:
            if col in df.columns:
                date_col = col
                break
        
        if date_col:
            df['picked_at'] = pd.to_datetime(df[date_col])
            df['date'] = df['picked_at'].dt.date
            df['week'] = df['picked_at'].dt.to_period('W')
            df['month'] = df['picked_at'].dt.to_period('M')
        else:
            st.error("No date column found in the data")
            return None
        
        # Handle different SLA column names
        sla_columns = ['time_elapsed_hrs', 'sla_hours', 'delivery_time_hours', 'elapsed_hours']
        sla_col = None
        for col in sla_columns:
            if col in df.columns:
                sla_col = col
                break
        
        if sla_col:
            df['time_elapsed_hrs'] = pd.to_numeric(df[sla_col], errors='coerce')
        else:
            st.error("No SLA time column found in the data")
            return None
        
        # Handle different coordinate column names
        lat_columns = ['del_lat', 'delivery_lat', 'lat', 'latitude']
        lng_columns = ['del_long', 'del_lng', 'delivery_lng', 'lng', 'longitude']
        
        lat_col = None
        lng_col = None
        
        for col in lat_columns:
            if col in df.columns:
                lat_col = col
                break
                
        for col in lng_columns:
            if col in df.columns:
                lng_col = col
                break
        
        if lat_col and lng_col:
            df['del_lat'] = pd.to_numeric(df[lat_col], errors='coerce')
            df['del_long'] = pd.to_numeric(df[lng_col], errors='coerce')
        else:
            st.error("No delivery coordinates found in the data")
            return None
        
        # Handle different pincode column names
        pincode_columns = ['pin_code', 'pincode', 'postal_code', 'zip_code']
        pincode_col = None
        for col in pincode_columns:
            if col in df.columns:
                pincode_col = col
                break
        
        if pincode_col:
            df['pin_code'] = df[pincode_col].astype(str)
        else:
            st.warning("No pincode column found")
            df['pin_code'] = 'Unknown'
        
        # Handle customer and hub columns
        customer_columns = ['customer', 'client', 'customer_name']
        customer_col = None
        for col in customer_columns:
            if col in df.columns:
                customer_col = col
                break
        
        if customer_col:
            df['customer'] = df[customer_col].astype(str)
        else:
            df['customer'] = 'Unknown Customer'
        
        hub_columns = ['hub', 'warehouse', 'origin', 'pickup_hub', 'fulfillment_center']
        hub_col = None
        for col in hub_columns:
            if col in df.columns:
                hub_col = col
                break
        
        if hub_col:
            df['hub'] = df[hub_col].astype(str)
        else:
            df['hub'] = 'Unknown Hub'
        
        # Remove invalid coordinates and SLA values
        df = df.dropna(subset=['del_lat', 'del_long', 'time_elapsed_hrs'])
        df = df[(df['del_lat'] != 0) & (df['del_long'] != 0)]
        df = df[df['time_elapsed_hrs'] > 0]
        
        # Store full dataset for time period selection
        if 'full_dataset' not in st.session_state:
            st.session_state.full_dataset = df.copy()
        
        # Default to current month only for faster initial load (only if no explicit selection)
        if len(df) > 50000 and 'user_selected_months' not in st.session_state:
            current_month = df['month'].max()  # Get latest month
            df_current = df[df['month'] == current_month]
            
            if len(df_current) > 1000:  # Ensure we have enough data
                st.info(f"⚡ **Fast Load**: Showing current month ({current_month}) with {len(df_current):,} records. Use Time Range controls to select other months.")
                return df_current
        
        return df
        
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None

def get_sla_color(hours):
    """Return color based on business SLA thresholds"""
    if hours <= 12:
        return '#4caf50'  # Green - Excellent (≤12h)
    elif hours <= 24:
        return '#ffc107'  # Yellow - Good (≤24h)
    elif hours <= 48:
        return '#ff9800'  # Orange - Bad (≤48h)
    else:
        return '#f44336'  # Red - Worst (>48h)

def get_sla_category(hours):
    """Return SLA category based on business thresholds"""
    if hours <= 12:
        return 'Excellent (≤12h)'
    elif hours <= 24:
        return 'Good (≤24h)'
    elif hours <= 48:
        return 'Bad (≤48h)'
    else:
        return 'Worst (>48h)'

def get_month_display(period_str):
    """Convert period string to readable month format"""
    try:
        year_month = period_str.split('-')
        if len(year_month) == 2:
            year, month = year_month[0], year_month[1]
            month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            month_name = month_names[int(month)-1] if int(month) <= 12 else month
            return f"{month_name} {year}"
        else:
            return period_str
    except:
        return period_str

def get_percentile_color(percentile_val, p50, p70, p90):
    """Return color based on percentile performance - legacy function"""
    # Use business thresholds instead of relative percentiles
    return get_sla_color(percentile_val)

def calculate_pincode_percentiles(df, time_period='month', percentiles=[50, 70, 90], customer_filter=None, hub_filter=None):
    """Calculate percentiles by pincode and time period with optional filters"""
    # Apply filters
    filtered_df = df.copy()
    if customer_filter and 'customer' in df.columns:
        filtered_df = filtered_df[filtered_df['customer'].isin(customer_filter)]
    if hub_filter and 'hub' in df.columns:
        filtered_df = filtered_df[filtered_df['hub'].isin(hub_filter)]
    
    # Group by pincode ONLY (not by time period) to get unique pincodes
    result = []
    
    for pincode, group in filtered_df.groupby('pin_code'):
        if len(group) < 3:  # Skip if too few data points
            continue
            
        p_values = np.percentile(group['time_elapsed_hrs'], percentiles)
        
        # Get representative coordinates for the pincode
        avg_lat = group['del_lat'].mean()
        avg_lng = group['del_long'].mean()
        
        # Get customer and hub info
        customers = list(group['customer'].unique()) if 'customer' in group.columns else []
        hubs = list(group['hub'].unique()) if 'hub' in group.columns else []
        
        result.append({
            'pin_code': pincode,
            'period': 'All Data',  # Show that this is aggregated across all periods
            'p50': p_values[0],
            'p70': p_values[1],
            'p90': p_values[2],
            'count': len(group),
            'avg_lat': avg_lat,
            'avg_lng': avg_lng,
            'customers': customers,
            'hubs': hubs
        })
    
    return pd.DataFrame(result)

def add_pincode_boundaries_to_map(m, geojson_data, pincode_data, selected_percentile='p90'):
    """Add pincode boundaries from GeoJSON to the map with percentile coloring"""
    if not geojson_data or pincode_data.empty:
        return m
    
    # Create a mapping of pincode to percentile data
    pincode_perf_map = {}
    for _, row in pincode_data.iterrows():
        customers_str = ', '.join(row['customers'][:3]) if 'customers' in row and row['customers'] else 'N/A'
        hubs_str = ', '.join([h.split('[')[0] for h in row['hubs'][:3]]) if 'hubs' in row and row['hubs'] else 'N/A'
        
        pincode_perf_map[str(row['pin_code'])] = {
            'p50': row['p50'],
            'p70': row['p70'],
            'p90': row['p90'],
            'count': row['count'],
            'customers': customers_str,
            'hubs': hubs_str,
            'color': get_sla_color(row[selected_percentile])
        }
    
    # Add each pincode boundary as a polygon
    for feature in geojson_data['features']:
        pincode = str(feature['properties']['pin_code'])
        area_name = feature['properties'].get('area_name', 'Unknown')
        
        # Get performance data for this pincode
        perf_data = pincode_perf_map.get(pincode, {
            'p50': 0, 'p70': 0, 'p90': 0, 'count': 0, 'customers': 'N/A', 'hubs': 'N/A', 'color': '#cccccc'
        })
        
        # Create popup with pincode information
        popup_text = f"""
        <b>📍 Pincode: {pincode}</b><br>
        <b>Area: {area_name}</b><br>
        <b>P50 (Median):</b> {perf_data['p50']:.1f} hours<br>
        <b>P70:</b> {perf_data['p70']:.1f} hours<br>
        <b>P90:</b> {perf_data['p90']:.1f} hours<br>
        <b>Total Deliveries:</b> {perf_data['count']:,}<br>
        <b>Customers:</b> {perf_data['customers']}<br>
        <b>Hubs:</b> {perf_data['hubs']}
        """
        
        # Add the boundary polygon
        folium.GeoJson(
            feature,
            style_function=lambda x, color=perf_data['color']: {
                'fillColor': color,
                'color': 'white',
                'weight': 1,
                'fillOpacity': 0.3,  # More transparent to show weather effect underneath
                'opacity': 0.8
            },
            popup=folium.Popup(popup_text, max_width=300),
            tooltip=f"📍 {pincode} ({area_name}): {selected_percentile.upper()}={perf_data[selected_percentile]:.1f}h | {perf_data['count']:,} deliveries | {get_sla_category(perf_data[selected_percentile])}"
        ).add_to(m)
    
    return m

def add_hub_markers(m):
    """Add hub location markers to the map"""
    hubs = {
        'Mahadevapura': (12.99119358634228, 77.70770502883568),
        'Hebbal': (13.067425838287791, 77.60532804961407),
        'Chandra Layout': (12.997711927246344, 77.51384747974708),
        'Banashankari': (12.89201406419532, 77.55634971164321),
        'Kudlu': (12.880621849247323, 77.65504449205629),
        'Domlur': (12.961033527003837, 77.6360033595211)
    }
    
    for hub_name, (lat, lng) in hubs.items():
        # High contrast house icon for better visibility
        folium.Marker(
            location=[lat, lng],
            popup=f"<b>🏠 Hub: {hub_name}</b><br>Coordinates: {lat:.4f}, {lng:.4f}",
            tooltip=f"🏠 {hub_name} Hub",
            icon=folium.Icon(
                color='darkred',  # High contrast red color
                icon='home',      # House icon instead of warehouse
                prefix='fa',
                icon_size=(20, 20)  # Slightly larger for better visibility
            )
        ).add_to(m)

def create_percentile_map(df, time_period='month', selected_percentile='p90', selected_period=None):
    """Create map showing percentile performance"""
    # Filter data by period first, then calculate unique pincodes
    if selected_period:
        if time_period == 'week':
            analysis_df = df[df['week'].astype(str) == selected_period]
        else:
            analysis_df = df[df['month'].astype(str) == selected_period]
    else:
        analysis_df = df
    
    # Calculate percentiles for unique pincodes
    pincode_percentiles = calculate_pincode_percentiles(analysis_df, time_period)
    
    if pincode_percentiles.empty:
        st.error("No data available for the selected period")
        return None
    
    # Create map
    bangalore_center = [12.9716, 77.5946]
    m = folium.Map(location=bangalore_center, zoom_start=11, tiles='OpenStreetMap')
    
    # Add base pincode boundaries
    geojson_data = load_geojson_boundaries()
    if geojson_data:
        m = add_pincode_boundaries_to_map(m, geojson_data, pincode_percentiles, selected_percentile)
    else:
        # Fallback to circle markers
        base_group = folium.FeatureGroup(name='Overall Performance', show=True)
        for _, row in pincode_percentiles.iterrows():
            color = get_sla_color(row[selected_percentile])
            
            folium.CircleMarker(
                location=[row['avg_lat'], row['avg_lng']],
                radius=8,
                popup=f"""<b>PIN {row['pin_code']}</b><br>
                         P50: {row['p50']:.1f}h<br>
                         P70: {row['p70']:.1f}h<br>
                         P90: {row['p90']:.1f}h<br>
                         Count: {row['count']}""",
                color='black',
                fillColor=color,
                fillOpacity=0.8
            ).add_to(base_group)
        base_group.add_to(m)
    
    # Add sub-pincode weather-style heatmap using individual delivery points
    if not analysis_df.empty:
        # Create two types of heatmaps for sub-pincode analysis
        
        # 1. SLA Performance Weather Map - each delivery point colored by its individual SLA
        sla_heat_data = []
        for _, row in analysis_df.iterrows():
            try:
                lat, lon = float(row['del_lat']), float(row['del_long'])
                sla_hours = float(row['time_elapsed_hrs'])
                if not (np.isnan(lat) or np.isnan(lon) or np.isnan(sla_hours)):
                    # Map SLA hours to heat intensity (0.1 to 1.0)
                    if sla_hours <= 12:
                        intensity = 0.2  # Low intensity for excellent performance
                    elif sla_hours <= 24:
                        intensity = 0.4  # Medium-low for good performance
                    elif sla_hours <= 48:
                        intensity = 0.7  # Medium-high for bad performance
                    else:
                        intensity = 1.0  # Maximum for worst performance
                    
                    sla_heat_data.append([lat, lon, intensity])
            except (ValueError, TypeError):
                continue
        
        if sla_heat_data:
            # Sub-pincode SLA Weather Heatmap
            HeatMap(
                sla_heat_data,
                min_opacity=0.2,
                max_zoom=18,
                radius=15,  # Smaller radius for more granular detail
                blur=8,     # Less blur for sharper sub-pincode boundaries
                gradient={
                    0.2: '#4caf50',  # Green - excellent ≤12h
                    0.4: '#ffc107',  # Yellow - good ≤24h  
                    0.7: '#ff9800',  # Orange - bad ≤48h
                    1.0: '#f44336'   # Red - worst >48h
                }
            ).add_to(m)
        
        # 2. Delivery Density Heatmap - shows volume concentration
        density_data = []
        for _, row in analysis_df.iterrows():
            try:
                lat, lon = float(row['del_lat']), float(row['del_long'])
                if not (np.isnan(lat) or np.isnan(lon)):
                    density_data.append([lat, lon, 0.5])  # Equal weight for density
            except (ValueError, TypeError):
                continue
        
        if density_data and len(density_data) > 100:  # Only show if enough points
            # Very subtle density overlay
            HeatMap(
                density_data,
                min_opacity=0.1,
                max_zoom=18,
                radius=20,
                blur=15,
                gradient={
                    0.1: 'rgba(25, 118, 210, 0.1)',  # Very light blue
                    0.5: 'rgba(25, 118, 210, 0.2)',  # Light blue
                    1.0: 'rgba(25, 118, 210, 0.3)'   # Medium blue
                }
            ).add_to(m)
    
    # Add hub locations
    add_hub_markers(m)
    
    # Add comprehensive scale legend and map guide
    legend_html = f"""
    <div style="position: fixed; 
                bottom: 20px; right: 20px; width: 320px; 
                background-color: rgba(255,255,255,0.96); 
                border:2px solid #1976d2; border-radius: 12px;
                z-index:9999; font-size:11px; padding: 16px;
                box-shadow: 0 6px 20px rgba(0,0,0,0.4);">
    
    <!-- Main Title -->
    <p style="margin: 0 0 12px 0; font-weight: bold; color: #1976d2; text-align: center; font-size: 13px;">
        🌡️ SLA Weather Map Scale - {selected_percentile.upper()}
    </p>
    
    <!-- Performance Scale -->
    <div style="margin: 10px 0;">
        <p style="margin: 0 0 6px 0; font-weight: bold; color: #333; font-size: 11px;">Performance Scale:</p>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: #4caf50; margin-right: 8px; border-radius: 3px; border: 1px solid #2e7d32;"></div>
            <span style="color: #2e7d32; font-weight: 600; font-size: 10px;">Excellent ≤12h</span>
        </div>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: #ffc107; margin-right: 8px; border-radius: 3px; border: 1px solid #f57c00;"></div>
            <span style="color: #f57c00; font-weight: 600; font-size: 10px;">Good ≤24h</span>
        </div>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: #ff9800; margin-right: 8px; border-radius: 3px; border: 1px solid #ef6c00;"></div>
            <span style="color: #ef6c00; font-weight: 600; font-size: 10px;">Bad ≤48h</span>
        </div>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: #f44336; margin-right: 8px; border-radius: 3px; border: 1px solid #c62828;"></div>
            <span style="color: #c62828; font-weight: 600; font-size: 10px;">Critical >48h</span>
        </div>
    </div>
    
    <!-- Intensity Scale -->
    <div style="margin: 12px 0;">
        <p style="margin: 0 0 6px 0; font-weight: bold; color: #333; font-size: 11px;">Heat Intensity:</p>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: linear-gradient(to right, rgba(76,175,80,0.2), rgba(76,175,80,0.8)); margin-right: 8px; border-radius: 3px; border: 1px solid #ddd;"></div>
            <span style="color: #555; font-size: 10px;">Light = Few deliveries</span>
        </div>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: linear-gradient(to right, rgba(244,67,54,0.6), rgba(244,67,54,1.0)); margin-right: 8px; border-radius: 3px; border: 1px solid #ddd;"></div>
            <span style="color: #555; font-size: 10px;">Dark = Many deliveries</span>
        </div>
    </div>
    
    <!-- Map Elements -->
    <div style="margin: 12px 0;">
        <p style="margin: 0 0 6px 0; font-weight: bold; color: #333; font-size: 11px;">Map Elements:</p>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: #8B0000; margin-right: 8px; border-radius: 3px; border: 1px solid #660000;"></div>
            <span style="color: #8B0000; font-weight: 600; font-size: 10px;">🏠 Delivery Hubs</span>
        </div>
        <div style="display: flex; align-items: center; margin: 3px 0;">
            <div style="width: 14px; height: 14px; background: rgba(255,255,255,0.5); margin-right: 8px; border-radius: 2px; border: 1px solid #999;"></div>
            <span style="color: #666; font-size: 10px;">📍 Pincode Boundaries</span>
        </div>
    </div>
    
    <hr style="margin: 10px 0; border: none; border-top: 1px solid #e0e0e0;">
    
    <!-- Usage Instructions -->
    <div style="margin: 0; font-size: 9px; color: #666; line-height: 1.4;">
        <strong>How to Read:</strong><br>
        • Colors show individual delivery performance<br>
        • Intensity shows delivery concentration<br>
        • Hover pincode borders for summary stats<br>
        • Zoom in to see sub-pincode variations
    </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m, pincode_percentiles

def main():
    st.title("🌡️ SLA Weather Analysis")
    st.markdown("### *Clean weather-style heatmap for delivery performance*")
    st.markdown("---")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload your SLA CSV file", 
        type=['csv'],
        help="Upload CSV file with delivery data including coordinates, SLA times, and pincodes"
    )
    
    if uploaded_file is None:
        st.info("📤 Upload your SLA data file to get started")
        st.markdown("""
        **Expected columns in your CSV:**
        - Delivery coordinates: `del_lat`, `del_long`
        - SLA time: `time_elapsed_hrs`
        - Pincode: `pin_code`
        - Date: `picked_at` or similar
        - Customer: `customer` (optional)
        - Hub/Warehouse: `hub` (optional)
        
        **📈 Performance Note**: For large datasets, use the Time Range controls to focus on specific months for optimal performance while maintaining spatial continuity.
        """)
        return
    
    # Load data
    df = load_data(uploaded_file)
    if df is None or df.empty:
        st.error("Could not load data. Please check the file format.")
        return
    
    # Use full dataset for time period selection if available
    full_df = st.session_state.get('full_dataset', df)
    
    st.success(f"✅ Data loaded: {len(df):,} delivery records from {df['date'].min()} to {df['date'].max()}")
    if len(full_df) > len(df):
        st.info(f"📊 Full dataset available: {len(full_df):,} total records for time period selection")
    
    # Show data density info
    unique_pincodes = df['pin_code'].nunique()
    avg_deliveries_per_pincode = len(df) / unique_pincodes if unique_pincodes > 0 else 0
    st.info(f"📍 Coverage: {unique_pincodes} pincodes | Average {avg_deliveries_per_pincode:.0f} deliveries per pincode")
    
    # Sidebar controls
    st.sidebar.header("📊 Analysis Controls")
    
    # Time period selection for filtering data before analysis
    st.sidebar.markdown("### 📅 Data Time Range")
    
    # Get available months for selection from full dataset
    available_months = sorted(full_df['month'].unique())
    month_options = [str(month) for month in available_months]
    
    # Multi-select for month range
    if len(month_options) > 1:
        # Initialize session state if not exists
        if 'selected_months' not in st.session_state:
            st.session_state.selected_months = [month_options[-1]]
        
        selected_months = st.sidebar.multiselect(
            "Select Months to Include",
            options=month_options,
            default=st.session_state.selected_months,
            help="Choose which months to include in the analysis. Default is current month for faster loading.",
            key="month_multiselect"
        )
        
        # Update session state when selection changes
        st.session_state.selected_months = selected_months
        
        if selected_months:
            # Mark that user has made a selection
            st.session_state.user_selected_months = True
            
            # Filter full dataset to selected months
            df = full_df[full_df['month'].astype(str).isin(selected_months)].copy()
            st.sidebar.success(f"📊 Analyzing {len(df):,} records from {len(selected_months)} month(s)")
            
            # Display selected months in readable format
            month_labels = [get_month_display(m) for m in selected_months]
            if len(month_labels) <= 3:
                st.sidebar.info(f"Selected: {', '.join(month_labels)}")
            else:
                st.sidebar.info(f"Selected: {month_labels[0]} to {month_labels[-1]} ({len(month_labels)} months)")
            
            # Quick selection buttons with session state
            st.sidebar.markdown("**Quick Selection:**")
            col1, col2, col3 = st.sidebar.columns(3)
            with col1:
                if st.button("Current", help="Current month only", key="current_month_btn"):
                    st.session_state.selected_months = [month_options[-1]]
                    st.rerun()
            with col2:
                if st.button("Last 3", help="Last 3 months", key="last_3_months_btn"):
                    st.session_state.selected_months = month_options[-3:] if len(month_options) >= 3 else month_options
                    st.rerun()
            with col3:
                if st.button("All", help="All available months", key="all_months_btn"):
                    st.session_state.selected_months = month_options
                    st.rerun()
        else:
            st.sidebar.error("Please select at least one month")
            return
    else:
        st.sidebar.info(f"Single month available: {get_month_display(month_options[0])}")
    
    # Performance information (removed sampling - use monthly filtering instead)
    if len(df) > 100000:
        st.sidebar.markdown("### ⚡ Performance Note")
        st.sidebar.info(f"💡 Large dataset ({len(df):,} records). Use Time Range selection above to focus on specific months for faster processing.")
    
    # Time period selection
    time_period = st.sidebar.radio(
        "Time Period",
        ['month', 'week'],
        help="Group data by month or week"
    )
    
    # Percentile selection
    selected_percentile = st.sidebar.selectbox(
        "Percentile to Display",
        ['p50', 'p70', 'p90'],
        index=2,
        help="P50 = Median, P70 = 70th percentile, P90 = 90th percentile"
    )
    
    # Period selection with enhanced controls
    periods = df[time_period].unique()
    periods = sorted([str(p) for p in periods])
    
    st.sidebar.markdown("### 📅 Time Period Selection")
    
    if time_period == 'month':
        # Month slider for easy navigation
        if len(periods) > 1:
            st.sidebar.markdown("**Month Navigator:**")
            
            # Time slider
            slider_options = ['All Months'] + periods
            slider_labels = ['All Months'] + [get_month_display(p) for p in periods]
            
            selected_idx = st.sidebar.select_slider(
                "Select Month",
                options=range(len(slider_options)),
                value=0,  # Default to "All Months"
                format_func=lambda x: slider_labels[x],
                help="Slide to navigate through months. Use 'All Months' for overview."
            )
            
            selected_period = slider_options[selected_idx] if selected_idx > 0 else None
            
            # Quick month navigation buttons
            col1, col2, col3 = st.sidebar.columns(3)
            with col1:
                if st.button("⏪ Previous", help="Go to previous month"):
                    if selected_idx > 1:
                        st.rerun()
            with col2:
                if st.button("🏠 Current", help="Go to latest month"):
                    selected_period = periods[-1] if periods else None
            with col3:
                if st.button("Next ⏩", help="Go to next month"):
                    if selected_idx < len(periods):
                        st.rerun()
        else:
            selected_period = periods[0] if periods else None
            # Single period display
            if selected_period:
                st.sidebar.info(f"Single period available: {get_month_display(selected_period)}")
            else:
                st.sidebar.info("No time periods available")
    else:
        # Week selection (keep dropdown for weeks due to more granular data)
        selected_period = st.sidebar.selectbox(
            f"Select {time_period.title()}",
            ['All Periods'] + periods,
            help=f"Choose specific {time_period} or view all periods combined"
        )
        
        if selected_period == 'All Periods':
            selected_period = None
    
    # Calculate percentiles for all tabs
    pincode_percentiles = calculate_pincode_percentiles(df, time_period)
    
    if pincode_percentiles.empty:
        st.error("No pincode data available for analysis. Please check your data or time period selection.")
        return
    
    # Show time period context
    selected_months_display = [get_month_display(str(m)) for m in sorted(df['month'].unique())]
    if len(selected_months_display) <= 3:
        period_context = f"{', '.join(selected_months_display)}"
    else:
        period_context = f"{selected_months_display[0]} to {selected_months_display[-1]} ({len(selected_months_display)} months)"
    
    # Create main analysis tabs
    tab1, tab2 = st.tabs([
        "🌡️ Geographic Heatmap",
        "📊 Performance Summary"
    ])
    
    # Tab 1: Geographic Heatmap (Weather-based)
    with tab1:
        st.markdown(f"### 🌡️ Sub-Pincode Weather Map - {selected_percentile.upper()} Performance")
        st.markdown(f"*Individual delivery points colored by SLA performance - {period_context}*")
        
        # Create and display map
        map_result = create_percentile_map(df, time_period, selected_percentile, selected_period)
        
        if map_result is not None:
            m, _ = map_result
            
            # Add period context
            st.markdown(f"📈 **Analysis Scope**: {len(df):,} deliveries across {len(pincode_percentiles)} pincodes | "
                       f"Date range: {df['date'].min()} to {df['date'].max()}")
            
            # Display the map
            st_folium(m, width=1200, height=600)
            
            # Map usage tips
            st.info("""
            🗺️ **Map Usage Tips:**
            • **Colors** show individual delivery performance (Green=Excellent, Red=Critical)
            • **Intensity** shows delivery concentration (darker = more deliveries)
            • **Hover** pincode boundaries for summary statistics
            • **Zoom in** to see sub-pincode variations and delivery clusters
            • **Dark red house icons** mark delivery hub locations
            """)
    
    # Tab 2: Performance Summary
    with tab2:
        st.markdown(f"### 📊 Performance Overview - {period_context}")
        
        # Filter data by period for analysis (same logic as in create_percentile_map)
        if selected_period:
            if time_period == 'week':
                analysis_df = df[df['week'].astype(str) == selected_period]
            else:
                analysis_df = df[df['month'].astype(str) == selected_period]
        else:
            analysis_df = df
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Pincodes", len(pincode_percentiles))
        
        with col2:
            avg_p50 = pincode_percentiles['p50'].mean()
            st.metric("Average P50", f"{avg_p50:.1f}h")
        
        with col3:
            avg_p70 = pincode_percentiles['p70'].mean()
            st.metric("Average P70", f"{avg_p70:.1f}h")
        
        with col4:
            avg_p90 = pincode_percentiles['p90'].mean()
            st.metric("Average P90", f"{avg_p90:.1f}h")
        
        # Hub and Customer Analysis
        if 'hub' in analysis_df.columns and analysis_df['hub'].notna().any():
            st.markdown("### 🏢 Hub Performance Analysis")
            
            # Create hub-wise summary
            hub_summary = analysis_df.groupby('hub').agg({
                'time_elapsed_hrs': ['count', lambda x: np.percentile(x, 50), lambda x: np.percentile(x, 70), lambda x: np.percentile(x, 90)],
                'customer': lambda x: ', '.join(x.value_counts().head(3).index.tolist()),
                'pin_code': lambda x: f"{x.nunique()} pincodes"
            }).round(1)
            
            hub_summary.columns = ['Order Count', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Top Customers', 'Coverage']
            hub_summary = hub_summary.sort_values('Order Count', ascending=False).reset_index()
            
            # Rename hub column and clean hub names
            hub_summary['Hub'] = hub_summary['hub'].str.replace(' [ BH Micro warehouse ]', '').str.replace('[', '').str.replace(']', '')
            hub_summary = hub_summary.drop('hub', axis=1)
            
            # Reorder columns
            hub_summary = hub_summary[['Hub', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Order Count', 'Coverage', 'Top Customers']]
            
            st.dataframe(hub_summary, use_container_width=True)
            
            # Hub performance metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                best_hub = hub_summary.loc[hub_summary['P90 (hrs)'].idxmin()]
                st.success(f"🏆 **Best Hub P90:** {best_hub['Hub']} - {best_hub['P90 (hrs)']}h")
            with col2:
                worst_hub = hub_summary.loc[hub_summary['P90 (hrs)'].idxmax()]
                st.error(f"🚨 **Worst Hub P90:** {worst_hub['Hub']} - {worst_hub['P90 (hrs)']}h")
            with col3:
                total_hubs = len(hub_summary)
                st.info(f"📍 **Total Hubs:** {total_hubs}")
        
        if 'customer' in analysis_df.columns and analysis_df['customer'].notna().any():
            st.markdown("### 👥 Customer Performance Analysis")
            
            # Create customer-wise summary
            customer_summary = analysis_df.groupby('customer').agg({
                'time_elapsed_hrs': ['count', lambda x: np.percentile(x, 50), lambda x: np.percentile(x, 70), lambda x: np.percentile(x, 90)],
                'hub': lambda x: ', '.join(x.value_counts().head(2).index.tolist()),
                'pin_code': lambda x: f"{x.nunique()} pincodes"
            }).round(1)
            
            customer_summary.columns = ['Order Count', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Main Hubs', 'Coverage']
            customer_summary = customer_summary.sort_values('Order Count', ascending=False).reset_index()
            
            # Clean hub names in Main Hubs column
            customer_summary['Main Hubs'] = customer_summary['Main Hubs'].str.replace(' [ BH Micro warehouse ]', '').str.replace('[', '').str.replace(']', '')
            
            # Reorder columns
            customer_summary = customer_summary[['customer', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Order Count', 'Coverage', 'Main Hubs']]
            customer_summary.columns = ['Customer', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Order Count', 'Coverage', 'Main Hubs']
            
            st.dataframe(customer_summary, use_container_width=True)
            
            # Customer performance metrics  
            col1, col2, col3 = st.columns(3)
            with col1:
                best_customer = customer_summary.loc[customer_summary['P90 (hrs)'].idxmin()]
                st.success(f"🏆 **Best Customer P90:** {best_customer['Customer']} - {best_customer['P90 (hrs)']}h")
            with col2:
                worst_customer = customer_summary.loc[customer_summary['P90 (hrs)'].idxmax()]
                st.error(f"🚨 **Worst Customer P90:** {worst_customer['Customer']} - {worst_customer['P90 (hrs)']}h")
            with col3:
                total_customers = len(customer_summary)
                st.info(f"👥 **Total Customers:** {total_customers}")
        
        # Pincode Data table
        st.markdown("### 📋 Pincode Performance Data")
        
        # Prepare pincode display data
        display_data = pincode_percentiles.copy()
        
        # Format for display - only include columns that exist
        cols_to_show = ['pin_code', 'period', 'p50', 'p70', 'p90', 'count']
        if 'customers' in display_data.columns:
            cols_to_show.append('customers')
        if 'hubs' in display_data.columns:
            cols_to_show.append('hubs')
        
        display_data = display_data[cols_to_show].copy()
        display_data['p50'] = display_data['p50'].round(1)
        display_data['p70'] = display_data['p70'].round(1)
        display_data['p90'] = display_data['p90'].round(1)
        
        col_names = ['Pincode', 'Period', 'P50 (hrs)', 'P70 (hrs)', 'P90 (hrs)', 'Order Count']
        if 'customers' in cols_to_show:
            col_names.append('Top Customers')
        if 'hubs' in cols_to_show:
            col_names.append('Serving Hubs')
        
        display_data.columns = col_names
        
        # Sort by order count (highest volume first)
        display_data_sorted = display_data.sort_values('Order Count', ascending=False)
        st.dataframe(display_data_sorted, use_container_width=True)
        
        # Data export option
        csv = display_data_sorted.to_csv(index=False)
        st.download_button(
            label="📥 Download Pincode Data as CSV",
            data=csv,
            file_name=f"sla_analysis_{period_context.replace(' ', '_').replace(',', '_')}.csv",
            mime="text/csv"
        )

if __name__ == "__main__":
    main()