# 🌍 TravelBuddy – Your AI-Powered Travel Planner ✈️  

## 🧭 Overview  
**TravelBuddy** is an AI-driven travel planning assistant designed to make vacation planning effortless, personalized, and cost-effective.  

It eliminates the hassle of searching multiple websites, comparing prices, and manually creating itineraries. With **TravelBuddy**, users can generate complete travel plans — including flights, hotels, and itineraries — in just seconds, all personalized according to their preferences, budget, and available dates.  

---

## 💡 Problem Statement  
Planning a personalized vacation that fits one’s **budget, preferences, available dates, and comfort expectations** is a time-consuming and overwhelming process.  

Travelers often face challenges such as:  
- Visiting multiple websites to compare flights and hotels  
- Dealing with **dynamic pricing** and **information overload**  
- Missing deals due to **static and manual planning**  
- Spending hours on research or relying on expensive travel agents  

**TravelBuddy** solves these problems by providing an **AI-powered, automated, and personalized** travel planning experience.

---

## 🚀 Features  

### 🧳 1. Travel Plan Generator  
Generate a complete trip plan instantly by entering your **destination**, **start date**, and **end date**.  
You’ll receive:  
- ✈️ **Outbound Flights** – with detailed info including price, layovers, and duration  
- 🏨 **Hotels** – with useful details such as location, amenities, and pricing  
- ✈️ **Return Flights** – with complete return trip options  

#### ✨ Bonus Feature: *By Trip Experience*  
If you’re unsure where to go, choose the **type of trip experience** you want (e.g., adventure, relaxation, cultural).  
TravelBuddy will suggest **5 destinations in India**, and with one click, you’ll get complete flight and hotel options for each.

---

### 🗓️ 2. Itinerary Generator  
Enter your **destination**, **start date**, and **end date**, and receive a **day-by-day personalized itinerary** that includes:  
- Morning, afternoon, and evening activities  
- Local travel tips and best experiences  
- A list of accessories to carry for your trip  

---

### 🤖 3. AI Travel Guide  
An integrated **AI chatbot** that acts as your personal travel guide.  
Ask about:  
- Places to explore  
- Local cuisines and hidden gems  
- Travel tips and safety information  

This feature helps you explore like a local — saving you the cost of hiring a human guide!

---

## 🔮 Future Developments  
Upcoming features include:  
- 🚆 Integration of **Railway and Bus** travel options  
- 🏡 Integration of **Airbnb** stays  
- 🌐 Expansion to **global destinations** and **multilingual support**

---

## 🧠 Tech Stack  
- **Backend:** [FastAPI](https://fastapi.tiangolo.com/)  
- **Frontend:** [Streamlit](https://streamlit.io/)  
- **APIs Used:**  
  - ✈️ RapidAPI – *SkyScraper API* (Flights)  
  - 🏨 RapidAPI – *Booking.com API* (Hotels)  
  - 🧩 Groq API – for AI-based generation and travel guidance  

---

## ⚙️ Installation & Setup  

### 1. Clone the Repository  
```bash
git clone https://github.com/your-username/TravelBuddy.git
cd TravelBuddy
pip install -r requirements.txt

Create a .env
RAPIDAPI_KEY=your_rapidapi_key
GROQ_API_KEY=your_groq_api_key

uvicorn main:main --reload
streamlit run travel_itenary2.py
