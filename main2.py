import os
import requests
import json
from fastapi import FastAPI
from dotenv import load_dotenv
from sky_flight_processor import process_sky_flight_response, save_cleaned_response
from booking_hotel_processor import process_booking_hotel_data

# Load environment variables from .env file
load_dotenv()

app = FastAPI()

# --- Helper Functions ---

def get_entity_id_from_api(city_name: str, market: str = "IN"):
    """
    Get entity ID for a city from Sky API and save to centralized file
    Returns the entity ID in format like "BOM", "DEL"
    Saves to a centralized entities file (sky_entities.json)
    """
    url = "https://flights-sky.p.rapidapi.com/flights/auto-complete"
    querystring = {
        "query": city_name,
        "market": market
    }
    
    headers = {
        "x-rapidapi-key": os.getenv("RAPIDAPI_KEY"),
        "x-rapidapi-host": "flights-sky.p.rapidapi.com"
    }
    
    try:
        print(f"🔍 Getting entity ID for '{city_name}' from API...")
        response = requests.get(url, headers=headers, params=querystring, timeout=30)
        data = response.json()
        
        # Check if we have a successful response
        entity_id = None
        entity_title = ""
        
        if data.get("status"):
            items = data.get("data", [])
            
            if not items:
                print(f"❌ No data returned for {city_name}")
                return None
            
            # First, try to find an airport
            for item in items:
                # Get the skyId from navigation.relevantFlightParams
                navigation = item.get("navigation", {})
                flight_params = navigation.get("relevantFlightParams", {})
                entity_id = flight_params.get("skyId", "")
                
                # Get presentation info
                presentation = item.get("presentation", {})
                suggestion_title = presentation.get("suggestionTitle", "")
                
                # Check if it's an airport
                entity_type = navigation.get("entityType", "")
                if entity_type == "AIRPORT" or "airport" in suggestion_title.lower():
                    entity_title = suggestion_title
                    print(f"✅ Found airport entity ID for {city_name}: {entity_id}")
                    print(f"   Title: {suggestion_title}")
                    break
            
            # If no airport found, use the first result
            if not entity_id and items:
                first_item = items[0]
                navigation = first_item.get("navigation", {})
                flight_params = navigation.get("relevantFlightParams", {})
                entity_id = flight_params.get("skyId", "")
                
                presentation = first_item.get("presentation", {})
                suggestion_title = presentation.get("suggestionTitle", "")
                entity_title = suggestion_title
                print(f"⚠️ No airport found, using first result for {city_name}: {entity_id}")
                print(f"   Title: {suggestion_title}")
        
        # Save entity ID to centralized file
        if entity_id:
            try:
                # Load existing entities
                entities_file = "sky_entities.json"
                if os.path.exists(entities_file):
                    with open(entities_file, "r", encoding="utf-8") as f:
                        all_entities = json.load(f)
                else:
                    all_entities = {}
                
                # Add/Update this city's entity
                all_entities[city_name.lower()] = {
                    "entity_id": entity_id,
                    "title": entity_title
                }
                
                # Save back to file
                with open(entities_file, "w", encoding="utf-8") as f:
                    json.dump(all_entities, f, indent=2, ensure_ascii=False)
                
                print(f"💾 Entity ID saved to {entities_file}")
                return entity_id
            except Exception as e:
                print(f"❌ Error saving entity ID: {e}")
        
        print(f"❌ Could not find entity ID for {city_name}")
        return None
        
    except Exception as e:
        print(f"❌ Error fetching entity ID: {e}")
        import traceback
        traceback.print_exc()
        return None

def get_entity_id_from_file(city_name: str):
    """
    Get entity ID from centralized entities file
    Returns None if not found
    """
    entities_file = "sky_entities.json"
    
    try:
        if os.path.exists(entities_file):
            with open(entities_file, "r", encoding="utf-8") as f:
                all_entities = json.load(f)
                city_key = city_name.lower()
                
                if city_key in all_entities:
                    entity_id = all_entities[city_key].get("entity_id")
                    print(f"📂 Loaded entity ID from file for {city_name}: {entity_id}")
                    return entity_id
                else:
                    print(f"📂 No saved entity found for {city_name}")
                    return None
        else:
            print(f"📂 No entities file found")
            return None
    except Exception as e:
        print(f"❌ Error reading entities file: {e}")
        return None

def get_entity_id(city_name: str, market: str = "IN", force_refresh: bool = False):
    """
    Get entity ID for a city - first tries to load from file, then from API
    
    Args:
        city_name: Name of the city
        market: Market code (default: "IN")
        force_refresh: If True, always fetch from API (default: False)
    
    Returns:
        Entity ID string or None
    """
    # If force_refresh is False, try to get from file first
    if not force_refresh:
        entity_id = get_entity_id_from_file(city_name)
        if entity_id:
            return entity_id
    
    # If not found in file or force_refresh is True, get from API
    return get_entity_id_from_api(city_name, market)

def search_flights_sky(from_entity_id: str, to_entity_id: str, departure_date: str,
                       market: str = "IN", currency: str = "INR"):
    """
    Search one-way flights using Sky API
    """
    url = "https://flights-sky.p.rapidapi.com/flights/search-one-way"
    
    querystring = {
        "fromEntityId": from_entity_id,
        "toEntityId": to_entity_id,
        "departDate": departure_date,
        "market": market,
        "currency": currency
    }
    
    headers = {
        "x-rapidapi-key": os.getenv("RAPIDAPI_KEY"),
        "x-rapidapi-host": "flights-sky.p.rapidapi.com"
    }
    
    try:
        print(f"🔍 Searching flights with parameters:")
        print(f"   fromEntityId: {from_entity_id}")
        print(f"   toEntityId: {to_entity_id}")
        print(f"   departDate: {departure_date}")
        print(f"   market: {market}")
        print(f"   currency: {currency}")
        
        response = requests.get(url, headers=headers, params=querystring, timeout=30)
        result = response.json()
        
        print(f"✅ Flight search response status: {result.get('status')}")
        if not result.get('status'):
            print(f"❌ Error message: {result.get('message')}")
        
        return result
    except Exception as e:
        print(f"❌ Error searching flights: {e}")
        import traceback
        traceback.print_exc()
        return {"status": False, "error": str(e)}

# --- Hotel Search Functions (Booking.com) ---

def get_hotel_destination_id_from_api(city_name: str):
    """
    Get destination ID for a city from Booking.com API and save to centralized file
    Returns a tuple: (dest_id, search_type) like ("-2092174", "CITY")
    """
    url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchDestination"
    querystring = {"query": city_name}
    
    headers = {
        "x-rapidapi-key": os.getenv("HOTEL_API_KEY"),
        "x-rapidapi-host": "booking-com15.p.rapidapi.com"
    }
    
    try:
        print(f"🔍 Getting hotel destination ID for '{city_name}' from API...")
        response = requests.get(url, headers=headers, params=querystring, timeout=30)
        data = response.json()
        
        print(f"Response status: {data.get('status')}")
        
        dest_id = None
        search_type = None
        dest_title = ""
        
        # Check if we have a successful response
        if data.get("status") and data.get("data"):
            items = data.get("data", [])
            print(f"Found {len(items)} destinations")
            
            # Priority 1: Indian city
            for item in items:
                dest_type = item.get("dest_type", "")
                dest_id = item.get("dest_id", "")
                dest_name = item.get("name", "")
                country = item.get("country", "")
                
                if dest_type == "city" and country == "India":
                    search_type = "CITY"
                    dest_title = dest_name
                    print(f"✅ Found Indian city: {dest_name} (ID: {dest_id}, Type: {search_type})")
                    break
            
            # Priority 2: Indian region (for places like Goa)
            if not dest_id:
                for item in items:
                    dest_type = item.get("dest_type", "")
                    dest_id = item.get("dest_id", "")
                    dest_name = item.get("name", "")
                    country = item.get("country", "")
                    
                    if dest_type == "region" and country == "India":
                        search_type = "REGION"
                        dest_title = dest_name
                        print(f"✅ Found Indian region: {dest_name} (ID: {dest_id}, Type: {search_type})")
                        break
            
            # Priority 3: Any city (regardless of country)
            if not dest_id:
                for item in items:
                    dest_type = item.get("dest_type", "")
                    dest_id = item.get("dest_id", "")
                    dest_name = item.get("name", "")
                    
                    if dest_type == "city":
                        search_type = "CITY"
                        dest_title = dest_name
                        print(f"✅ Found city: {dest_name} (ID: {dest_id}, Type: {search_type})")
                        break
            
            # Priority 4: Use the first result
            if not dest_id and items:
                first_item = items[0]
                dest_id = first_item.get("dest_id", "")
                dest_name = first_item.get("name", "")
                dest_type = first_item.get("dest_type", "")
                search_type = dest_type.upper() if dest_type else "CITY"
                dest_title = dest_name
                print(f"⚠️ Using first result: {dest_name} (Type: {search_type}, ID: {dest_id})")
        
        # Save to centralized file
        if dest_id:
            try:
                # Load existing hotel destinations
                hotels_file = "hotel_destinations.json"
                if os.path.exists(hotels_file):
                    with open(hotels_file, "r", encoding="utf-8") as f:
                        all_destinations = json.load(f)
                else:
                    all_destinations = {}
                
                # Add/Update this city's destination
                all_destinations[city_name.lower()] = {
                    "dest_id": str(dest_id),
                    "search_type": search_type,
                    "title": dest_title
                }
                
                # Save back to file
                with open(hotels_file, "w", encoding="utf-8") as f:
                    json.dump(all_destinations, f, indent=2, ensure_ascii=False)
                
                print(f"💾 Hotel destination ID saved to {hotels_file}")
                return str(dest_id), search_type
            except Exception as e:
                print(f"❌ Error saving destination ID: {e}")
        
        print(f"❌ Could not find destination ID for '{city_name}'")
        return None, None
        
    except Exception as e:
        print(f"❌ Error fetching destination ID: {e}")
        import traceback
        traceback.print_exc()
        return None, None

def get_hotel_destination_id_from_file(city_name: str):
    """
    Get hotel destination ID from centralized file
    Returns tuple: (dest_id, search_type) or (None, None)
    """
    hotels_file = "hotel_destinations.json"
    
    try:
        if os.path.exists(hotels_file):
            with open(hotels_file, "r", encoding="utf-8") as f:
                all_destinations = json.load(f)
                city_key = city_name.lower()
                
                if city_key in all_destinations:
                    dest_info = all_destinations[city_key]
                    dest_id = dest_info.get("dest_id")
                    search_type = dest_info.get("search_type")
                    print(f"📂 Loaded hotel destination from file for {city_name}: {dest_id} ({search_type})")
                    return dest_id, search_type
                else:
                    print(f"📂 No saved hotel destination found for {city_name}")
                    return None, None
        else:
            print(f"📂 No hotel destinations file found")
            return None, None
    except Exception as e:
        print(f"❌ Error reading hotel destinations file: {e}")
        return None, None

def get_hotel_destination_id(city_name: str, force_refresh: bool = False):
    """
    Get destination ID for a city - first tries to load from file, then from API
    Returns a tuple: (dest_id, search_type) like ("-2092174", "CITY")
    """
    # If force_refresh is False, try to get from file first
    if not force_refresh:
        dest_id, search_type = get_hotel_destination_id_from_file(city_name)
        if dest_id and search_type:
            return dest_id, search_type
    
    # If not found in file or force_refresh is True, get from API
    return get_hotel_destination_id_from_api(city_name)

def search_hotels_booking(dest_id: str, check_in_date: str, check_out_date: str,
                         adults: str = "1", children_age: str = "0,17",
                         room_qty: str = "1", page_number: str = "1",
                         search_type: str = "CITY"):
    """
    Search hotels using Booking.com API
    Note: search_type should match the destination type (CITY, REGION, etc.)
    """
    url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchHotels"
    
    querystring = {
        "dest_id": dest_id,
        "search_type": search_type,
        "arrival_date": check_in_date,
        "departure_date": check_out_date,
        "adults": adults,
        "children_age": children_age,
        "room_qty": room_qty,
        "page_number": page_number,
        "units": "metric",
        "temperature_unit": "c",
        "languagecode": "en-us",
        "currency_code": "INR"
    }
    
    headers = {
        "x-rapidapi-key": os.getenv("HOTEL_API_KEY"),
        "x-rapidapi-host": "booking-com15.p.rapidapi.com"
    }
    
    try:
        print(f"🔍 Searching hotels with parameters:")
        print(f"   dest_id: {dest_id}")
        print(f"   search_type: {search_type}")
        print(f"   arrival_date: {check_in_date}")
        print(f"   departure_date: {check_out_date}")
        print(f"   adults: {adults}")
        
        response = requests.get(url, headers=headers, params=querystring, timeout=30)
        result = response.json()
        
        print(f"✅ Hotel search response status: {result.get('status')}")
        if not result.get('status'):
            print(f"❌ Error message: {result.get('message')}")
        
        return result
    except Exception as e:
        print(f"❌ Error searching hotels: {e}")
        import traceback
        traceback.print_exc()
        return {"status": False, "error": str(e)}

# --- API Endpoints ---

@app.get("/")
def read_root():
    return {
        "message": "Travel Buddy - Sky API (Flights) + Booking.com (Hotels) is running!",
        "endpoints": [
            "/search-flights-sky - Search one-way flights (Sky API)",
            "/search-return-flights-sky - Search return flights (Sky API)",
            "/search-hotels - Search hotels (Booking.com)"
        ],
        "description": "Combined flight and hotel search API"
    }

@app.get("/search-flights-sky")
def search_flights_get(
    origin: str,
    destination: str, 
    departure_date: str,
    market: str = "IN",
    currency: str = "INR",
    force_refresh: bool = False
):
    """
    Search for flights using Sky API (One-step process)
    
    This endpoint automatically:
    1. Gets entity IDs for origin and destination cities (from saved files or API)
    2. Saves entity IDs to files for future use
    3. Searches for flights using those entity IDs
    4. Returns flight results
    
    Example: /search-flights-sky?origin=Mumbai&destination=Delhi&departure_date=2025-10-10
    
    Parameters:
    - origin: Origin city name (e.g., "Mumbai")
    - destination: Destination city name (e.g., "Delhi")
    - departure_date: Departure date in YYYY-MM-DD format
    - market: Market code (default: "IN")
    - currency: Currency code (default: "INR")
    - force_refresh: If true, fetch fresh entity IDs from API (default: false)
    """
    print(f"📍 Received GET request to search flights from {origin} to {destination}")
    
    # Step 1: Get entity IDs for both cities (automatically saves to files)
    print(f"\n🔍 Step 1: Getting entity IDs...")
    from_entity_id = get_entity_id(origin, market, force_refresh)
    to_entity_id = get_entity_id(destination, market, force_refresh)
    
    if not from_entity_id:
        return {"error": f"Could not find entity ID for '{origin}'"}
    if not to_entity_id:
        return {"error": f"Could not find entity ID for '{destination}'"}
    
    print(f"✅ Entity IDs obtained: {origin}={from_entity_id}, {destination}={to_entity_id}")
    
    # Step 2: Search for flights
    print(f"\n✈️  Step 2: Searching flights: {from_entity_id} → {to_entity_id}")
    raw_flight_data = search_flights_sky(
        from_entity_id=from_entity_id,
        to_entity_id=to_entity_id,
        departure_date=departure_date,
        market=market,
        currency=currency
    )
    
    # Step 3: Save the raw response to a JSON file
    try:
        with open("raw_sky_flights_response.json", "w", encoding="utf-8") as f:
            json.dump(raw_flight_data, f, indent=2, ensure_ascii=False)
        print("✅ Raw flight response saved to raw_sky_flights_response.json")
    except Exception as e:
        print(f"❌ Error saving raw flight response: {e}")
    
    # Step 4: Process and save cleaned response
    try:
        cleaned_data = save_cleaned_response(raw_flight_data, "cleaned_sky_flights.json")
        print(f"✅ Cleaned flight data saved with {cleaned_data.get('summary', {}).get('total_flights', 0)} flights")
    except Exception as e:
        print(f"❌ Error processing flight data: {e}")
    
    # Step 5: Return the cleaned data
    return cleaned_data if 'cleaned_data' in locals() else raw_flight_data

@app.get("/search-return-flights-sky")
def search_return_flights_get(
    origin: str,
    destination: str, 
    return_date: str,
    market: str = "IN",
    currency: str = "INR",
    force_refresh: bool = False
):
    """
    Search for RETURN flights using Sky API (Reverses origin/destination)
    
    This endpoint is used to search for the return journey.
    It automatically reverses the origin and destination.
    
    Example: If you went Mumbai → Delhi, this searches Delhi → Mumbai for return
    
    Example: /search-return-flights-sky?origin=Mumbai&destination=Delhi&return_date=2025-10-15
    
    Parameters:
    - origin: ORIGINAL origin city (e.g., "Mumbai" - where you started)
    - destination: ORIGINAL destination city (e.g., "Delhi" - where you went)
    - return_date: Return flight date in YYYY-MM-DD format
    - market: Market code (default: "IN")
    - currency: Currency code (default: "INR")
    - force_refresh: If true, fetch fresh entity IDs from API (default: false)
    
    Note: This endpoint searches from destination → origin (reversed)
    """
    print(f"📍 Received GET request for RETURN flights")
    print(f"   Original journey: {origin} → {destination}")
    print(f"   Return journey: {destination} → {origin}")
    
    # Step 1: Get entity IDs for both cities (automatically saves to files)
    print(f"\n🔍 Step 1: Getting entity IDs...")
    from_entity_id = get_entity_id(destination, market, force_refresh)  # Reversed!
    to_entity_id = get_entity_id(origin, market, force_refresh)  # Reversed!
    
    if not from_entity_id:
        return {"error": f"Could not find entity ID for '{destination}'"}
    if not to_entity_id:
        return {"error": f"Could not find entity ID for '{origin}'"}
    
    print(f"✅ Entity IDs obtained: {destination}={from_entity_id}, {origin}={to_entity_id}")
    
    # Step 2: Search for return flights (reversed route)
    print(f"\n🔙 Step 2: Searching RETURN flights: {from_entity_id} → {to_entity_id}")
    raw_flight_data = search_flights_sky(
        from_entity_id=from_entity_id,
        to_entity_id=to_entity_id,
        departure_date=return_date,
        market=market,
        currency=currency
    )
    
    # Step 3: Save the raw response to a JSON file
    try:
        with open("raw_sky_return_flights_response.json", "w", encoding="utf-8") as f:
            json.dump(raw_flight_data, f, indent=2, ensure_ascii=False)
        print("✅ Raw return flight response saved to raw_sky_return_flights_response.json")
    except Exception as e:
        print(f"❌ Error saving raw return flight response: {e}")
    
    # Step 4: Process and save cleaned response
    try:
        cleaned_data = save_cleaned_response(raw_flight_data, "cleaned_sky_return_flights.json")
        print(f"✅ Cleaned return flight data saved with {cleaned_data.get('summary', {}).get('total_flights', 0)} flights")
    except Exception as e:
        print(f"❌ Error processing return flight data: {e}")
    
    # Step 5: Return the cleaned data
    return cleaned_data if 'cleaned_data' in locals() else raw_flight_data

@app.get("/search-hotels")
def search_hotels_get(
    city_name: str,
    check_in_date: str,
    check_out_date: str,
    adults: str = "1",
    children_age: str = "0,17",
    room_qty: str = "1",
    page_number: str = "1",
    force_refresh: bool = False
):
    """
    Search for hotels using Booking.com API (One-step process)
    
    This endpoint automatically:
    1. Gets destination ID for the city (from saved file or API)
    2. Saves destination ID to file for future use
    3. Searches for hotels using that destination ID
    4. Returns hotel results
    
    Example: /search-hotels?city_name=Mumbai&check_in_date=2025-10-15&check_out_date=2025-10-20&adults=2
    
    Parameters:
    - city_name: City name (e.g., "Mumbai", "Delhi", "Goa")
    - check_in_date: Check-in date in YYYY-MM-DD format
    - check_out_date: Check-out date in YYYY-MM-DD format
    - adults: Number of adults (default: "1")
    - children_age: Ages of children, comma-separated (default: "0,17")
    - room_qty: Number of rooms (default: "1")
    - page_number: Page number for pagination (default: "1")
    - force_refresh: If true, fetch fresh destination ID from API (default: false)
    """
    print(f"🏨 Received GET request to search hotels in {city_name}")
    
    # Step 1: Get destination ID and search type for the city (automatically saves to file)
    print(f"\n🔍 Step 1: Getting destination ID...")
    dest_id, search_type = get_hotel_destination_id(city_name, force_refresh)
    
    if not dest_id:
        return {"error": f"Could not find destination ID for '{city_name}'"}
    
    print(f"✅ Destination ID obtained: {city_name} = {dest_id} (Type: {search_type})")
    
    # Step 2: Search for hotels
    print(f"\n🏨 Step 2: Searching hotels in {dest_id}...")
    raw_hotel_data = search_hotels_booking(
        dest_id=dest_id,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        adults=adults,
        children_age=children_age,
        room_qty=room_qty,
        page_number=page_number,
        search_type=search_type
    )
    
    # Step 3: Save the raw response to a JSON file
    try:
        with open("raw_booking_hotels_response.json", "w", encoding="utf-8") as f:
            json.dump(raw_hotel_data, f, indent=2, ensure_ascii=False)
        print("✅ Raw hotel response saved to raw_booking_hotels_response.json")
    except Exception as e:
        print(f"❌ Error saving raw hotel response: {e}")
    
    # Step 4: Process and save cleaned response
    try:
        clean_hotels = process_booking_hotel_data(raw_hotel_data)
        
        # Convert to dict format
        clean_data = [hotel.model_dump() for hotel in clean_hotels]
        
        # Save cleaned data
        with open("cleaned_booking_hotels.json", "w", encoding="utf-8") as f:
            json.dump(clean_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Cleaned hotel data saved with {len(clean_hotels)} hotels")
        
        # Return cleaned data
        return {
            "status": "success",
            "total_hotels": len(clean_hotels),
            "hotels": clean_data
        }
    except Exception as e:
        print(f"❌ Error processing hotel data: {e}")
        import traceback
        traceback.print_exc()
        # Return raw data if processing fails
        return raw_hotel_data

# Run with: uvicorn main2:app --reload --port 8002
