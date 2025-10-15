"""
Sky Flight Response Processor
Cleans and extracts essential flight information from Sky API responses
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional


def format_datetime(dt_string: str) -> Dict[str, str]:
    """
    Format datetime string to readable format
    Input: "2025-10-13T02:15:00"
    Output: {"date": "2025-10-13", "time": "02:15", "datetime": "13 Oct 2025, 02:15 AM"}
    """
    try:
        dt = datetime.fromisoformat(dt_string)
        return {
            "date": dt.strftime("%Y-%m-%d"),
            "time": dt.strftime("%H:%M"),
            "datetime": dt.strftime("%d %b %Y, %I:%M %p")
        }
    except Exception as e:
        return {
            "date": dt_string,
            "time": "",
            "datetime": dt_string
        }


def format_duration(minutes: int) -> str:
    """
    Convert minutes to hours and minutes format
    Input: 145
    Output: "2h 25m"
    """
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours}h {mins}m"


def process_segment(segment: Dict) -> Dict[str, Any]:
    """
    Process a flight segment (one leg of the journey)
    """
    origin = segment.get("origin", {})
    destination = segment.get("destination", {})
    marketing_carrier = segment.get("marketingCarrier", {})
    operating_carrier = segment.get("operatingCarrier", {})
    
    departure = format_datetime(segment.get("departure", ""))
    arrival = format_datetime(segment.get("arrival", ""))
    
    return {
        "flight_number": f"{marketing_carrier.get('displayCode', '')}{segment.get('flightNumber', '')}",
        "airline": marketing_carrier.get("name", ""),
        "airline_code": marketing_carrier.get("displayCode", ""),
        "operating_airline": operating_carrier.get("name", ""),
        "from": {
            "airport_code": origin.get("displayCode", ""),
            "airport_name": origin.get("name", ""),
            "city": origin.get("parent", {}).get("name", ""),
            "country": origin.get("country", "")
        },
        "to": {
            "airport_code": destination.get("displayCode", ""),
            "airport_name": destination.get("name", ""),
            "city": destination.get("parent", {}).get("name", ""),
            "country": destination.get("country", "")
        },
        "departure": departure,
        "arrival": arrival,
        "duration": format_duration(segment.get("durationInMinutes", 0))
    }


def process_leg(leg: Dict) -> Dict[str, Any]:
    """
    Process a flight leg (can contain multiple segments if there are stops)
    """
    origin = leg.get("origin", {})
    destination = leg.get("destination", {})
    carriers = leg.get("carriers", {})
    marketing_carriers = carriers.get("marketing", [])
    
    departure = format_datetime(leg.get("departure", ""))
    arrival = format_datetime(leg.get("arrival", ""))
    
    # Get all airlines involved
    airlines = [carrier.get("name", "") for carrier in marketing_carriers]
    
    # Process all segments
    segments = leg.get("segments", [])
    processed_segments = [process_segment(seg) for seg in segments]
    
    return {
        "from": {
            "airport_code": origin.get("displayCode", ""),
            "airport_name": origin.get("name", ""),
            "city": origin.get("city", ""),
            "country": origin.get("country", "")
        },
        "to": {
            "airport_code": destination.get("displayCode", ""),
            "airport_name": destination.get("name", ""),
            "city": destination.get("city", ""),
            "country": destination.get("country", "")
        },
        "departure": departure,
        "arrival": arrival,
        "duration": format_duration(leg.get("durationInMinutes", 0)),
        "stops": leg.get("stopCount", 0),
        "airlines": airlines,
        "segments": processed_segments
    }


def process_itinerary(itinerary: Dict) -> Dict[str, Any]:
    """
    Process a complete flight itinerary (can be one-way or round-trip)
    """
    price = itinerary.get("price", {})
    legs = itinerary.get("legs", [])
    fare_policy = itinerary.get("farePolicy", {})
    tags = itinerary.get("tags", [])
    
    # Process all legs
    processed_legs = [process_leg(leg) for leg in legs]
    
    # Determine if it's the cheapest, shortest, etc.
    is_cheapest = "cheapest" in tags
    is_shortest = "shortest" in tags
    is_best = itinerary.get("score", 0) > 0.95  # High score indicates best option
    
    return {
        "id": itinerary.get("id", ""),
        "price": {
            "amount": price.get("raw", 0),
            "formatted": price.get("formatted", ""),
            "pricing_option_id": price.get("pricingOptionId", "")
        },
        "legs": processed_legs,
        "total_duration": format_duration(sum(leg.get("durationInMinutes", 0) for leg in legs)),
        "fare_policy": {
            "change_allowed": fare_policy.get("isChangeAllowed", False),
            "cancellation_allowed": fare_policy.get("isCancellationAllowed", False),
            "partially_refundable": fare_policy.get("isPartiallyRefundable", False)
        },
        "tags": {
            "is_cheapest": is_cheapest,
            "is_shortest": is_shortest,
            "is_best": is_best,
            "other": tags
        },
        "score": itinerary.get("score", 0)
    }


def get_flight_summary(itinerary: Dict) -> str:
    """
    Generate a human-readable summary of a flight
    """
    legs = itinerary.get("legs", [])
    if not legs:
        return "No flight information"
    
    first_leg = legs[0]
    from_city = first_leg.get("from", {}).get("city", "")
    to_city = first_leg.get("to", {}).get("city", "")
    departure = first_leg.get("departure", {}).get("datetime", "")
    price = itinerary.get("price", {}).get("formatted", "")
    duration = itinerary.get("total_duration", "")
    stops = first_leg.get("stops", 0)
    
    stop_text = "Direct" if stops == 0 else f"{stops} stop(s)"
    
    return f"{from_city} → {to_city} | {departure} | {duration} | {stop_text} | {price}"


def process_sky_flight_response(raw_response: Dict) -> Dict[str, Any]:
    """
    Main processor function to clean Sky API flight response
    """
    if not raw_response.get("status"):
        return {
            "success": False,
            "error": raw_response.get("message", "Unknown error"),
            "flights": []
        }
    
    data = raw_response.get("data", {})
    itineraries = data.get("itineraries", [])
    context = data.get("context", {})
    filter_stats = data.get("filterStats", {})
    
    # Process all flight options
    processed_flights = [process_itinerary(itin) for itin in itineraries]
    
    # Sort by price (cheapest first)
    processed_flights.sort(key=lambda x: x["price"]["amount"])
    
    # Get cheapest and shortest flights
    cheapest_flight = processed_flights[0] if processed_flights else None
    shortest_flight = min(processed_flights, key=lambda x: x["legs"][0]["duration"]) if processed_flights else None
    
    # Extract carrier information
    carriers = filter_stats.get("carriers", [])
    airlines_list = [
        {
            "name": carrier.get("name", ""),
            "code": carrier.get("alternateId", ""),
            "logo": carrier.get("logoUrl", "")
        }
        for carrier in carriers
    ]
    
    # Extract price range
    stop_prices = filter_stats.get("stopPrices", {})
    direct_flight_price = stop_prices.get("direct", {})
    
    return {
        "success": True,
        "search_info": {
            "session_id": context.get("sessionId", ""),
            "total_results": context.get("totalResults", 0),
            "status": context.get("status", "")
        },
        "summary": {
            "total_flights": len(processed_flights),
            "cheapest_price": cheapest_flight["price"]["formatted"] if cheapest_flight else "N/A",
            "direct_flight_available": direct_flight_price.get("isPresent", False),
            "direct_flight_price": direct_flight_price.get("formattedPrice", "N/A"),
            "airlines": airlines_list
        },
        "flights": processed_flights,
        "quick_picks": {
            "cheapest": cheapest_flight,
            "shortest": shortest_flight
        }
    }


def save_cleaned_response(raw_response: Dict, output_file: str = "cleaned_sky_flights.json"):
    """
    Process and save cleaned flight response to a file
    """
    cleaned_data = process_sky_flight_response(raw_response)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(cleaned_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Cleaned flight data saved to {output_file}")
    return cleaned_data


def print_flight_summary(cleaned_data: Dict):
    """
    Print a readable summary of flights
    """
    if not cleaned_data.get("success"):
        print(f"❌ Error: {cleaned_data.get('error')}")
        return
    
    summary = cleaned_data.get("summary", {})
    flights = cleaned_data.get("flights", [])
    
    print("\n" + "="*80)
    print("FLIGHT SEARCH RESULTS")
    print("="*80)
    print(f"Total Flights Found: {summary.get('total_flights', 0)}")
    print(f"Cheapest Price: {summary.get('cheapest_price', 'N/A')}")
    print(f"Direct Flight Available: {summary.get('direct_flight_available', False)}")
    if summary.get('direct_flight_available'):
        print(f"Direct Flight Price: {summary.get('direct_flight_price', 'N/A')}")
    print("\nAirlines:")
    for airline in summary.get("airlines", []):
        print(f"  • {airline.get('name')} ({airline.get('code')})")
    
    print("\n" + "-"*80)
    print("TOP 5 FLIGHT OPTIONS")
    print("-"*80)
    
    for i, flight in enumerate(flights[:5], 1):
        leg = flight["legs"][0]
        tags = flight["tags"]
        
        print(f"\n{i}. {get_flight_summary(flight)}")
        
        # Show special tags
        special_tags = []
        if tags.get("is_cheapest"):
            special_tags.append("💰 CHEAPEST")
        if tags.get("is_shortest"):
            special_tags.append("⚡ SHORTEST")
        if tags.get("is_best"):
            special_tags.append("⭐ BEST VALUE")
        
        if special_tags:
            print(f"   {' | '.join(special_tags)}")
        
        # Show flight details
        for segment in leg["segments"]:
            print(f"   ✈️  {segment['flight_number']} - {segment['airline']}")
            print(f"      {segment['from']['airport_code']} {segment['departure']['time']} → "
                  f"{segment['to']['airport_code']} {segment['arrival']['time']} ({segment['duration']})")
        
        # Show fare policy
        policy = flight["fare_policy"]
        policy_icons = []
        if policy.get("change_allowed"):
            policy_icons.append("✓ Changeable")
        if policy.get("cancellation_allowed"):
            policy_icons.append("✓ Refundable")
        if not policy.get("change_allowed") and not policy.get("cancellation_allowed"):
            policy_icons.append("✗ Non-refundable")
        
        if policy_icons:
            print(f"   Policy: {' | '.join(policy_icons)}")
    
    print("\n" + "="*80)


# Main execution example
if __name__ == "__main__":
    # Load raw response
    try:
        with open("raw_sky_flights_response.json", "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        
        print("Processing flight data...")
        cleaned_data = save_cleaned_response(raw_data, "cleaned_sky_flights.json")
        
        print_flight_summary(cleaned_data)
        
    except FileNotFoundError:
        print("❌ Error: raw_sky_flights_response.json not found")
        print("   Please run a flight search first using main2.py")
    except Exception as e:
        print(f"❌ Error processing flight data: {e}")
        import traceback
        traceback.print_exc()
