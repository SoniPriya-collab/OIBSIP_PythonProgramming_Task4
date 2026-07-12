from flask import Flask, render_template_string, request
import requests
import webbrowser
import threading
import os
from datetime import datetime

app = Flask(__name__)


def get_coordinates(location):
    """Convert a city name into latitude/longitude using Open-Meteo's free geocoding API."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": location, "count": 1}
    response = requests.get(url, params=params)
    data = response.json()

    if "results" not in data:
        return None

    result = data["results"][0]
    return {
        "lat": result["latitude"],
        "lon": result["longitude"],
        "name": result["name"],
        "country": result.get("country", "")
    }


def get_weather(lat, lon):
    """Fetch current, hourly, and daily weather data from Open-Meteo (no API key required)."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,"
                   "weather_code,wind_speed_10m,wind_direction_10m,pressure_msl",
        "hourly": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "sunrise,sunset,precipitation_sum,uv_index_max,precipitation_probability_max",
        "timezone": "auto",
        "forecast_days": 5
    }
    response = requests.get(url, params=params)
    return response.json()


WEATHER_CODES = {
    0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"), 48: ("Rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"), 53: ("Moderate drizzle", "🌦️"), 55: ("Dense drizzle", "🌧️"),
    61: ("Slight rain", "🌧️"), 63: ("Moderate rain", "🌧️"), 65: ("Heavy rain", "⛈️"),
    71: ("Slight snow", "🌨️"), 73: ("Moderate snow", "🌨️"), 75: ("Heavy snow", "❄️"),
    80: ("Rain showers", "🌦️"), 81: ("Moderate showers", "🌧️"), 82: ("Violent showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm + hail", "⛈️"), 99: ("Severe hail storm", "⛈️")
}


def describe(code):
    return WEATHER_CODES.get(code, ("Unknown", "🌡️"))


def wind_compass(degrees):
    """Convert wind direction in degrees to a compass label."""
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = round(degrees / 45) % 8
    return directions[idx]


DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Weather Dashboard</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Arial, sans-serif;
            background: {{ bg_gradient }};
            min-height: 100vh;
            margin: 0;
            padding: 30px 16px;
            transition: background 0.6s ease;
        }
        .wrapper {
            max-width: 760px;
            margin: 0 auto;
        }
        .search-bar {
            display: flex;
            gap: 8px;
            margin-bottom: 20px;
        }
        .search-bar input[type="text"] {
            flex: 1;
            padding: 14px 16px;
            border: none;
            border-radius: 12px;
            font-size: 15px;
            outline: none;
            box-shadow: 0 4px 14px rgba(0,0,0,0.12);
        }
        .search-bar button {
            padding: 14px 22px;
            border: none;
            border-radius: 12px;
            background: #1e2a4a;
            color: white;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
        }
        .search-bar button:hover {
            background: #14203a;
        }
        .error {
            color: #fff;
            background: rgba(214, 48, 49, 0.9);
            padding: 12px 16px;
            border-radius: 10px;
            font-size: 14px;
            margin-bottom: 16px;
        }
        .grid {
            display: grid;
            grid-template-columns: 1.1fr 1fr;
            gap: 18px;
            margin-bottom: 18px;
        }
        @media (max-width: 640px) {
            .grid { grid-template-columns: 1fr; }
        }
        .panel {
            background: rgba(255, 255, 255, 0.97);
            border-radius: 20px;
            padding: 26px;
            box-shadow: 0 20px 50px rgba(0,0,0,0.2);
        }
        .location {
            font-size: 20px;
            font-weight: 700;
            color: #222;
        }
        .date {
            font-size: 12px;
            color: #888;
            margin-bottom: 10px;
        }
        .icon-big { font-size: 60px; line-height: 1; }
        .temp-big {
            font-size: 54px;
            font-weight: 700;
            color: #222;
            margin: 2px 0;
        }
        .condition { font-size: 15px; color: #555; margin-bottom: 4px; }
        .feels { font-size: 13px; color: #999; }

        .highlights-title {
            font-size: 13px;
            font-weight: 700;
            color: #777;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 14px;
        }
        .hl-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 14px;
        }
        .hl-item {
            background: #f7f9fc;
            border-radius: 12px;
            padding: 12px 14px;
        }
        .hl-item .label {
            font-size: 11px;
            color: #999;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }
        .hl-item .value {
            font-size: 18px;
            font-weight: 700;
            color: #222;
            margin-top: 4px;
        }
        .hl-item .sub {
            font-size: 11px;
            color: #aaa;
            margin-top: 2px;
        }

        .section {
            background: rgba(255, 255, 255, 0.97);
            border-radius: 20px;
            padding: 22px 26px;
            box-shadow: 0 20px 50px rgba(0,0,0,0.2);
            margin-bottom: 18px;
        }
        .section-title {
            font-size: 13px;
            font-weight: 700;
            color: #777;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 14px;
        }
        .hourly-row {
            display: flex;
            gap: 10px;
            overflow-x: auto;
            padding-bottom: 4px;
        }
        .hour-card {
            flex: 0 0 auto;
            text-align: center;
            background: #f7f9fc;
            border-radius: 12px;
            padding: 10px 14px;
            min-width: 64px;
        }
        .hour-card .h-time { font-size: 11px; color: #999; }
        .hour-card .h-icon { font-size: 20px; margin: 6px 0; }
        .hour-card .h-temp { font-size: 13px; font-weight: 700; color: #333; }

        .forecast-row {
            display: flex;
            justify-content: space-between;
            gap: 8px;
        }
        .forecast-day {
            flex: 1;
            text-align: center;
            background: #f7f9fc;
            border-radius: 12px;
            padding: 12px 6px;
        }
        .forecast-day .name { font-size: 12px; font-weight: 700; color: #555; }
        .forecast-day .fc-icon { font-size: 24px; margin: 6px 0; }
        .forecast-day .fc-max { font-size: 14px; font-weight: 700; color: #222; }
        .forecast-day .fc-min { font-size: 11px; color: #999; }
        .forecast-day .fc-rain { font-size: 10px; color: #4e8fd6; margin-top: 4px; }

        .footer-note {
            text-align: center;
            font-size: 11px;
            color: rgba(255,255,255,0.85);
            margin-top: 8px;
        }
    </style>
</head>
<body>
    <div class="wrapper">
        <form method="POST" class="search-bar">
            <input type="text" name="location" placeholder="Search for a city..."
                   value="{{ location_query }}" required autofocus>
            <button type="submit">Search</button>
        </form>

        {% if error %}
            <div class="error">{{ error }}</div>
        {% endif %}

        {% if weather %}
        <div class="grid">
            <div class="panel" style="text-align:center;">
                <div class="location">{{ weather.city }}, {{ weather.country }}</div>
                <div class="date">{{ weather.today_label }}</div>
                <div class="icon-big">{{ weather.icon }}</div>
                <div class="temp-big">{{ weather.temperature }}&deg;C</div>
                <div class="condition">{{ weather.condition }}</div>
                <div class="feels">Feels like {{ weather.feels_like }}&deg;C · Updated {{ weather.time }}</div>
            </div>

            <div class="panel">
                <div class="highlights-title">Today's Highlights</div>
                <div class="hl-grid">
                    <div class="hl-item">
                        <div class="label">Humidity</div>
                        <div class="value">{{ weather.humidity }}%</div>
                    </div>
                    <div class="hl-item">
                        <div class="label">Wind</div>
                        <div class="value">{{ weather.windspeed }} km/h</div>
                        <div class="sub">{{ weather.wind_dir }}</div>
                    </div>
                    <div class="hl-item">
                        <div class="label">Pressure</div>
                        <div class="value">{{ weather.pressure }}</div>
                        <div class="sub">hPa</div>
                    </div>
                    <div class="hl-item">
                        <div class="label">UV Index</div>
                        <div class="value">{{ weather.uv_index }}</div>
                        <div class="sub">{{ weather.uv_label }}</div>
                    </div>
                    <div class="hl-item">
                        <div class="label">Sunrise</div>
                        <div class="value">{{ weather.sunrise }}</div>
                    </div>
                    <div class="hl-item">
                        <div class="label">Sunset</div>
                        <div class="value">{{ weather.sunset }}</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="section">
            <div class="section-title">Next Hours</div>
            <div class="hourly-row">
                {% for hour in weather.hourly %}
                <div class="hour-card">
                    <div class="h-time">{{ hour.time }}</div>
                    <div class="h-icon">{{ hour.icon }}</div>
                    <div class="h-temp">{{ hour.temp }}&deg;</div>
                </div>
                {% endfor %}
            </div>
        </div>

        <div class="section">
            <div class="section-title">5-Day Forecast</div>
            <div class="forecast-row">
                {% for day in weather.forecast %}
                <div class="forecast-day">
                    <div class="name">{{ day.name }}</div>
                    <div class="fc-icon">{{ day.icon }}</div>
                    <div class="fc-max">{{ day.max }}&deg;</div>
                    <div class="fc-min">{{ day.min }}&deg;</div>
                    <div class="fc-rain">💧 {{ day.rain_chance }}%</div>
                </div>
                {% endfor %}
            </div>
        </div>

        <div class="footer-note">Data provided by Open-Meteo (no API key required)</div>
        {% endif %}
    </div>
</body>
</html>
"""


def uv_label(uv):
    if uv is None:
        return ""
    if uv < 3:
        return "Low"
    if uv < 6:
        return "Moderate"
    if uv < 8:
        return "High"
    if uv < 11:
        return "Very High"
    return "Extreme"


@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    error = None
    location_query = ""
    bg_gradient = "linear-gradient(135deg, #4facfe, #00f2fe)"

    if request.method == "POST":
        location_query = request.form.get("location", "").strip()

        if not location_query:
            error = "Please enter a city name."
        else:
            coords = get_coordinates(location_query)
            if not coords:
                error = f"Could not find location: {location_query}"
            else:
                data = get_weather(coords["lat"], coords["lon"])
                current = data.get("current")
                daily = data.get("daily")
                hourly = data.get("hourly")

                if not current or not daily:
                    error = "Could not fetch weather data. Please try again."
                else:
                    code = current.get("weather_code", 0)
                    condition, icon = describe(code)

                    forecast = []
                    for i in range(min(5, len(daily["time"]))):
                        date_obj = datetime.strptime(daily["time"][i], "%Y-%m-%d")
                        f_condition, f_icon = describe(daily["weather_code"][i])
                        forecast.append({
                            "name": DAY_NAMES[date_obj.weekday()] if i > 0 else "Today",
                            "icon": f_icon,
                            "max": round(daily["temperature_2m_max"][i]),
                            "min": round(daily["temperature_2m_min"][i]),
                            "rain_chance": daily.get("precipitation_probability_max", [0]*5)[i]
                        })

                    hourly_list = []
                    if hourly:
                        now_str = datetime.now().strftime("%Y-%m-%dT%H:00")
                        try:
                            start_idx = hourly["time"].index(now_str)
                        except ValueError:
                            start_idx = 0
                        for i in range(start_idx, min(start_idx + 8, len(hourly["time"]))):
                            hr_time = datetime.strptime(hourly["time"][i], "%Y-%m-%dT%H:%M")
                            _, h_icon = describe(hourly["weather_code"][i])
                            hourly_list.append({
                                "time": hr_time.strftime("%I %p"),
                                "icon": h_icon,
                                "temp": round(hourly["temperature_2m"][i])
                            })

                    sunrise = datetime.strptime(daily["sunrise"][0], "%Y-%m-%dT%H:%M").strftime("%I:%M %p")
                    sunset = datetime.strptime(daily["sunset"][0], "%Y-%m-%dT%H:%M").strftime("%I:%M %p")
                    today_label = datetime.now().strftime("%A, %d %B %Y")
                    uv_val = daily.get("uv_index_max", [None])[0]

                    weather = {
                        "city": coords["name"],
                        "country": coords["country"],
                        "temperature": round(current["temperature_2m"]),
                        "feels_like": round(current["apparent_temperature"]),
                        "humidity": current["relative_humidity_2m"],
                        "windspeed": current["wind_speed_10m"],
                        "wind_dir": wind_compass(current.get("wind_direction_10m", 0)),
                        "pressure": round(current.get("pressure_msl", 0)),
                        "uv_index": round(uv_val) if uv_val is not None else "N/A",
                        "uv_label": uv_label(uv_val),
                        "condition": condition,
                        "icon": icon,
                        "sunrise": sunrise,
                        "sunset": sunset,
                        "forecast": forecast,
                        "hourly": hourly_list,
                        "today_label": today_label,
                        "time": datetime.now().strftime("%I:%M %p")
                    }

                    if code == 0:
                        bg_gradient = "linear-gradient(135deg, #f6d365, #fda085)"
                    elif code in (1, 2, 3):
                        bg_gradient = "linear-gradient(135deg, #83a4d4, #b6fbff)"
                    elif code in (45, 48):
                        bg_gradient = "linear-gradient(135deg, #bdc3c7, #2c3e50)"
                    elif code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
                        bg_gradient = "linear-gradient(135deg, #4e54c8, #8f94fb)"
                    elif code in (71, 73, 75):
                        bg_gradient = "linear-gradient(135deg, #e6dada, #274046)"
                    elif code in (95, 96, 99):
                        bg_gradient = "linear-gradient(135deg, #232526, #414345)"

    return render_template_string(
        PAGE_TEMPLATE, weather=weather, error=error,
        location_query=location_query, bg_gradient=bg_gradient
    )


def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1, open_browser).start()
    app.run(debug=True)