import json
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import re

class CleanBookingHotel(BaseModel):
    """Cleaned hotel data from Booking.com"""
    # Basic Information
    hotel_id: int
    hotel_name: str
    star_rating: int
    
    # Review Information
    review_score: float
    review_count: int
    review_word: str
    
    # Location Information
    area: str
    distance_from_downtown: str
    distance_from_beach: Optional[str] = None
    latitude: float
    longitude: float
    
    # Room Information
    room_type: Optional[str] = None
    room_size: Optional[str] = None
    beds: Optional[str] = None
    
    # Pricing Information
    base_price: float
    currency: str
    taxes_and_fees: float
    total_price: float
    original_price: Optional[float] = None
    has_discount: bool = False
    
    # Photos
    main_photo_url: str
    all_photo_urls: List[str]
    
    # Hotel Features
    is_preferred: bool
    is_preferred_plus: bool = False
    has_free_cancellation: bool = False
    has_breakfast: bool = False
    is_beachfront: bool = False
    no_prepayment: bool = False
    
    # Check-in/Check-out
    check_in_from: str
    check_in_until: str
    check_out_from: str
    check_out_until: str
    check_in_date: str
    check_out_date: str

def parse_accessibility_label(accessibility_label: str) -> Dict[str, Any]:
    """
    Parse the accessibility label to extract area, distance, room info, price, and features
    Example: "Taj Lands End.\n5 out of 5 stars.\nThis is a Preferred property.\n8.4 Very Good 2950 reviews.\n‎Bandra‬ • ‎7.1 km from downtown‬\n‎1.9 km from beach‬.\n Private suite – 63 m² : 1 bed • 1 bedroom • 1 living room • 2 bathrooms.\n260495 INR.\n+46889 INR taxes and charges.\nFree cancellation."
    """
    result = {
        'area': 'Unknown',
        'distance_from_downtown': 'Unknown',
        'distance_from_beach': None,
        'room_type': None,
        'room_size': None,
        'beds': None,
        'has_free_cancellation': False,
        'has_breakfast': False,
        'is_beachfront': False,
        'no_prepayment': False,
        'is_preferred_plus': False,
        'original_price': None,
        'has_discount': False
    }
    
    try:
        # Extract area and distances (between ‎ and ‬ characters)
        area_pattern = r'‎([^‬]+)‬'
        areas = re.findall(area_pattern, accessibility_label)
        
        if areas:
            # First area is usually the neighborhood
            result['area'] = areas[0].strip()
            
            # Look for distance from downtown
            for area_text in areas:
                if 'km from downtown' in area_text:
                    result['distance_from_downtown'] = area_text.strip()
                elif 'In downtown' in area_text:
                    result['distance_from_downtown'] = 'In downtown'
                    result['area'] = 'Downtown'
                elif 'km from beach' in area_text:
                    result['distance_from_beach'] = area_text.strip()
                elif area_text.strip() == 'Beachfront':
                    result['is_beachfront'] = True
                    result['distance_from_beach'] = 'Beachfront'
        
        # Extract room information
        room_pattern = r'(Private suite|Entire apartment|Hotel room)[^\.]*'
        room_match = re.search(room_pattern, accessibility_label)
        if room_match:
            room_info = room_match.group(0)
            result['room_type'] = room_match.group(1)
            
            # Extract room size
            size_match = re.search(r'(\d+)\s*m²', room_info)
            if size_match:
                result['room_size'] = f"{size_match.group(1)} m²"
            
            # Extract bed info
            bed_match = re.search(r'(\d+)\s*beds?', room_info)
            if bed_match:
                result['beds'] = f"{bed_match.group(1)} bed{'s' if int(bed_match.group(1)) > 1 else ''}"
        
        # Check for features
        if 'Free cancellation' in accessibility_label:
            result['has_free_cancellation'] = True
        if 'Breakfast included' in accessibility_label:
            result['has_breakfast'] = True
        if 'No prepayment needed' in accessibility_label:
            result['no_prepayment'] = True
        if 'Preferred Plus' in accessibility_label:
            result['is_preferred_plus'] = True
        
        # Check for discount
        if 'Original price' in accessibility_label:
            result['has_discount'] = True
            # Extract original price
            orig_price_match = re.search(r'Original price\s+([\d,]+)\s*INR', accessibility_label)
            if orig_price_match:
                result['original_price'] = float(orig_price_match.group(1).replace(',', ''))
    
    except Exception as e:
        print(f"Error parsing accessibility label: {e}")
    
    return result

def process_booking_hotel_data(raw_data: Dict[str, Any]) -> List[CleanBookingHotel]:
    """
    Process raw hotel data from Booking.com API and return cleaned hotel objects
    """
    clean_hotels = []
    
    if not raw_data.get("status"):
        error_msg = raw_data.get("message", "Unknown error")
        print(f"❌ API response status is False: {error_msg}")
        return clean_hotels
    
    data = raw_data.get("data", {})
    hotels = data.get("hotels", [])
    
    print(f"Found {len(hotels)} hotels to process")
    
    for hotel_data in hotels:
        try:
            property_data = hotel_data.get("property", {})
            
            # Parse accessibility label for additional info
            accessibility_label = hotel_data.get("accessibilityLabel", "")
            parsed_info = parse_accessibility_label(accessibility_label)
            
            # Extract pricing information
            price_breakdown = property_data.get("priceBreakdown", {})
            gross_price = price_breakdown.get("grossPrice", {})
            excluded_price = price_breakdown.get("excludedPrice", {})
            
            base_price = float(gross_price.get("value", 0))
            taxes_and_fees = float(excluded_price.get("value", 0))
            total_price = base_price + taxes_and_fees
            currency = gross_price.get("currency", "INR")
            
            # Extract check-in/check-out information
            checkin_info = property_data.get("checkin", {})
            checkout_info = property_data.get("checkout", {})
            
            check_in_from = checkin_info.get("fromTime", "Unknown")
            check_in_until = checkin_info.get("untilTime", "Unknown")
            check_out_from = checkout_info.get("fromTime", "Unknown")
            check_out_until = checkout_info.get("untilTime", "Unknown")
            
            check_in_date = property_data.get("checkinDate", "")
            check_out_date = property_data.get("checkoutDate", "")
            
            # Extract photo URLs
            photo_urls = property_data.get("photoUrls", [])
            main_photo_url = photo_urls[0] if photo_urls else ""
            
            # Create CleanBookingHotel object
            clean_hotel = CleanBookingHotel(
                # Basic Information
                hotel_id=hotel_data.get("hotel_id", 0),
                hotel_name=property_data.get("name", "Unknown Hotel"),
                star_rating=property_data.get("propertyClass", 0),
                
                # Review Information
                review_score=float(property_data.get("reviewScore", 0.0)),
                review_count=property_data.get("reviewCount", 0),
                review_word=property_data.get("reviewScoreWord", "Unknown"),
                
                # Location Information
                area=parsed_info['area'],
                distance_from_downtown=parsed_info['distance_from_downtown'],
                distance_from_beach=parsed_info['distance_from_beach'],
                latitude=property_data.get("latitude", 0.0),
                longitude=property_data.get("longitude", 0.0),
                
                # Room Information
                room_type=parsed_info['room_type'],
                room_size=parsed_info['room_size'],
                beds=parsed_info['beds'],
                
                # Pricing Information
                base_price=base_price,
                currency=currency,
                taxes_and_fees=taxes_and_fees,
                total_price=total_price,
                original_price=parsed_info['original_price'],
                has_discount=parsed_info['has_discount'],
                
                # Photos
                main_photo_url=main_photo_url,
                all_photo_urls=photo_urls,
                
                # Hotel Features
                is_preferred=property_data.get("isPreferred", False),
                is_preferred_plus=parsed_info['is_preferred_plus'],
                has_free_cancellation=parsed_info['has_free_cancellation'],
                has_breakfast=parsed_info['has_breakfast'],
                is_beachfront=parsed_info['is_beachfront'],
                no_prepayment=parsed_info['no_prepayment'],
                
                # Check-in/Check-out
                check_in_from=check_in_from,
                check_in_until=check_in_until,
                check_out_from=check_out_from,
                check_out_until=check_out_until,
                check_in_date=check_in_date,
                check_out_date=check_out_date
            )
            
            clean_hotels.append(clean_hotel)
            
        except Exception as e:
            print(f"❌ Error processing hotel {hotel_data.get('hotel_id', 'unknown')}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"✅ Successfully processed {len(clean_hotels)} hotels")
    return clean_hotels

def main():
    """
    Main function to read raw_booking_hotels_response.json and process it
    """
    try:
        # Read the raw response file
        with open("raw_booking_hotels_response.json", "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        
        print("✅ Raw Booking.com hotel response file loaded successfully\n")
        
        # Process the data
        clean_hotels = process_booking_hotel_data(raw_data)
        
        # Display the results
        print(f"\n{'='*120}")
        print(f"CLEANED BOOKING.COM HOTEL DATA - {len(clean_hotels)} hotels found")
        print(f"{'='*120}\n")
        
        for i, hotel in enumerate(clean_hotels[:5], 1):  # Show first 5 hotels
            print(f"{'─'*120}")
            print(f"HOTEL {i}: {hotel.hotel_name}")
            print(f"{'─'*120}")
            
            # Basic info
            stars = "★" * hotel.star_rating
            print(f"⭐ Rating:          {stars} ({hotel.star_rating} stars)")
            print(f"📊 Reviews:         {hotel.review_score}/10 ({hotel.review_word}) - {hotel.review_count:,} reviews")
            
            # Location
            print(f"📍 Location:        {hotel.area}")
            print(f"   Distance:        {hotel.distance_from_downtown}")
            if hotel.distance_from_beach:
                print(f"   Beach:           {hotel.distance_from_beach}")
            if hotel.is_beachfront:
                print(f"   🏖️  Beachfront property")
            
            # Room info
            if hotel.room_type:
                room_info = hotel.room_type
                if hotel.room_size:
                    room_info += f" - {hotel.room_size}"
                if hotel.beds:
                    room_info += f" - {hotel.beds}"
                print(f"🏨 Room:            {room_info}")
            
            # Price
            print(f"💰 Pricing:")
            if hotel.has_discount and hotel.original_price:
                discount_pct = ((hotel.original_price - hotel.base_price) / hotel.original_price) * 100
                print(f"   Original:        ₹{hotel.original_price:,.2f} (Save {discount_pct:.0f}%)")
            print(f"   Base Price:      ₹{hotel.base_price:,.2f}")
            print(f"   Taxes & Fees:    +₹{hotel.taxes_and_fees:,.2f}")
            print(f"   Total:           ₹{hotel.total_price:,.2f} {hotel.currency}")
            
            # Features
            features = []
            if hotel.is_preferred:
                features.append("✨ Preferred")
            if hotel.is_preferred_plus:
                features.append("⭐ Preferred Plus")
            if hotel.has_free_cancellation:
                features.append("🔄 Free Cancellation")
            if hotel.has_breakfast:
                features.append("🍳 Breakfast Included")
            if hotel.no_prepayment:
                features.append("💳 No Prepayment")
            
            if features:
                print(f"✨ Features:        {' | '.join(features)}")
            
            # Check-in/out
            print(f"🕐 Check-in:        {hotel.check_in_from} - {hotel.check_in_until} ({hotel.check_in_date})")
            print(f"🕐 Check-out:       {hotel.check_out_until} ({hotel.check_out_date})")
            
            # Photos
            print(f"📸 Photos:          {len(hotel.all_photo_urls)} available")
            print(f"🔗 Main Photo:      {hotel.main_photo_url}")
            
            print()
        
        if len(clean_hotels) > 5:
            print(f"... and {len(clean_hotels) - 5} more hotels\n")
        
        # Save cleaned data to JSON file
        clean_data = [hotel.model_dump() for hotel in clean_hotels]
        with open("cleaned_booking_hotels.json", "w", encoding="utf-8") as f:
            json.dump(clean_data, f, indent=2, ensure_ascii=False)
        
        print(f"{'='*120}")
        print(f"✅ Cleaned data saved to 'cleaned_booking_hotels.json'")
        print(f"{'='*120}\n")
        
        # Return summary
        if clean_hotels:
            print(f"📊 SUMMARY:")
            print(f"{'─'*60}")
            print(f"Total hotels:          {len(clean_hotels)}")
            
            # Star ratings
            star_counts = {}
            for h in clean_hotels:
                star_counts[h.star_rating] = star_counts.get(h.star_rating, 0) + 1
            print(f"\nStar Ratings:")
            for stars in sorted(star_counts.keys(), reverse=True):
                print(f"  {'★' * stars} ({stars} stars):  {star_counts[stars]} hotels")
            
            # Price range
            prices = [h.total_price for h in clean_hotels if h.total_price > 0]
            if prices:
                print(f"\nPrice Range:           ₹{min(prices):,.2f} - ₹{max(prices):,.2f}")
                print(f"Average Price:         ₹{sum(prices)/len(prices):,.2f}")
            
            # Reviews
            review_scores = [h.review_score for h in clean_hotels if h.review_score > 0]
            if review_scores:
                print(f"\nReview Scores:         {min(review_scores)}/10 - {max(review_scores)}/10")
                print(f"Average Score:         {sum(review_scores)/len(review_scores):.1f}/10")
            
            # Areas
            areas = set(h.area for h in clean_hotels)
            print(f"\nAreas Found:           {len(areas)}")
            for area in sorted(areas)[:5]:
                count = sum(1 for h in clean_hotels if h.area == area)
                print(f"  • {area}: {count} hotel{'s' if count > 1 else ''}")
            
            # Features
            preferred_count = sum(1 for h in clean_hotels if h.is_preferred)
            preferred_plus = sum(1 for h in clean_hotels if h.is_preferred_plus)
            free_cancel = sum(1 for h in clean_hotels if h.has_free_cancellation)
            breakfast = sum(1 for h in clean_hotels if h.has_breakfast)
            beachfront = sum(1 for h in clean_hotels if h.is_beachfront)
            discounts = sum(1 for h in clean_hotels if h.has_discount)
            
            print(f"\nHotel Features:")
            if preferred_count:
                print(f"  ✨ Preferred:          {preferred_count}")
            if preferred_plus:
                print(f"  ⭐ Preferred Plus:     {preferred_plus}")
            if free_cancel:
                print(f"  🔄 Free Cancellation:  {free_cancel}")
            if breakfast:
                print(f"  🍳 Breakfast:          {breakfast}")
            if beachfront:
                print(f"  🏖️  Beachfront:         {beachfront}")
            if discounts:
                print(f"  💰 Discounts:          {discounts}")
            
            print(f"{'─'*60}\n")
        
        return clean_hotels
        
    except FileNotFoundError:
        print("❌ raw_booking_hotels_response.json file not found!")
        print("Make sure to run the API endpoint first to generate the raw response file.")
        print("Try: http://127.0.0.1:8001/search-hotels-booking?city_name=Mumbai&check_in_date=2025-11-01&check_out_date=2025-11-05&adults=1")
        return []
    except Exception as e:
        print(f"❌ Error processing data: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    main()
