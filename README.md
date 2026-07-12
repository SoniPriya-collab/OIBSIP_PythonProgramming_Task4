# OIBSIP_PythonProgramming_Task4 — Weather App

## 📌 Objective
The objective of this task is to build a **Weather Application** using Python that fetches real-time weather data for a user-specified city and displays it in a clean, interactive interface. The app shows current conditions, an hourly forecast, and a 5-day forecast — all without requiring any API key or paid signup.

## 🛠️ Tools & Technologies Used
- **Python 3.11**
- **Flask** — for building the web application and serving the interface
- **Requests** — for making HTTP calls to the weather API
- **Open-Meteo API** — free, open-source weather API (geocoding + forecast), no API key required
- **HTML/CSS (Jinja2 templating)** — for the front-end interface, embedded directly in the Python file
- **VS Code** — development environment

## ⚙️ Steps Performed
1. Set up a Python environment and installed the required packages (`flask`, `requests`).
2. Built a `get_coordinates()` function using Open-Meteo's Geocoding API to convert a city name into latitude/longitude.
3. Built a `get_weather()` function using Open-Meteo's Forecast API to fetch:
   - Current temperature, humidity, "feels like" temperature, wind speed & direction, and pressure
   - Hourly forecast for the next several hours
   - 5-day forecast including daily high/low temperatures, sunrise/sunset times, UV index, and rain probability
4. Mapped Open-Meteo's numeric weather codes to human-readable conditions and emoji icons.
5. Designed a responsive dashboard-style UI with:
   - A search bar to enter any city
   - A current conditions panel
   - A "Today's Highlights" grid (humidity, wind, pressure, UV index, sunrise, sunset)
   - A scrollable hourly forecast strip
   - A 5-day forecast row with icons and rain chance
   - A dynamic background gradient that changes based on current weather conditions
6. Used Flask's `render_template_string()` to keep the entire application (backend + frontend) in a **single Python file** for simplicity.
7. Configured the app to **automatically open in the default web browser** when run, using the `webbrowser` module.
8. Tested the app with multiple cities to confirm accuracy of data and proper error handling for invalid city names.

## ▶️ How to Run
```bash
pip install flask requests
python weather_app_pro.py
```
The app will automatically open in your browser at `http://127.0.0.1:5000`. Simply type a city name and click **Search**.

## ✅ Outcome
A fully functional, self-contained weather dashboard that:
- Requires **no API key or account setup**
- Displays real-time and forecasted weather in a professional, easy-to-read interface
- Handles invalid city names gracefully with clear error messages
- Runs entirely from a single Python file for easy sharing and review

## 📂 Repository Structure
```
OIBSIP_PythonProgramming_Task4/
├── weather_app_pro.py     # Complete Flask application (backend + frontend)
├── requirements.txt       # Python dependencies
└── README.md              # Project documentation
```

## 🔗 Data Source
All weather data is provided by [Open-Meteo](https://open-meteo.com/), a free and open-source weather API that does not require an API key.

---
*This project was completed as part of the Oasis Infobyte Summer Internship Program (OIB-SIP) — Python Programming domain, Task 4.*