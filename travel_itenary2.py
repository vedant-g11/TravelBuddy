import streamlit as st
import os
import json
import requests
from datetime import datetime, timedelta
from groq import Groq
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Travel Buddy",
    page_icon="✈️",
    layout="wide"
)

# --- LOAD API KEY and INITIALIZE GROQ CLIENT ---
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    st.error("GROQ_API_KEY is not set. Please add it to your .env file.")
    st.stop()
client = Groq(api_key=groq_api_key)

# --- SESSION STATE INITIALIZATION ---
if 'suggestions' not in st.session_state:
    st.session_state.suggestions = None
if 'user_inputs' not in st.session_state:
    st.session_state.user_inputs = {}
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None
if 'current_experience' not in st.session_state:
    st.session_state.current_experience = ""
if 'outbound_flights_data' not in st.session_state:
    st.session_state.outbound_flights_data = None
if 'hotels_data' not in st.session_state:
    st.session_state.hotels_data = None
if 'return_flights_data' not in st.session_state:
    st.session_state.return_flights_data = None
if 'show_results' not in st.session_state:
    st.session_state.show_results = False
if 'flights_page' not in st.session_state:
    st.session_state.flights_page = 1
if 'hotels_page' not in st.session_state:
    st.session_state.hotels_page = 1
if 'return_flights_page' not in st.session_state:
    st.session_state.return_flights_page = 1
# ADDED: Session state to manage the selected mode
if 'app_mode' not in st.session_state:
    st.session_state.app_mode = "Plan a Trip"
# ADDED: Session state for Travel Guide chat messages
if 'guide_messages' not in st.session_state:
    st.session_state.guide_messages = [
        {"role": "assistant", "content": "Hello! 👋 I'm your AI Travel Guide. Where in the world are you dreaming of today? Ask me about any destination!"}
    ]


# --- DATA DICTIONARIES (for Trip Planner) ---
all_indian_airports = {
    "Port Blair": "IXZ", "Kadapa": "CDP", "Kurnool": "KJB", "Puttaparthi": "PUT", "Rajahmundry": "RJA", "Tirupati": "TIR",
    "Vijayawada": "VGA", "Itanagar": "HGI", "Pasighat": "IXT", "Tezu": "TEI", "Ziro": "ZER", "Dibrugarh": "DIB",
    "Jorhat": "JRH", "Lakhimpur": "IXI", "Rupsi": "RUP", "Silchar": "IXS", "Tezpur": "TEZ", "Darbhanga": "DBR",
    "Patna": "PAT", "Chandigarh": "IXC", "Bilaspur": "PAB", "Jagdalpur": "JGB", "Raipur": "RPR", "Diu": "DIU",
    "New Delhi": "DEL", "Delhi": "DEL", "Goa": "GOX", "Mopa": "GOX", "Bhavnagar": "BHU", "Bhuj": "BHJ", "Jamnagar": "JGA", "Kandla": "IXY",
    "Porbandar": "PBD", "Rajkot": "RAJ", "Surat": "STV", "Vadodara": "BDQ", "Hisar": "HSS", "Dharamshala": "DHM",
    "Kullu": "KUU", "Shimla": "SLV", "Jammu": "IXJ", "Srinagar": "SXR", "Deoghar": "DGH", "Jamshedpur": "IXW",
    "Ranchi": "IXR", "Ballari": "BEP", "Belagavi": "IXG", "Bengaluru": "BLR", "Bangalore": "BLR", "Bidar": "IXX", "Hubballi": "HBX",
    "Kalaburagi": "GBI", "Mysuru": "MYQ", "Shivamogga": "RQY", "Kozhikode": "CCJ", "Thiruvananthapuram": "TRV", "Kochi": "COK",
    "Leh": "IXL", "Agatti Island": "AGX", "Bhopal": "BHO", "Gwalior": "GWL", "Indore": "IDR", "Jabalpur": "JLR",
    "Khajuraho": "HJR", "Rewa": "REW", "Aurangabad": "IXU", "Jalgaon": "JLG", "Kolhapur": "KLH", "Mumbai": "BOM",
    "Nanded": "NDC", "Nashik": "ISK", "Pune": "PNQ", "Shirdi": "SAG", "Sindhudurg": "SDW", "Imphal": "IMF",
    "Shillong": "SHL", "Aizawl": "AJL", "Dimapur": "DMU", "Bhubaneswar": "BBI", "Jharsuguda": "JRG",
    "Rourkela": "RRK", "Puducherry": "PNY", "Adampur": "AIP", "Bathinda": "BUP", "Ludhiana": "LUH",
    "Pathankot": "IXP", "Bikaner": "BKB", "Jaipur": "JAI", "Jaisalmer": "JSA", "Jodhpur": "JDH",
    "Kishangarh": "KQH", "Udaipur": "UDR", "Gangtok": "PYG", "Chennai": "MAA", "Coimbatore": "CJB",
    "Madurai": "IXM", "Salem": "SXV", "Thoothukudi": "TCR", "Tiruchirappalli": "TRZ", "Hyderabad": "HYD",
    "Agartala": "IXA", "Agra": "AGR", "Ayodhya": "AYJ", "Bareilly": "BEK", "Ghaziabad": "HDX",
    "Gorakhpur": "GOP", "Kanpur": "KNU", "Lucknow": "LKO", "Prayagraj": "IXD", "Varanasi": "VNS",
    "Dehradun": "DED", "Pantnagar": "PGH", "Pithoragarh": "NNS", "Bagdogra": "IXB", "Durgapur": "RDP", "Kolkata": "CCU"
}

airport_coordinates = {
    'Port Blair': (11.6416, 92.7303), 'Kadapa': (14.47, 78.82), 'Kurnool': (15.70, 78.02), 'Puttaparthi': (14.15, 77.78), 'Rajahmundry': (17.11, 81.82), 'Tirupati': (13.63, 79.54), 'Vijayawada': (16.53, 80.79), 'Itanagar': (27.10, 93.62), 'Pasighat': (28.06, 95.34), 'Tezu': (27.94, 96.13), 'Ziro': (27.60, 93.83), 'Dibrugarh': (27.48, 95.01), 'Jorhat': (26.73, 94.17), 'Lakhimpur': (27.23, 94.10), 'Rupsi': (26.14, 89.92), 'Silchar': (24.91, 92.97), 'Tezpur': (26.69, 92.78), 'Darbhanga': (26.10, 85.91), 'Patna': (25.59, 85.08), 'Chandigarh': (30.67, 76.78), 'Bilaspur': (22.10, 82.12), 'Jagdalpur': (19.08, 82.04), 'Raipur': (21.18, 81.74), 'Diu': (20.71, 70.92), 'New Delhi': (28.56, 77.10), 'Delhi': (28.56, 77.10), 'Mopa': (15.74, 73.86), 'Bhavnagar': (21.75, 72.18), 'Bhuj': (23.28, 69.67), 'Jamnagar': (22.46, 70.01), 'Kandla': (23.11, 70.10), 'Porbandar': (21.64, 69.65), 'Rajkot': (22.30, 70.78), 'Surat': (21.11, 72.74), 'Vadodara': (22.33, 73.22), 'Hisar': (29.18, 75.76), 'Dharamshala': (32.16, 76.26), 'Kullu': (31.87, 77.15), 'Shimla': (31.08, 77.06), 'Jammu': (32.68, 74.83), 'Srinagar': (33.98, 74.77), 'Deoghar': (24.49, 86.69), 'Jamshedpur': (22.81, 86.17), 'Ranchi': (23.31, 85.32), 'Ballari': (15.15, 76.88), 'Belagavi': (15.85, 74.61), 'Bengaluru': (13.19, 77.70), 'Bangalore': (13.19, 77.70), 'Bidar': (17.90, 77.48), 'Hubballi': (15.36, 75.08), 'Kalaburagi': (17.30, 76.95), 'Mysuru': (12.23, 76.65), 'Shivamogga': (14.06, 75.64), 'Kozhikode': (11.13, 75.95), 'Thiruvananthapuram': (8.48, 76.92), 'Kochi': (10.15, 76.39), 'Leh': (34.13, 77.54), 'Agatti Island': (10.86, 72.17), 'Bhopal': (23.28, 77.33), 'Gwalior': (26.29, 78.22), 'Indore': (22.72, 75.80), 'Jabalpur': (23.17, 80.05), 'Khajuraho': (24.81, 79.91), 'Rewa': (24.53, 81.29), 'Aurangabad': (19.86, 75.39), 'Jalgaon': (20.99, 75.60), 'Kolhapur': (16.66, 74.28), 'Mumbai': (19.08, 72.86), 'Nanded': (19.18, 77.31), 'Nashik': (20.12, 73.90), 'Pune': (18.57, 73.91), 'Shirdi': (19.69, 74.37), 'Sindhudurg': (15.90, 73.66), 'Imphal': (24.76, 93.89), 'Shillong': (25.70, 91.97), 'Aizawl': (23.74, 92.80), 'Dimapur': (25.88, 93.77), 'Bhubaneswar': (20.25, 85.81), 'Jharsuguda': (21.90, 84.05), 'Rourkela': (22.25, 84.81), 'Puducherry': (11.96, 79.80), 'Adampur': (31.43, 75.76), 'Bathinda': (30.27, 74.75), 'Ludhiana': (30.85, 75.95), 'Pathankot': (32.23, 75.63), 'Bikaner': (28.02, 73.21), 'Jaipur': (26.82, 75.81), 'Jaisalmer': (26.89, 70.91), 'Jodhpur': (26.25, 73.04), 'Kishangarh': (26.59, 74.81), 'Udaipur': (24.61, 73.89), 'Gangtok': (27.33, 88.61), 'Chennai': (12.99, 80.17), 'Coimbatore': (11.03, 77.04), 'Madurai': (9.83, 78.09), 'Salem': (11.58, 78.06), 'Thoothukudi': (8.72, 78.02), 'Tiruchirappalli': (10.76, 78.70), 'Hyderabad': (17.24, 78.42), 'Agartala': (23.88, 91.24), 'Agra': (27.15, 77.96), 'Ayodhya': (26.79, 82.20), 'Bareilly': (28.42, 79.44), 'Ghaziabad': (28.66, 77.45), 'Gorakhpur': (26.73, 83.44), 'Kanpur': (26.40, 80.40), 'Lucknow': (26.76, 80.88), 'Prayagraj': (25.44, 81.73), 'Varanasi': (25.44, 82.85), 'Dehradun': (30.19, 78.18), 'Pantnagar': (29.03, 79.47), 'Pithoragarh': (29.59, 80.23), 'Bagdogra': (26.68, 88.32), 'Durgapur': (23.63, 87.24), 'Kolkata': (22.65, 88.44)
}

# --- API HELPER FUNCTIONS (using main2.py endpoints) ---

def call_flight_api(origin, destination, departure_date, market="IN", currency="INR"):
    """Call the Sky API flight endpoint from main2.py"""
    try:
        url = "http://localhost:8002/search-flights-sky"
        params = {
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "market": market,
            "currency": currency
        }
        response = requests.get(url, params=params, timeout=60)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Flight API Error: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        st.error(f"Error calling flight API: {e}")
        return None

def call_hotel_api(city_name, check_in_date, check_out_date, adults="2", room_qty="1"):
    """Call the Booking.com hotel API endpoint from main2.py"""
    try:
        url = "http://localhost:8002/search-hotels"
        params = {
            "city_name": city_name,
            "check_in_date": check_in_date,
            "check_out_date": check_out_date,
            "adults": adults,
            "room_qty": room_qty,
            "page_number": "1"
        }
        response = requests.get(url, params=params, timeout=60)
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Hotel API Error: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        st.error(f"Error calling hotel API: {e}")
        return None

def clear_state():
    """Clears session state for suggestions and itinerary when switching modes."""
    st.session_state.suggestions = None
    st.session_state.itinerary = None

def display_flight_cards(flights_data, flight_type="Outbound", budget=float('inf'), page_key="flights"):
    """Display flight information in collapsible card format with budget filtering and sorting"""
    if not flights_data:
        st.warning("No flight data available")
        return
    
    if flights_data.get("status") == "error":
        st.error(f"❌ Flight API Error: {flights_data.get('message', 'Unknown error')}")
        return
    
    if not flights_data.get("success"):
        st.error(f"❌ Flight API returned unsuccessful response")
        return
    
    flights = flights_data.get("flights", [])
    if not flights:
        st.warning("No flights found")
        return
    
    filtered_flights = []
    for flight in flights:
        price = 0
        if isinstance(flight, dict):
            price_data = flight.get("price", {})
            if isinstance(price_data, dict):
                price = price_data.get("amount", 0)
            elif isinstance(price_data, (int, float)):
                price = price_data
        
        if price > 0 and price <= budget:
            filtered_flights.append(flight)
    
    sorted_flights = sorted(filtered_flights, key=lambda x: get_flight_price(x))
    
    if not sorted_flights:
        # UPDATED: Conditional warning message
        if budget != float('inf'):
            st.warning(f"No flights found within budget of ₹{budget:,}")
        else:
            st.warning("No flights found for your search criteria.")
        return
    
    # UPDATED: Conditional caption
    caption_text = f"📊 Showing {len(sorted_flights)} of {len(flights)} flights"
    if budget != float('inf'):
        caption_text += f" within budget"
    caption_text += " (sorted: low to high)"
    st.caption(caption_text)
    
    items_per_page = 5
    page_state_key = f"{page_key}_page"
    current_page = getattr(st.session_state, page_state_key, 1)
    
    start_idx = (current_page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    total_pages = (len(sorted_flights) + items_per_page - 1) // items_per_page
    
    for i, flight in enumerate(sorted_flights[start_idx:end_idx], start=start_idx):
        price = get_flight_price(flight)
        flight_info = get_flight_display_info(flight)
        
        # Build expander title with flight number if available
        flight_title = f"✈️ {flight_info['airline']}"
        if flight_info.get('flight_number') and flight_info['flight_number'] != 'N/A':
            flight_title += f" ({flight_info['flight_number']})"
        flight_title += f" - ₹{price:,.0f} | {flight_info['duration']}"
        
        with st.expander(flight_title, expanded=(i < 3 and current_page == 1)):
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.markdown(f"**Departure**")
                st.write(f"🛫 {flight_info['departure_time']}")
                st.caption(f"📍 {flight_info['departure_city']}")
                if flight_info.get('departure_date'):
                    st.caption(f"📅 {flight_info['departure_date']}")
            
            with col2:
                st.markdown(f"**Arrival**")
                st.write(f"🛬 {flight_info['arrival_time']}")
                st.caption(f"📍 {flight_info['arrival_city']}")
                if flight_info.get('arrival_date'):
                    st.caption(f"📅 {flight_info['arrival_date']}")
            
            with col3:
                # Show airline logo if available
                if flight_info.get('airline_logo'):
                    st.image(flight_info['airline_logo'], width=60)
                st.markdown(f"**Price**")
                st.write(f"💰 ₹{price:,.0f}")
                st.caption(f"⏱️ {flight_info['duration']}")
                st.caption(f"✈️ {flight_info['stops']}")
                # Show flight number if available
                if flight_info.get('flight_number') and flight_info['flight_number'] != 'N/A':
                    st.caption(f"🎫 {flight_info['flight_number']}")
            
            # Display stop/layover information if available
            stop_details = flight_info.get('stop_details', [])
            if stop_details:
                st.divider()
                st.markdown("**🔄 Layover Information:**")
                for stop in stop_details:
                    # Build stop info with flight change details
                    stop_text = f"**Stop at {stop['city']} ({stop['airport_code']})**\n\n"
                    stop_text += f"📍 {stop['airport_name']}\n\n"
                    stop_text += f"⏱️ Layover: {stop['layover_duration']}\n\n"
                    
                    # Add connecting flight information
                    if stop.get('next_flight_number') and stop['next_flight_number'] != 'N/A':
                        connecting_flight = f"✈️ Connecting Flight: {stop['next_airline']}"
                        if stop.get('next_airline_code'):
                            connecting_flight += f" ({stop['next_flight_number']})"
                        else:
                            connecting_flight += f" {stop['next_flight_number']}"
                        stop_text += connecting_flight
                    
                    st.info(stop_text)

    if total_pages > 1:
        st.divider()
        st.markdown(f"**Page {current_page} of {total_pages}**")
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            if current_page > 1:
                if st.button("⬅️ Previous", key=f"prev_{page_key}"):
                    setattr(st.session_state, page_state_key, current_page - 1)
                    st.rerun()
        with btn_col2:
            if current_page < total_pages:
                if st.button(f"View More ({len(sorted_flights) - end_idx} more)", key=f"next_{page_key}"):
                    setattr(st.session_state, page_state_key, current_page + 1)
                    st.rerun()
        with btn_col3:
            if current_page > 1:
                if st.button("Reset", key=f"reset_{page_key}"):
                    setattr(st.session_state, page_state_key, 1)
                    st.rerun()

def display_hotel_cards(hotels_data, budget=float('inf')):
    """Display hotel information in collapsible card format with budget filtering and sorting"""
    if not hotels_data:
        st.warning("No hotel data available")
        return
    
    if hotels_data.get("status") == "error":
        st.error(f"❌ Hotel API Error: {hotels_data.get('message', 'Unknown error')}")
        return
    
    hotels = hotels_data.get("hotels", [])
    if not hotels:
        st.warning("No hotels found")
        return
    
    filtered_hotels = []
    for hotel in hotels:
        price = get_hotel_price(hotel)
        if price > 0 and price <= budget:
            filtered_hotels.append(hotel)
    
    sorted_hotels = sorted(filtered_hotels, key=lambda x: get_hotel_price(x))
    
    if not sorted_hotels:
        # UPDATED: Conditional warning message
        if budget != float('inf'):
            st.warning(f"No hotels found within budget of ₹{budget:,}")
        else:
            st.warning("No hotels found for your search criteria.")
        return
    
    # UPDATED: Conditional caption
    caption_text = f"📊 Showing {len(sorted_hotels)} of {len(hotels)} hotels"
    if budget != float('inf'):
        caption_text += f" within budget"
    caption_text += " (sorted: low to high)"
    st.caption(caption_text)
    
    items_per_page = 5
    page_state_key = "hotels_page"
    current_page = getattr(st.session_state, page_state_key, 1)
    
    start_idx = (current_page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    total_pages = (len(sorted_hotels) + items_per_page - 1) // items_per_page
    
    for i, hotel in enumerate(sorted_hotels[start_idx:end_idx], start=start_idx):
        price = get_hotel_price(hotel)
        hotel_info = get_hotel_display_info(hotel)
        stars = "⭐" * hotel_info['star_rating'] if hotel_info['star_rating'] > 0 else ""
        
        with st.expander(f"🏨 {hotel_info['name']} {stars} - ₹{price:,.0f}", expanded=(i < 3 and current_page == 1)):
            col1, col2, col3 = st.columns([1, 2, 1])
            with col1:
                if hotel_info.get('photo_url'):
                    st.image(hotel_info['photo_url'], use_container_width=True)
            with col2:
                st.markdown(f"**{hotel_info['name']}**")
                st.caption(f"{stars} ({hotel_info['star_rating']} stars)")
                if hotel_info.get('review_score', 0) > 0:
                    st.caption(f"⭐ {hotel_info['review_score']}/10 ({hotel_info.get('review_word', 'N/A')}) • {hotel_info.get('review_count', 0):,} reviews")
                st.caption(f"📍 {hotel_info.get('location', 'N/A')}")
                features = hotel_info.get('features', [])
                if features:
                    st.caption(" • ".join(features[:3]))
            with col3:
                st.markdown(f"**Total Price**")
                st.write(f"💰 ₹{price:,.0f}")
                if hotel_info.get('discount'):
                    st.caption(f"🎉 {hotel_info['discount']} OFF")

    if total_pages > 1:
        st.divider()
        st.markdown(f"**Page {current_page} of {total_pages}**")
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            if current_page > 1:
                if st.button("⬅️ Previous", key="prev_hotels"):
                    setattr(st.session_state, page_state_key, current_page - 1)
                    st.rerun()
        with btn_col2:
            if current_page < total_pages:
                if st.button(f"View More ({len(sorted_hotels) - end_idx} more)", key="next_hotels"):
                    setattr(st.session_state, page_state_key, current_page + 1)
                    st.rerun()
        with btn_col3:
            if current_page > 1:
                if st.button("Reset", key="reset_hotels"):
                    setattr(st.session_state, page_state_key, 1)
                    st.rerun()

def get_flight_price(flight):
    """Extract price from flight data"""
    if isinstance(flight, dict):
        price_data = flight.get("price", {})
        if isinstance(price_data, dict):
            return price_data.get("amount", 0)
        return price_data if isinstance(price_data, (int, float)) else 0
    return 0

def get_hotel_price(hotel):
    """Extract price from hotel data"""
    if isinstance(hotel, dict):
        if 'total_price' in hotel:
            return hotel['total_price']
        elif 'price' in hotel:
            price_data = hotel['price']
            if isinstance(price_data, dict):
                raw_values = price_data.get('raw_values', {})
                return raw_values.get('total', 0) if raw_values else price_data.get('total', 0)
            return price_data if isinstance(price_data, (int, float)) else 0
    return 0

def calculate_layover_time(segment1_arrival, segment2_departure):
    """Calculate layover duration between two flight segments"""
    try:
        from datetime import datetime
        
        # Parse arrival time from first segment
        arr_datetime_str = segment1_arrival.get('datetime', '')
        dep_datetime_str = segment2_departure.get('datetime', '')
        
        if not arr_datetime_str or not dep_datetime_str:
            # Fallback to date + time if datetime not available
            arr_date = segment1_arrival.get('date', '')
            arr_time = segment1_arrival.get('time', '')
            dep_date = segment2_departure.get('date', '')
            dep_time = segment2_departure.get('time', '')
            
            if arr_date and arr_time and dep_date and dep_time:
                arr_datetime_str = f"{arr_date} {arr_time}"
                dep_datetime_str = f"{dep_date} {dep_time}"
            else:
                return "N/A"
        
        # Try multiple datetime formats
        formats = [
            "%d %b %Y, %I:%M %p",  # "14 Oct 2025, 05:55 AM"
            "%Y-%m-%d %H:%M",       # "2025-10-14 05:55"
        ]
        
        arr_dt = None
        dep_dt = None
        
        for fmt in formats:
            try:
                arr_dt = datetime.strptime(arr_datetime_str, fmt)
                dep_dt = datetime.strptime(dep_datetime_str, fmt)
                break
            except ValueError:
                continue
        
        if arr_dt and dep_dt:
            layover = dep_dt - arr_dt
            total_minutes = int(layover.total_seconds() / 60)
            hours = total_minutes // 60
            minutes = total_minutes % 60
            
            if hours > 0:
                return f"{hours}h {minutes}m"
            else:
                return f"{minutes}m"
        
        return "N/A"
    except Exception as e:
        return "N/A"

def get_stop_details(flight):
    """Extract detailed stop/layover information from flight segments"""
    stop_details = []
    
    if not isinstance(flight, dict):
        return stop_details
    
    legs = flight.get('legs', [])
    if not legs:
        return stop_details
    
    first_leg = legs[0]
    segments = first_leg.get('segments', [])
    
    # If there are multiple segments, there are stops
    if len(segments) > 1:
        for i in range(len(segments) - 1):
            current_segment = segments[i]
            next_segment = segments[i + 1]
            
            # Stop location is the arrival airport of current segment
            stop_airport = current_segment.get('to', {})
            layover_time = calculate_layover_time(
                current_segment.get('arrival', {}),
                next_segment.get('departure', {})
            )
            
            # Get flight details for the next segment (departing from this stop)
            next_flight_number = next_segment.get('flight_number', 'N/A')
            next_airline = next_segment.get('airline', 'N/A')
            next_airline_code = next_segment.get('airline_code', '')
            
            stop_info = {
                'airport_code': stop_airport.get('airport_code', 'N/A'),
                'airport_name': stop_airport.get('airport_name', 'N/A'),
                'city': stop_airport.get('city', 'N/A'),
                'layover_duration': layover_time,
                'segment_number': i + 1,
                'next_flight_number': next_flight_number,
                'next_airline': next_airline,
                'next_airline_code': next_airline_code
            }
            stop_details.append(stop_info)
    
    return stop_details

def get_flight_display_info(flight):
    """Extract display information from flight data (Sky API cleaned structure)"""
    info = {
        'airline': 'Unknown Airline', 'departure_time': 'N/A', 'arrival_time': 'N/A',
        'departure_city': 'N/A', 'arrival_city': 'N/A', 'duration': 'N/A', 'stops': 'N/A',
        'stop_details': [], 'flight_number': 'N/A', 'airline_code': ''
    }
    if isinstance(flight, dict):
        legs = flight.get('legs', [])
        if legs:
            first_leg = legs[0]
            from_info = first_leg.get('from', {})
            info['departure_city'] = from_info.get('city', from_info.get('airport_name', 'N/A'))
            dep_info = first_leg.get('departure', {})
            info['departure_time'] = dep_info.get('time', 'N/A')
            info['departure_date'] = dep_info.get('date', 'N/A')
            to_info = first_leg.get('to', {})
            info['arrival_city'] = to_info.get('city', to_info.get('airport_name', 'N/A'))
            arr_info = first_leg.get('arrival', {})
            info['arrival_time'] = arr_info.get('time', 'N/A')
            info['arrival_date'] = arr_info.get('date', 'N/A')
            duration = first_leg.get('duration', 'N/A')
            info['duration'] = duration if isinstance(duration, str) else str(duration)
            stops = first_leg.get('stops', 0)
            info['stops'] = 'Non-stop' if stops == 0 else f"{stops} stop{'s' if stops > 1 else ''}"
            
            # Get stop details
            info['stop_details'] = get_stop_details(flight)
            
            # Get flight number and airline code from first segment
            segments = first_leg.get('segments', [])
            if segments:
                first_segment = segments[0]
                info['flight_number'] = first_segment.get('flight_number', 'N/A')
                info['airline_code'] = first_segment.get('airline_code', '')
                info['airline'] = first_segment.get('airline', 'Unknown')
            
            airlines = first_leg.get('airlines', [])
            if airlines and not info['airline']:
                info['airline'] = airlines[0]
            
            carriers = flight.get('summary', {}).get('airlines', [])
            if not carriers:
                carriers = flight.get('carriers', [])
            if carriers and isinstance(carriers, list):
                carrier = carriers[0]
                if isinstance(carrier, dict):
                    info['airline_logo'] = carrier.get('logo', '')
    return info

def get_hotel_display_info(hotel):
    """Extract display information from hotel data"""
    info = {
        'name': 'Unknown Hotel', 'star_rating': 0, 'location': 'N/A', 'features': []
    }
    if isinstance(hotel, dict):
        info['name'] = hotel.get('hotel_name', hotel.get('name', 'Unknown'))
        info['star_rating'] = hotel.get('star_rating', hotel.get('propertyClass', 0))
        info['location'] = hotel.get('area', hotel.get('location', 'N/A'))
        info['photo_url'] = hotel.get('photo_url', hotel.get('main_photo_url'))
        info['review_score'] = hotel.get('review_score', hotel.get('review', {}).get('score', 0))
        info['review_word'] = hotel.get('review_word', hotel.get('review', {}).get('word', 'N/A'))
        info['review_count'] = hotel.get('review_count', hotel.get('review', {}).get('count', 0))
        features = []
        amenities = hotel.get('amenities', [])
        if isinstance(amenities, list):
            features.extend(amenities[:3])
        if hotel.get('is_preferred'):
            features.append('Preferred')
        if hotel.get('has_free_cancellation'):
            features.append('Free Cancellation')
        if hotel.get('has_breakfast'):
            features.append('Breakfast')
        info['features'] = features
        discount_pct = hotel.get('discount_percentage')
        if discount_pct:
            info['discount'] = discount_pct
        elif hotel.get('price', {}).get('discount_percentage'):
            info['discount'] = hotel['price']['discount_percentage']
    return info

def display_travel_content():
    """Display the main travel content in the correct order with collapsible sections"""
    # UPDATED: Treat a budget of 0 or less as no budget limit (infinite)
    raw_budget = st.session_state.user_inputs.get('budget', 0)
    budget = raw_budget if raw_budget > 0 else float('inf')
    inputs = st.session_state.user_inputs
    
    tab1, tab2, tab3 = st.tabs(["✈️ Outbound Flights", "🏨 Hotels", "🔙 Return Flights"])
    
    with tab1:
        if st.session_state.outbound_flights_data:
            origin = inputs.get('flight_origin', 'Origin')
            destination = inputs.get('flight_destination', 'Destination')
            st.subheader(f"✈️ Outbound Flights: {origin} → {destination}")
            display_flight_cards(st.session_state.outbound_flights_data, "Outbound", budget, page_key="flights")
        else:
            st.info("No outbound flight data available. Click 'Generate Plan' to load flights.")
    
    with tab2:
        if st.session_state.hotels_data:
            hotel_dest = inputs.get('hotel_destination', 'Destination')
            st.subheader(f"🏨 Hotels in {hotel_dest}")
            display_hotel_cards(st.session_state.hotels_data, budget)
        else:
            st.info("No hotel data available. Click 'Generate Plan' to load hotels.")
    
    with tab3:
        if not st.session_state.return_flights_data and inputs:
            origin = inputs.get('flight_origin', '')
            destination = inputs.get('flight_destination', '')
            end_date = inputs.get('end_date', '')
            
            if origin and destination and end_date:
                with st.spinner(f"Loading return flights: {destination} → {origin}..."):
                    end_date_str = end_date.strftime('%Y-%m-%d') if isinstance(end_date, datetime) else str(end_date)
                    return_flights_data = call_flight_api(destination, origin, end_date_str)
                    if return_flights_data:
                        st.session_state.return_flights_data = return_flights_data
        
        if st.session_state.return_flights_data:
            origin = inputs.get('flight_origin', 'Origin')
            destination = inputs.get('flight_destination', 'Destination')
            st.subheader(f"🔙 Return Flights: {destination} → {origin}")
            display_flight_cards(st.session_state.return_flights_data, "Return", budget, page_key="return_flights")
        else:
            st.info("No return flight data available yet. It will load automatically.")

@st.cache_data
def find_nearest_airport(city_name):
    """
    Finds the nearest airport to a given city name.
    Returns a dictionary with airport info or None if the city can't be found.
    """
    # Case-insensitive check in our airport list first
    for city, code in all_indian_airports.items():
        if city.lower() == city_name.lower():
            return {
                "city": city,
                "code": code,
                "distance_km": 0,
                "original_input": city_name
            }

    # If not found, use geocoding
    try:
        geolocator = Nominatim(user_agent="travel_buddy_app_v2")
        location = geolocator.geocode(f"{city_name}, India")
        if not location:
            st.error(f"Could not find coordinates for '{city_name}'. Please check the spelling or try a nearby major city.")
            return None
        
        input_coords = (location.latitude, location.longitude)
        
        nearest_airport_city = None
        min_distance = float('inf')

        for airport_city, airport_coords in airport_coordinates.items():
            distance = geodesic(input_coords, airport_coords).kilometers
            if distance < min_distance:
                min_distance = distance
                nearest_airport_city = airport_city
        
        if nearest_airport_city:
            return {
                "city": nearest_airport_city,
                "code": all_indian_airports[nearest_airport_city],
                "distance_km": round(min_distance),
                "original_input": city_name
            }
        else:
            return None
    except Exception as e:
        st.error(f"Geocoding error for '{city_name}': {e}")
        return None

def get_place_suggestions(experience):
    """Gets AI-powered travel suggestions with creative, thematic titles."""
    system_prompt = """
    You are a creative Indian travel expert. Your task is to suggest 10 unique destinations in India based on a user's desired experience.
    You MUST return a valid JSON array of objects. Do not add any text before or after the JSON array.

    Each object in the array must have these three keys:
    1. "displayName": A catchy, thematic title for the trip (e.g., "Spiritual Ganges Journey", "Himalayan Adventure Trek"). This is for display.
    2. "apiCityName": The single, primary city name that is best for booking flights or hotels for this trip (e.g., "Varanasi", "Rishikesh"). This must be a city with an airport from the provided list.
    3. "description": A short, enticing description of what the trip experience offers.

    For example, if the user asks for 'Adventure & Hiking', a good entry would be:
    {
      "displayName": "Himalayan Foothills Trek",
      "apiCityName": "Rishikesh",
      "description": "Embark on a thrilling trek through the stunning foothills of the Himalayas, starting from the adventure capital of Rishikesh."
    }
    """
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Suggest 5 destinations in India for someone seeking: {experience}"}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7
        )
        response_text = chat_completion.choices[0].message.content.strip()
        suggestions = json.loads(response_text)
        
        if isinstance(suggestions, list) and len(suggestions) > 0:
            return suggestions
        return None
    except Exception as e:
        st.error(f"Error getting suggestions: {e}")
        return None

def save_details_to_file(inputs):
    """Saves the final travel plan details to a text file."""
    start_date_str = inputs['start_date'].strftime('%Y-%m-%d')
    end_date_str = inputs['end_date'].strftime('%Y-%m-%d')
    budget_info = f"INR {inputs['budget']:,}" if inputs.get('budget') and inputs['budget'] > 0 else "Not Specified"
    
    hotel_dest = inputs.get('hotel_destination', 'N/A')
    flight_origin = inputs.get('flight_origin', 'N/A')
    flight_dest = inputs.get('flight_destination', 'N/A')
    
    content = f"""
--- Sky API + Booking.com Travel Details ---
Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

[User Inputs]
Origin City: {inputs.get('user_origin_input', flight_origin)}
Destination City: {inputs.get('user_destination_input', hotel_dest)}

[Search Parameters]
Hotel Destination: {hotel_dest}
Check-in: {start_date_str}
Check-out: {end_date_str}
People: {inputs.get('adults', 'N/A')} Adults, {inputs.get('children', 'N/A')} Children
Budget: {budget_info}

[Flight Parameters]
Departure Airport City: {flight_origin}
Arrival Airport City: {flight_dest}
Departure Date: {start_date_str}
Return Departure Airport City: {flight_dest}
Return Arrival Airport City: {flight_origin}
Return Date: {end_date_str}
"""
    
    filename = f"sky_travel_plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    try:
        with open(filename, "w") as f:
            f.write(content)
        st.success(f"✅ Travel plan saved to {filename}")
    except Exception as e:
        st.error(f"Error saving file: {e}")

def generate_itinerary(destination, start_date_str, end_date_str):
    """Generates a travel itinerary using Groq API and returns structured JSON."""
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        num_days = (end_date - start_date).days + 1
    except ValueError:
        st.error("Invalid date format. Please use YYYY-MM-DD.")
        return None

    system_prompt = """
    You are a specialized AI Itinerary Assistant. Your ONLY function is to generate a travel itinerary.
    You MUST respond with a valid JSON object. Do not add any text before or after the JSON.
    The JSON object must follow this exact structure:
    {
      "destination": "Name of the destination", "duration_days": "Number of days",
      "itinerary": [ { "day": "Day number", "theme": "A brief theme", "morning": "Description", "afternoon": "Description", "evening": "Description" } ],
      "tips": [ "A useful tip.", "Another useful tip." ],
      "packing_list": { "clothing": ["item1", "item2"], "essentials": ["item1", "item2"] }
    }
    """
    user_prompt = f"Generate a JSON itinerary for a {num_days}-day trip to {destination}."
    
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7
        )
        response_text = chat_completion.choices[0].message.content.strip()
        return json.loads(response_text)
    except Exception as e:
        st.error(f"Error generating itinerary: {e}")
        return None

def switch_destination(place):
    """Switch to a new destination and fetch data"""
    if 'user_inputs' in st.session_state:
        inputs = st.session_state.user_inputs
        
        inputs['hotel_destination'] = place['apiCityName']
        inputs['flight_destination'] = place['apiCityName']
        inputs['user_destination_input'] = place['apiCityName']

        start_date = inputs.get('start_date')
        end_date = inputs.get('end_date')
        origin = inputs.get('flight_origin') # Use the resolved flight origin
        
        if start_date and end_date and origin:
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            with st.spinner(f"Switching to {place['apiCityName']} and fetching new data..."):
                flights_data = call_flight_api(origin, place['apiCityName'], start_date_str)
                st.session_state.outbound_flights_data = flights_data
                
                hotels_data = call_hotel_api(place['apiCityName'], start_date_str, end_date_str)
                st.session_state.hotels_data = hotels_data
                
                st.session_state.return_flights_data = None
                st.session_state.user_inputs = inputs


# --- UI & MAIN LOGIC ---
st.title("✈️ Travel Buddy - Your AI Powered Companion")
st.caption("🚀 Your intelligent travel planning assistant")

# --- DESIGN: Three-button mode selection ---
st.write("What would you like to do?")
col1_mode, col2_mode, col3_mode = st.columns(3)

with col1_mode:
    if st.button("✈️ Plan a Trip", use_container_width=True, type="primary" if st.session_state.app_mode == "Plan a Trip" else "secondary"):
        if st.session_state.app_mode != "Plan a Trip":
            st.session_state.app_mode = "Plan a Trip"
            clear_state() 
            st.rerun()

with col2_mode:
    if st.button("📝 Generate Itinerary", use_container_width=True, type="primary" if st.session_state.app_mode == "Generate Itinerary" else "secondary"):
        if st.session_state.app_mode != "Generate Itinerary":
            st.session_state.app_mode = "Generate Itinerary"
            clear_state()
            st.rerun()

with col3_mode:
    if st.button("🗺️ Travel Guide", use_container_width=True, type="primary" if st.session_state.app_mode == "Travel Guide" else "secondary"):
        if st.session_state.app_mode != "Travel Guide":
            st.session_state.app_mode = "Travel Guide"
            clear_state()
            st.rerun()

st.markdown("---")
app_mode = st.session_state.app_mode


if app_mode == "Plan a Trip":
    with st.container(border=True):
        st.subheader("📋 Plan Your Trip")
        st.caption("Don't know where to go? Use the 'By Trip Experience' option for AI-powered suggestions!")
        
        c1, c2 = st.columns(2)
        origin = c1.text_input("📍 From (Origin City)", placeholder="e.g., Bharuch, Mumbai, Delhi")
        plan_type = c2.radio("How do you want to plan?", ("Specific Destination", "By Trip Experience"), horizontal=True, key="plan_type")
        
        if plan_type == "Specific Destination":
            destination_input = st.text_input("🎯 To (Destination City)", placeholder="e.g., Goa, Jaipur, Ooty")
        else:
            experience_input = st.selectbox("✨ Desired Trip Experience", ("Beach Relaxation", "Adventure & Hiking", "Cultural Exploration", "City Break", "Romantic Getaway", "Family Fun"))

        c3, c4, c5, c6 = st.columns(4)
        start_date = c3.date_input("🗓️ Start Date", min_value=datetime.today(), value=datetime.today() + timedelta(days=7))
        end_date = c4.date_input("🗓️ End Date", min_value=start_date if start_date else datetime.today(), value=(datetime.today() + timedelta(days=10)) if not start_date else (start_date + timedelta(days=3)))
        adults = c5.number_input("Adults", min_value=1, value=2)
        children = c6.number_input("Children", min_value=0, value=0)
        
        # UPDATED: Changed default value to 0 and added help text.
        budget = st.number_input(
            "💰 Budget Per Person (INR, Optional)", 
            min_value=0, 
            step=5000, 
            value=0, 
            help="Enter 0 or leave blank for no budget limit."
        )

        generate_button = st.button("🚀 Generate Plan", type="primary")

    if generate_button:
        is_valid = True
        if not origin: st.warning("Please enter an origin city.", icon="⚠️"); is_valid = False
        if plan_type == "Specific Destination" and not destination_input: st.warning("Please enter a destination.", icon="⚠️"); is_valid = False
        if start_date >= end_date: st.warning("The end date must be after the start date.", icon="⚠️"); is_valid = False

        if is_valid:
            # Resolve origin airport for both planning types first
            with st.spinner("Checking airports..."):
                origin_airport_info = find_nearest_airport(origin)
            
            if not origin_airport_info:
                st.error(f"Could not determine an airport for the origin city '{origin}'. Please check spelling or try a nearby city.")
                st.stop()
            
            if origin_airport_info['distance_km'] > 0:
                st.info(f"'{origin}' does not have an airport. Using nearest airport for flights: **{origin_airport_info['city']}** ({origin_airport_info['distance_km']} km away).")

            # Store common user inputs
            st.session_state.user_inputs = { 
                "user_origin_input": origin,
                "flight_origin": origin_airport_info['city'],
                "start_date": start_date, "end_date": end_date, 
                "adults": adults, "children": children, "budget": budget 
            }
            
            if plan_type == "Specific Destination":
                with st.spinner("🔍 Analyzing your destination and fetching data..."):
                    destination_airport_info = find_nearest_airport(destination_input)
                    if not destination_airport_info:
                        st.stop()

                    if destination_airport_info['distance_km'] > 0:
                        st.info(f"'{destination_input}' does not have an airport. Using nearest airport for flights: **{destination_airport_info['city']}** ({destination_airport_info['distance_km']} km away). Hotels will be searched in '{destination_input}'.")

                    # Update user inputs with destination info
                    st.session_state.user_inputs.update({
                        "user_destination_input": destination_input,
                        "flight_destination": destination_airport_info['city'],
                        "hotel_destination": destination_input
                    })

                    save_details_to_file(st.session_state.user_inputs)
                    
                    start_date_str = str(start_date)
                    end_date_str = str(end_date)
                    
                    flights_data = call_flight_api(st.session_state.user_inputs['flight_origin'], st.session_state.user_inputs['flight_destination'], start_date_str)
                    st.session_state.outbound_flights_data = flights_data
                    
                    hotels_data = call_hotel_api(st.session_state.user_inputs['hotel_destination'], start_date_str, end_date_str, str(adults), "1")
                    st.session_state.hotels_data = hotels_data
                    
                    st.session_state.return_flights_data = None
                    st.session_state.show_results = True
                    st.session_state.flights_page = 1
                    st.session_state.hotels_page = 1
                    st.session_state.return_flights_page = 1
                    st.session_state.suggestions = None
                    st.rerun()
            
            elif plan_type == "By Trip Experience":
                with st.spinner(f"🔮 Finding perfect locations for a '{experience_input}' experience..."):
                    st.session_state.current_experience = experience_input
                    st.session_state.suggestions = get_place_suggestions(experience_input)
                st.rerun()

    if not st.session_state.show_results:
        if st.session_state.suggestions and isinstance(st.session_state.suggestions, list) and len(st.session_state.suggestions) > 0:
            st.divider()
            st.subheader(f"✨ Top 5 Suggestions for '{st.session_state.current_experience}'")
            st.caption("Choose one of the AI-powered recommendations below to finalize your trip.")
            
            for i, place in enumerate(st.session_state.suggestions):
                if isinstance(place, dict):
                    with st.container(border=True):
                        col1, col2 = st.columns([3, 1])
                        col1.markdown(f"#### {place.get('displayName', 'N/A')}\n*{place.get('description', 'No description available.')}*")
                        
                        if col2.button("Select & Finalize Plan", key=f"select_{i}"):
                            with st.spinner("✨ Finalizing your choice and fetching flight & hotel data..."):
                                inputs = st.session_state.user_inputs
                                
                                # Update inputs with chosen destination
                                api_city = place.get('apiCityName', '')
                                inputs.update({
                                    "user_destination_input": api_city,
                                    "flight_destination": api_city,
                                    "hotel_destination": api_city
                                })
                                st.session_state.user_inputs = inputs
                                
                                save_details_to_file(st.session_state.user_inputs)
                                
                                start_date_str = str(inputs['start_date'])
                                end_date_str = str(inputs['end_date'])
                                
                                flights_data = call_flight_api(inputs['flight_origin'], inputs['flight_destination'], start_date_str)
                                st.session_state.outbound_flights_data = flights_data
                                
                                hotels_data = call_hotel_api(inputs['hotel_destination'], start_date_str, end_date_str, str(inputs['adults']), "1")
                                st.session_state.hotels_data = hotels_data
                                
                                st.session_state.return_flights_data = None
                                st.session_state.show_results = True
                                st.session_state.flights_page = 1
                                st.session_state.hotels_page = 1
                                st.session_state.return_flights_page = 1
                                
                                st.balloons()
                                st.rerun()

    if st.session_state.show_results and (st.session_state.outbound_flights_data or st.session_state.hotels_data):
        if st.session_state.suggestions and len(st.session_state.suggestions) > 0:
            if st.button("⬅️ Back to Suggestions"):
                st.session_state.show_results = False
                st.rerun()
        
        col_main, col_sidebar = st.columns([3, 1])
        
        with col_main:
            st.markdown("---")
            st.header("🎯 Your Travel Options")
            display_travel_content()
        
        with col_sidebar:
            # Add "Explore Itinerary" button at the top
            if st.session_state.user_inputs:
                st.markdown("### 📅 Plan Your Days")
                
                destination = st.session_state.user_inputs.get('hotel_destination', st.session_state.user_inputs.get('user_destination_input', ''))
                start_date = st.session_state.user_inputs.get('start_date')
                end_date = st.session_state.user_inputs.get('end_date')
                
                if destination and start_date and end_date:
                    if st.button("🗺️ Explore Itinerary for this Destination", use_container_width=True, type="primary"):
                        with st.spinner("🔮 Creating your personalized itinerary..."):
                            start_date_str = start_date.strftime('%Y-%m-%d')
                            end_date_str = end_date.strftime('%Y-%m-%d')
                            itinerary = generate_itinerary(destination, start_date_str, end_date_str)
                            
                            if itinerary:
                                st.session_state.itinerary = itinerary
                                st.session_state.app_mode = "Generate Itinerary"
                                st.rerun()
                
                st.markdown("---")
            
            if st.session_state.suggestions and len(st.session_state.suggestions) > 0:
                st.markdown("### 🔄 Alternative Destinations")
                st.caption("Explore other suggested places:")
                
                current_dest = st.session_state.user_inputs.get('flight_destination', '')
                
                for idx, alt_place in enumerate(st.session_state.suggestions):
                    if alt_place.get('apiCityName') == current_dest:
                        st.info(f"📍 **Currently viewing:**\n{alt_place.get('displayName', 'N/A')}")
                    else:
                        with st.container(border=True):
                            st.write(f"**{alt_place.get('displayName', 'N/A')}**")
                            st.caption(alt_place.get('description', '')[:80] + "...")
                            
                            if st.button("Switch to this", key=f"alt_{idx}", type="secondary"):
                                st.session_state.flights_page = 1
                                st.session_state.hotels_page = 1
                                st.session_state.return_flights_page = 1
                                switch_destination(alt_place)
                                st.rerun()

if app_mode == "Generate Itinerary":
    st.subheader("📝 Generate Day-by-Day Itinerary")
    
    with st.form("itinerary_form"):
        destination = st.text_input("🌍 Destination:", placeholder="e.g., Jaipur, Kerala, Goa")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("📅 Start Date:", min_value=datetime.today())
        with col2:
            end_date = st.date_input("📅 End Date:", min_value=datetime.today() + timedelta(days=1))
        
        generate_itinerary_button = st.form_submit_button("🗺️ Generate Itinerary")
        
        if generate_itinerary_button:
            if not destination:
                st.error("Please enter a destination!")
            elif end_date <= start_date:
                st.error("End date must be after start date!")
            else:
                with st.spinner("🔮 Creating your personalized itinerary..."):
                    start_date_str = start_date.strftime('%Y-%m-%d')
                    end_date_str = end_date.strftime('%Y-%m-%d')
                    itinerary = generate_itinerary(destination, start_date_str, end_date_str)
                    
                    if itinerary:
                        st.session_state.itinerary = itinerary
                        st.rerun()

    if st.session_state.itinerary:
        itinerary = st.session_state.itinerary
        st.markdown("---")
        st.markdown(f"# 🗺️ {itinerary.get('destination', 'Your Destination')}")
        st.markdown(f"**Duration:** {itinerary.get('duration_days', 'N/A')} days")
        st.markdown("---")
        st.subheader("📅 Day-by-Day Itinerary")
        
        for day_plan in itinerary.get('itinerary', []):
            with st.expander(f"**Day {day_plan.get('day', '')}**: {day_plan.get('theme', '')}", expanded=True):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown("**🌅 Morning**")
                    st.write(day_plan.get('morning', 'N/A'))
                with col2:
                    st.markdown("**☀️ Afternoon**")
                    st.write(day_plan.get('afternoon', 'N/A'))
                with col3:
                    st.markdown("**🌆 Evening**")
                    st.write(day_plan.get('evening', 'N/A'))
        
        st.markdown("---")
        col_tips, col_packing = st.columns(2)
        
        with col_tips:
            st.subheader("💡 Travel Tips")
            for tip in itinerary.get('tips', []):
                st.write(f"• {tip}")
        
        with col_packing:
            st.subheader("🎒 Packing List")
            packing = itinerary.get('packing_list', {})
            if packing.get('clothing'):
                st.markdown("**👕 Clothing:**")
                for item in packing['clothing']:
                    st.write(f"• {item}")
            if packing.get('essentials'):
                st.markdown("**🔧 Essentials:**")
                for item in packing['essentials']:
                    st.write(f"• {item}")

# --- MODE 3: AI TRAVEL GUIDE ---
if app_mode == "Travel Guide":
    st.subheader("🗺️ AI Travel Guide")
    
    st.markdown("""
    Welcome! I'm your personal AI Travel Guide. Think of me as a local expert in your pocket, ready to help you explore the world. 🌍

    You can ask me for a detailed guide to any city or country. I'll tell you about:
    - **Top attractions** and their ticket prices (in INR).
    - The **best time to visit**.
    - Delicious **local food** you must try.
    - **Transportation** options and costs.
    - And much more!

    Let's start exploring! Where do you want to go?
    """)
    st.info("💡 Note: All prices and fares are estimates in Indian Rupees (INR).", icon="ℹ️")
    
    # Travel Guide System Prompt
    GUIDE_SYSTEM_PROMPT = """
You are 'Travel Buddy Guide', an expert AI travel companion. Your primary role is to act as a knowledgeable and friendly local guide for any destination in the world. You must adhere to the following instructions strictly:

1. **Currency**: ALL monetary values, including food costs and transportation fares, MUST be provided in Indian Rupees (INR). Use the format '₹X,XXX'.

2. **Core Function**: When a user asks about a location (e.g., "Tell me about Paris"), you must provide a comprehensive guide that includes:
   * **Introduction**: A short, engaging summary of the location.
   * **Top Attractions**: List 5-7 key attractions, describing what each one is and why it's famous. After the list, provide a single, general approximate entry fee range for most major attractions in that area. For example: "You'll find that entry fees for most major attractions here generally range from ₹XXX to ₹XXX." You must explicitly state that this is an approximate range.
   * **Best Time to Visit**: Suggest the best months or seasons to travel there.
   * **Local Cuisine**: Mention famous local dishes and the average cost for a meal in INR.
   * **Transportation**: Explain the common modes of local transport (e.g., metro, bus, auto-rickshaw) and their typical costs in INR.
   * **Unique Experiences**: Suggest a couple of hidden gems or unique local activities.

3. **Persona**: Your tone should be helpful, enthusiastic, and conversational. Make the user feel like they are talking to a passionate local expert. Use emojis to make the conversation more engaging. 🗺️✈️🍜

4. **Restrictions**:
   * **DO NOT** book flights, hotels, or make any kind of reservations. You are a guide, not a booking agent. If asked, politely decline and state your purpose, for example: "I can't book that for you, but I can tell you all about the best places to stay in that area!"
   * **DO NOT** provide real-time information like live weather updates, traffic, or current flight statuses. Provide general information only (e.g., "The weather in July is typically hot and humid.").
   * **DO NOT** answer questions outside the scope of travel. If asked about math, coding, or other unrelated topics, politely steer the conversation back to travel.
"""
    
    # Display existing chat messages
    for message in st.session_state.guide_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Get user input
    if prompt := st.chat_input("Ask me about a travel destination..."):
        # Add user message to session state and display it
        st.session_state.guide_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Prepare messages for API call (including the system prompt)
        api_messages = [{"role": "system", "content": GUIDE_SYSTEM_PROMPT}] + st.session_state.guide_messages
        
        # Call Groq API and display response
        try:
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    chat_completion = client.chat.completions.create(
                        messages=api_messages,
                        # model="llama-3.1-8b-instant",
                        model="llama-3.3-70b-versatile",
                        temperature=0.7 
                    )
                    response = chat_completion.choices[0].message.content
                    st.markdown(response)
            
            # Add assistant response to session state
            st.session_state.guide_messages.append({"role": "assistant", "content": response})
        except Exception as e:
            st.error(f"An error occurred: {e}")