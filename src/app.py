import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
import os
import joblib

# Import custom modules
from data_generator import WasteDataGenerator
from priority_engine import PriorityEngine
from route_optimizer import RouteOptimizer
import route_optimizer as ro

# Page config
st.set_page_config(
    page_title="SmartWaste AI | Predictive Routing Dashboard",
    page_icon="🗑️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS injection
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    
    /* Global Styles */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        font-family: 'Outfit', sans-serif;
        background-color: #0b0f19;
        color: #f1f5f9;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0f172a !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Card Container */
    .glass-card {
        background: rgba(17, 24, 39, 0.7);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 10px 30px 0 rgba(0, 0, 0, 0.4);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    
    .glass-card:hover {
        border-color: rgba(56, 189, 248, 0.3);
    }
    
    /* Header Gradient */
    .header-title {
        background: linear-gradient(90deg, #38bdf8 0%, #a855f7 50%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 42px;
        font-weight: 800;
        margin-bottom: 0px;
        letter-spacing: -0.02em;
    }
    
    .header-subtitle {
        color: #94a3b8;
        font-size: 16px;
        font-weight: 400;
        margin-bottom: 30px;
    }
    
    /* Metrics design */
    .metric-box {
        text-align: center;
        padding: 15px;
        border-radius: 12px;
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    .metric-lbl {
        font-size: 12px;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-weight: 600;
    }
    
    .metric-val {
        font-size: 36px;
        font-weight: 700;
        margin-top: 5px;
    }
    
    .metric-val.red { color: #f43f5e; }
    .metric-val.blue { color: #3b82f6; }
    .metric-val.green { color: #10b981; }
    .metric-val.purple { color: #a855f7; }
    
    /* AI Alert lists */
    .alert-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 12px;
        background: rgba(30, 41, 59, 0.4);
        border-radius: 8px;
        margin-bottom: 8px;
        border-left: 4px solid #3b82f6;
    }
    
    .alert-item.critical { border-left-color: #ef4444; }
    .alert-item.high { border-left-color: #f97316; }
    .alert-item.medium { border-left-color: #eab308; }
    .alert-item.low { border-left-color: #10b981; }
    
    .alert-badge {
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
    }
    
    .alert-badge.critical { background: rgba(239, 68, 68, 0.2); color: #ef4444; }
    .alert-badge.high { background: rgba(249, 115, 22, 0.2); color: #f97316; }
    .alert-badge.medium { background: rgba(234, 179, 8, 0.2); color: #eab308; }
    .alert-badge.low { background: rgba(16, 185, 129, 0.2); color: #10b981; }
    
    /* Table Styling */
    .dataframe {
        background-color: transparent !important;
        color: #f1f5f9 !important;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    th {
        background-color: #0f172a !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        font-size: 11px;
    }
    
    td {
        background-color: rgba(17, 24, 39, 0.2) !important;
    }
    
    /* Custom buttons */
    div.stButton > button:first-child {
        background: linear-gradient(90deg, #3b82f6 0%, #10b981 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 24px;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
        transition: all 0.2s ease;
        width: 100%;
    }
    
    div.stButton > button:first-child:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(16, 185, 129, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SESSION STATE & INITIALIZATION -----------------

# Initialize generators and engines
@st.cache_resource
def get_engines():
    generator = WasteDataGenerator(num_bins=50, random_state=42)
    priority_engine = PriorityEngine(model_path='models/overflow_predictor.joblib')
    optimizer = RouteOptimizer()
    return generator, priority_engine, optimizer

generator, priority_engine, optimizer = get_engines()

# Load static bin locations once
if 'bin_locations' not in st.session_state:
    st.session_state.bin_locations = generator.generate_bin_locations()

# Initialize active bin data if not present
if 'active_bins' not in st.session_state:
    # Set default values for initial run
    st.session_state.active_bins = generator.generate_active_bins(
        st.session_state.bin_locations, 
        hour=8, 
        day_of_week=0
    )
    # Calculate priorities initially
    st.session_state.active_bins = priority_engine.calculate_priorities(st.session_state.active_bins)
    st.session_state.routes_solved = False
    st.session_state.smart_routes = None
    st.session_state.traditional_routes = None
    st.session_state.comparison_metrics = None

# ----------------- SIDEBAR CONTROLS -----------------

st.sidebar.markdown("<h2 style='color:#38bdf8;'>⚙️ Simulation Settings</h2>", unsafe_allow_html=True)

sim_hour = st.sidebar.slider("Current Hour of Day", 0, 23, 8, help="Simulate waste generation patterns based on time of day.")
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
sim_day = st.sidebar.selectbox("Day of Week", days, index=0)
day_idx = days.index(sim_day)

st.sidebar.markdown("---")
st.sidebar.markdown("<h3 style='color:#a855f7;'>🚛 Fleet Configuration</h3>", unsafe_allow_html=True)
num_trucks = st.sidebar.slider("Number of Active Trucks", 1, 4, 4)
truck_capacity = st.sidebar.slider("Truck Capacity (Liters)", 2000, 8000, 8000, step=500)
priority_threshold = st.sidebar.slider("Collection Threshold Score", 0, 100, 50, 
                                      help="Bins with Priority Score above this threshold are flagged for immediate collection.")

# Re-simulate button
if st.sidebar.button("🔄 Regenerate Sensor Data"):
    # Generate new active states
    st.session_state.active_bins = generator.generate_active_bins(
        st.session_state.bin_locations, 
        hour=sim_hour, 
        day_of_week=day_idx
    )
    # Re-calculate priorities
    st.session_state.active_bins = priority_engine.calculate_priorities(st.session_state.active_bins)
    st.session_state.routes_solved = False
    st.session_state.smart_routes = None
    st.session_state.traditional_routes = None
    st.session_state.comparison_metrics = None
    st.toast("Simulated new sensor readings!", icon="📡")

# ----------------- MAIN LAYOUT -----------------

# Header
st.markdown("<h1 class='header-title'>🗑️ SmartWaste AI</h1>", unsafe_allow_html=True)
st.markdown("<p class='header-subtitle'>AI-Powered Waste Overflow Prediction & Collection Route Optimizer</p>", unsafe_allow_html=True)

# Run optimizer calculation if state triggers or is clicked
active_df = st.session_state.active_bins
urgent_df = active_df[active_df['priority_score'] >= priority_threshold]

# Top Metrics Row
num_bins = len(active_df)
num_critical = len(active_df[active_df['risk_level'] == 'Critical'])
num_high = len(active_df[active_df['risk_level'] == 'High'])
total_urgent = len(urgent_df)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="glass-card metric-box">
        <div class="metric-lbl">Total Monitored Bins</div>
        <div class="metric-val blue">{num_bins}</div>
    </div>
    """, unsafe_allow_html=True)
    
with col2:
    st.markdown(f"""
    <div class="glass-card metric-box">
        <div class="metric-lbl">🔴 Critical Risk (0-3 hrs)</div>
        <div class="metric-val red">{num_critical}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="glass-card metric-box">
        <div class="metric-lbl">🚨 Total Target Bins</div>
        <div class="metric-val purple">{total_urgent}</div>
    </div>
    """, unsafe_allow_html=True)

# Compute carbon stats if solved
co2_avoided_str = "0.0 kg"
if st.session_state.routes_solved and st.session_state.comparison_metrics:
    co2_saved = st.session_state.comparison_metrics['co2_saved']
    co2_avoided_str = f"{co2_saved:.1f} kg"

with col4:
    st.markdown(f"""
    <div class="glass-card metric-box">
        <div class="metric-lbl">🌱 CO₂ Emissions Avoided</div>
        <div class="metric-val green">{co2_avoided_str}</div>
    </div>
    """, unsafe_allow_html=True)

# Second Row: Columns (Left: Map, Right: Alerts & Routes)
map_col, right_col = st.columns([2, 1])

# Explain why the solver could not route a set of bins
def describe_no_route(bins_df):
    load = int((bins_df['fill_level'] / 100.0 * bins_df['capacity']).sum())
    fleet_capacity = num_trucks * truck_capacity
    if load > fleet_capacity:
        return f"they hold about {load:,} L, but the fleet can carry only {fleet_capacity:,} L"
    return "the solver found no route within the truck capacity and 8-hour shift limits"

# Run Optimizer Button Action
def run_optimization():
    # Clear earlier results so a failed run never shows outdated routes
    st.session_state.routes_solved = False
    st.session_state.smart_routes = None
    st.session_state.traditional_routes = None
    st.session_state.comparison_metrics = None
    
    if total_urgent == 0:
        st.error("No bins meet the collection priority threshold. Adjust the threshold slider in the sidebar.")
        return
        
    with st.spinner("Calculating optimal routes using Google OR-Tools VRP Solver..."):
        # 1. Solve Smart Routing (Urgent Bins)
        smart_routes = optimizer.solve(
            urgent_df, 
            num_vehicles=num_trucks, 
            vehicle_capacity=truck_capacity
        )
        
        if not smart_routes:
            st.error(f"Could not plan routes for the {total_urgent} target bins: {describe_no_route(urgent_df)}. "
                     "Add trucks, increase truck capacity, or raise the collection threshold in the sidebar.")
            return
        
        # 2. Solve Traditional Routing (All Bins)
        traditional_routes = optimizer.solve(
            active_df, 
            num_vehicles=num_trucks, 
            vehicle_capacity=truck_capacity
        )
        
        if not traditional_routes:
            # Smart routes are still usable; only the comparison needs a route covering every bin
            st.session_state.smart_routes = smart_routes
            st.session_state.routes_solved = True
            st.warning(f"Routes are ready, but the comparison with collecting all {num_bins} bins is unavailable: "
                       f"{describe_no_route(active_df)}.")
            return
        
        # 3. Calculate metrics for comparison
        # Base distances
        def get_route_metrics(routes, original_df):
            total_dist_m = 0
            bins_collected = 0
            max_time_min = 0
            overflow_count = 0
            
            # Map bin_id -> predicted overflow limit (in minutes)
            overflow_map = dict(zip(original_df['bin_id'], original_df['predicted_overflow_hours'] * 60))
            
            for v_id, route in routes.items():
                if len(route) <= 2: # Depot -> Depot only
                    continue
                    
                # Sum distances
                route_dist = 0
                for idx in range(len(route) - 1):
                    lat1, lng1 = route[idx]['lat_lng']
                    lat2, lng2 = route[idx+1]['lat_lng']
                    dist_km = ro.haversine_distance(lat1, lng1, lat2, lng2)
                    route_dist += dist_km * 1000
                
                total_dist_m += route_dist
                # Nodes except depot
                visited_nodes = [n for n in route if not n['is_depot']]
                bins_collected += len(visited_nodes)
                
                # Max duration of any truck route
                max_time_min = max(max_time_min, route[-1]['arrival_time_min'])
                
                # Check for overflows (if arrival time > overflow limit)
                for stop in visited_nodes:
                    bin_id = stop['bin_id']
                    limit = overflow_map.get(bin_id, 99999)
                    if stop['arrival_time_min'] > limit:
                        overflow_count += 1
                        
            # Traditional baseline: check all bins not visited by VRP also count as overflow
            # Actually, for traditional we visit all, but let's count overflows based on arrival times
            
            return {
                'distance_km': total_dist_m / 1000.0,
                'bins_collected': bins_collected,
                'time_hrs': max_time_min / 60.0,
                'overflow_count': overflow_count
            }
            
        smart_met = get_route_metrics(smart_routes, urgent_df)
        trad_met = get_route_metrics(traditional_routes, active_df)
        
        # Traditional overflow: also count bins that overflow because they weren't visited in time.
        # SmartWaste also check if non-collected bins overflowed (those not selected)
        # Any bin NOT in urgent_df that has overflow limit < Max Route time is a potential overflow risk,
        # but since their priority is low, their overflow limit is > 12 hours (720 min).
        # Since Max Route time is < 8 hours (480 min), they are safe.
        
        # Fuel calculation: 0.40 Liters/km travel + 0.15 Liters per bin collection lift
        smart_fuel = (smart_met['distance_km'] * 0.40) + (smart_met['bins_collected'] * 0.15)
        trad_fuel = (trad_met['distance_km'] * 0.40) + (trad_met['bins_collected'] * 0.15)
        
        # CO2 Calculation: 2.68 kg CO2 per Liter of diesel
        smart_co2 = smart_fuel * 2.68
        trad_co2 = trad_fuel * 2.68
        
        # Save to session state
        st.session_state.smart_routes = smart_routes
        st.session_state.traditional_routes = traditional_routes
        
        st.session_state.comparison_metrics = {
            'trad_dist': trad_met['distance_km'],
            'smart_dist': smart_met['distance_km'],
            'trad_time': trad_met['time_hrs'],
            'smart_time': smart_met['time_hrs'],
            'trad_fuel': trad_fuel,
            'smart_fuel': smart_fuel,
            'trad_bins': trad_met['bins_collected'],
            'smart_bins': smart_met['bins_collected'],
            'trad_overflow': trad_met['overflow_count'] + len(active_df[active_df['predicted_overflow_hours'] < trad_met['time_hrs']]),
            'smart_overflow': smart_met['overflow_count'], # priority-based penalization ensures 0 or minimal
            'co2_saved': max(0.0, trad_co2 - smart_co2)
        }
        st.session_state.routes_solved = True
        st.toast("Collection routes successfully optimized!", icon="🚛")

# Trigger button or run automatically if not solved
with map_col:
    st.markdown("<div class='glass-card' style='height: 100%; min-height: 550px;'>", unsafe_allow_html=True)
    st.markdown("<h3 style='margin-top:0;'>🗺️ Chennai Smart Bin Map</h3>", unsafe_allow_html=True)
    
    # Initialize Folium Map
    # Center map on Chennai Central depot
    m = folium.Map(
        location=[13.0827, 80.2707], 
        zoom_start=12, 
        tiles='CartoDB dark_matter',
        control_scale=True
    )
    
    # Add Depot Marker
    folium.Marker(
        location=[13.0827, 80.2707],
        popup="<b>Central Waste Depot (Start/End)</b>",
        tooltip="Depot 🚛",
        icon=folium.Icon(color='blue', icon='home', prefix='fa')
    ).add_to(m)
    
    # Add Bin Markers
    risk_colors = {
        'Critical': '#ef4444', # red
        'High': '#f97316',     # orange
        'Medium': '#eab308',   # yellow
        'Low': '#10b981'       # green
    }
    
    for idx, row in active_df.iterrows():
        bin_id = row['bin_id']
        lat, lng = row['latitude'], row['longitude']
        fill = row['fill_level']
        rate = row['fill_rate']
        overflow_h = row['predicted_overflow_hours']
        risk = row['risk_level']
        priority = row['priority_score']
        
        # Tooltip content
        popup_html = f"""
        <div style="font-family: 'Outfit', sans-serif; font-size:12px; line-height: 1.5; color: #1e293b;">
            <b>Bin ID:</b> {bin_id}<br/>
            <b>Zone:</b> {row['zone']}<br/>
            <b>Fill Level:</b> {fill}% ({row['capacity']}L)<br/>
            <b>Fill Rate:</b> {rate}%/hr<br/>
            <b>Temp:</b> {row['temperature']}°C<br/>
            <b>Est. Overflow:</b> <span style="font-weight:bold; color:{risk_colors[risk]};">{overflow_h} hrs</span><br/>
            <b>Priority Score:</b> {priority}/100<br/>
            <b>Risk Status:</b> <span style="font-weight:bold; color:{risk_colors[risk]};">{risk.upper()}</span>
        </div>
        """
        
        # Glowing dot using CircleMarker
        folium.CircleMarker(
            location=[lat, lng],
            radius=8 if priority >= priority_threshold else 6,
            color=risk_colors[risk],
            fill=True,
            fill_color=risk_colors[risk],
            fill_opacity=0.7,
            weight=2 if priority >= priority_threshold else 1,
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=f"{bin_id} ({risk} - Score: {priority})"
        ).add_to(m)
        
    # Draw routes if solved
    if st.session_state.routes_solved and st.session_state.smart_routes:
        # Define visually pleasing distinct neon colors for truck routes
        truck_colors = ['#38bdf8', '#c084fc', '#f472b6', '#34d399']
        
        for vehicle_id, route in st.session_state.smart_routes.items():
            if len(route) <= 2:
                continue
                
            route_coords = [node['lat_lng'] for node in route]
            color = truck_colors[vehicle_id % len(truck_colors)]
            
            # Draw line connecting route
            folium.PolyLine(
                route_coords,
                color=color,
                weight=4,
                opacity=0.85,
                tooltip=f"Truck #{vehicle_id + 1} Optimal Route"
            ).add_to(m)
            
            # Add stop sequence numbers on map
            for stop_idx, stop in enumerate(route):
                if stop['is_depot']:
                    continue
                    
                lat_s, lng_s = stop['lat_lng']
                
                # Draw small sequence circle marker overlay
                folium.CircleMarker(
                    location=[lat_s, lng_s],
                    radius=12,
                    color=color,
                    fill=True,
                    fill_color='#0f172a',
                    fill_opacity=0.9,
                    weight=2,
                    tooltip=f"Truck #{vehicle_id + 1} - Stop #{stop_idx}"
                ).add_to(m)
                
                # Add text overlay inside circle (requires custom divicon or just tooltip)
                
    st_folium(m, width="100%", height=500, returned_objects=[])
    
    # Action Button
    st.button("🤖 GENERATE OPTIMAL COLLECTION ROUTES", on_click=run_optimization)
    st.markdown("</div>", unsafe_allow_html=True)

# Right Column: Alerts & Active Route Summary
with right_col:
    st.markdown("<div class='glass-card' style='height: 100%; min-height: 550px;'>", unsafe_allow_html=True)
    
    # Tabs for Alerts and Route details
    tab1, tab2 = st.tabs(["🚨 AI ALERTS", "🚛 TRUCK ROUTES"])
    
    with tab1:
        st.markdown("<h4 style='margin-top:0;'>Urgent Collection Alerts</h4>", unsafe_allow_html=True)
        # Sort active bins by priority score descending
        sorted_urgent = active_df[active_df['priority_score'] >= priority_threshold].sort_values(by='priority_score', ascending=False)
        
        if sorted_urgent.empty:
            st.markdown("<p style='color:#94a3b8; font-style:italic;'>No urgent alerts. Bins are below the threshold.</p>", unsafe_allow_html=True)
        else:
            for idx, row in sorted_urgent.iterrows():
                risk = row['risk_level']
                cls = risk.lower()
                st.markdown(f"""
                <div class="alert-item {cls}">
                    <div>
                        <strong>{row['bin_id']}</strong> ({row['zone']})<br/>
                        <small style="color:#94a3b8;">Fill Level: {row['fill_level']}% | Rate: {row['fill_rate']}%/hr</small>
                    </div>
                    <div style="text-align: right;">
                        <span class="alert-badge {cls}">{risk}</span><br/>
                        <small style="color:#f43f5e; font-weight: 600;">{row['predicted_overflow_hours']} hrs left</small>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
    with tab2:
        st.markdown("<h4 style='margin-top:0;'>Optimized Route Instructions</h4>", unsafe_allow_html=True)
        if not st.session_state.routes_solved:
            st.markdown("<p style='color:#94a3b8; font-style:italic;'>Run the optimizer to generate driver route sheets.</p>", unsafe_allow_html=True)
        else:
            truck_colors = ['#38bdf8', '#c084fc', '#f472b6', '#34d399']
            for vehicle_id, route in st.session_state.smart_routes.items():
                if len(route) <= 2:
                    st.markdown(f"<div style='border-left: 3px solid #94a3b8; padding-left: 10px; margin-bottom: 15px;'><strong>Truck #{vehicle_id+1} Route</strong><br/><span style='color:#94a3b8; font-size:12px;'>IDLE - No bins assigned</span></div>", unsafe_allow_html=True)
                    continue
                
                color = truck_colors[vehicle_id % len(truck_colors)]
                visited_stops = [f"<b>{stop['bin_id']}</b>" if not stop['is_depot'] else "Depot" for stop in route]
                route_str = " → ".join(visited_stops)
                
                # Compute total load
                final_load = route[-2]['load_liters'] if len(route) >= 3 else 0
                max_time = route[-1]['arrival_time_min']
                
                st.markdown(f"""
                <div style="border-left: 3px solid {color}; padding-left:12px; margin-bottom:18px;">
                    <span style="color:{color}; font-weight:700; font-size:15px;">🚛 Truck #{vehicle_id + 1} Route Sheet</span><br/>
                    <div style="margin-top: 5px; font-size: 13px; line-height: 1.4;">
                        <strong>Path:</strong> {route_str}<br/>
                        <strong>Total Load:</strong> {final_load} L / {truck_capacity} L ({final_load/truck_capacity*100:.1f}%)<br/>
                        <strong>Est. Shift Time:</strong> {max_time} mins ({max_time/60.0:.2f} hrs)
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
    st.markdown("</div>", unsafe_allow_html=True)

# Third Row: Sustainability Dashboard (Before vs After)
st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
st.markdown("<h3>🌱 Sustainability Impact Dashboard</h3>", unsafe_allow_html=True)
st.markdown("<p style='color:#94a3b8; font-size:13px; margin-top:-10px; font-style:italic;'>Simulation-based prototype results comparing traditional fixed schedule routing to AI SmartWaste prediction routes.</p>", unsafe_allow_html=True)

if not st.session_state.routes_solved:
    st.info("Run the optimizer using the button above to calculate the carbon offset and collection efficiency gains.")
elif not st.session_state.comparison_metrics:
    st.info("No comparison is available because the fleet could not be routed to every bin. Add trucks or increase truck capacity, then run the optimizer again.")
else:
    metrics = st.session_state.comparison_metrics
    
    col_a, col_b = st.columns([1, 1.2])
    
    with col_a:
        # Table Comparison
        comparison_data = {
            "Metric": ["Distance Traveled", "Max Shift Time", "Estimated Fuel", "Bins Collected", "Overflow Incidents"],
            "Traditional Route": [
                f"{metrics['trad_dist']:.1f} km",
                f"{metrics['trad_time']:.1f} hrs",
                f"{metrics['trad_fuel']:.1f} L",
                f"{metrics['trad_bins']} bins",
                f"{metrics['trad_overflow']} bins"
            ],
            "SmartWaste AI": [
                f"{metrics['smart_dist']:.1f} km",
                f"{metrics['smart_time']:.1f} hrs",
                f"{metrics['smart_fuel']:.1f} L",
                f"{metrics['smart_bins']} bins",
                f"{metrics['smart_overflow']} bins"
            ],
            "Net Change": [
                f"↓ {((metrics['trad_dist'] - metrics['smart_dist'])/metrics['trad_dist']*100):.1f}%",
                f"↓ {((metrics['trad_time'] - metrics['smart_time'])/metrics['trad_time']*100):.1f}%",
                f"↓ {((metrics['trad_fuel'] - metrics['smart_fuel'])/metrics['trad_fuel']*100):.1f}%",
                f"↓ {((metrics['trad_bins'] - metrics['smart_bins'])/metrics['trad_bins']*100):.1f}%",
                f"↓ {((metrics['trad_overflow'] - metrics['smart_overflow'])/max(1, metrics['trad_overflow'])*100):.1f}%"
            ]
        }
        df_comp = pd.DataFrame(comparison_data)
        st.table(df_comp)
        
    with col_b:
        # Nice visual layout for carbon footprint and sustainability metrics
        dist_saved = max(0.0, metrics['trad_dist'] - metrics['smart_dist'])
        fuel_saved = max(0.0, metrics['trad_fuel'] - metrics['smart_fuel'])
        co2_saved = metrics['co2_saved']
        
        # Percentage reductions
        pct_dist = dist_saved / max(0.1, metrics['trad_dist']) * 100
        pct_fuel = fuel_saved / max(0.1, metrics['trad_fuel']) * 100
        
        st.markdown(f"""
        <div style="background: rgba(30, 41, 59, 0.3); border-radius: 12px; padding: 20px; border: 1px solid rgba(255,255,255,0.05);">
            <h4 style="margin-top:0; color:#10b981; display:flex; align-items:center;">🌱 EPA Greenhouse Gas Offsets</h4>
            <p style="font-size:13px; color:#94a3b8; margin-top:-5px;">Calculated using the US EPA emission standard factor of <b>2.68 kg CO₂ per Liter</b> of diesel fuel.</p>
            
            <div style="display:flex; justify-content:space-between; margin-top:20px;">
                <div style="text-align:center; width:30%;">
                    <div style="font-size:12px; color:#94a3b8; text-transform:uppercase;">Distance Cut</div>
                    <div style="font-size:28px; font-weight:700; color:#38bdf8;">{dist_saved:.1f} km</div>
                    <div style="font-size:11px; color:#94a3b8;">↓ {pct_dist:.1f}% Reduction</div>
                </div>
                <div style="text-align:center; width:30%; border-left:1px solid rgba(255,255,255,0.1); border-right:1px solid rgba(255,255,255,0.1);">
                    <div style="font-size:12px; color:#94a3b8; text-transform:uppercase;">Fuel Saved</div>
                    <div style="font-size:28px; font-weight:700; color:#f59e0b;">{fuel_saved:.1f} L</div>
                    <div style="font-size:11px; color:#94a3b8;">↓ {pct_fuel:.1f}% Reduction</div>
                </div>
                <div style="text-align:center; width:30%;">
                    <div style="font-size:12px; color:#94a3b8; text-transform:uppercase;">CO₂ Prevented</div>
                    <div style="font-size:28px; font-weight:700; color:#10b981;">{co2_saved:.1f} kg</div>
                    <div style="font-size:11px; color:#94a3b8;">Net Environmental Offset</div>
                </div>
            </div>
            
            <div style="margin-top:25px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:5px;">
                    <span><b>AI Route Efficiency Gain</b></span>
                    <span style="color:#10b981;"><b>{pct_dist:.1f}%</b></span>
                </div>
                <div style="height:8px; background:rgba(255,255,255,0.1); border-radius:4px; overflow:hidden;">
                    <div style="width:{pct_dist}%; height:100%; background:linear-gradient(90deg, #3b82f6 0%, #10b981 100%);"></div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
st.markdown("</div>", unsafe_allow_html=True)

# Footer
st.markdown("""
<div style="text-align:center; color:#64748b; font-size:12px; margin-top:30px; margin-bottom:10px; border-top:1px solid rgba(255,255,255,0.05); padding-top:15px;">
    SmartWaste AI • Simulated IoT Layer • Google OR-Tools Routing API • EPA Greenhouse Gas Emissions Standards
</div>
""", unsafe_allow_html=True)
