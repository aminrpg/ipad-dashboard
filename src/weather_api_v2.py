#!/usr/bin/env python3
"""
Enhanced Weather API with AQI, Sun Position, and Location Detection
Uses Open-Meteo API (free, no API key needed)
"""

import json
import urllib.request
import urllib.parse
from datetime import datetime


def get_location_from_ip():
    """Get location from IP address"""
    try:
        url = "http://ip-api.com/json/"
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())
            if data.get('status') == 'success':
                return {
                    'lat': data.get('lat'),
                    'lon': data.get('lon'),
                    'city': data.get('city'),
                    'country': data.get('country')
                }
    except:
        pass
    return None


def geocode_city(city, country):
    """Resolve a city in the configured country using Open-Meteo geocoding."""
    params = {'name': city, 'count': 100, 'language': 'en', 'format': 'json'}
    url = 'https://geocoding-api.open-meteo.com/v1/search?' + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
        for item in data.get('results', []):
            names = (item.get('country', ''), item.get('country_code', ''))
            if not any(isinstance(name, str) and name.casefold() == country.casefold() for name in names):
                continue
            lat, lon, name = item.get('latitude'), item.get('longitude'), item.get('name')
            if isinstance(name, str) and name.casefold() == city.casefold() and valid_location(lat, lon, name):
                return {'lat': lat, 'lon': lon, 'city': name}
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return None


def valid_location(lat, lon, city):
    return (isinstance(lat, (int, float)) and not isinstance(lat, bool) and -90 <= lat <= 90
            and isinstance(lon, (int, float)) and not isinstance(lon, bool) and -180 <= lon <= 180
            and isinstance(city, str) and bool(city.strip()))


def get_weather_data(lat=35.6892, lon=51.3890, city="Tehran", units='metric'):
    """
    Get comprehensive weather data including AQI and sun position
    Default: Tehran coordinates
    """
    try:
        # Weather + Sun data from Open-Meteo
        weather_params = {
            'latitude': lat,
            'longitude': lon,
            'current': 'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m,wind_direction_10m,pressure_msl',
            'daily': 'sunrise,sunset,uv_index_max,precipitation_probability_max',
            'timezone': 'auto',
            'forecast_days': 1
        }
        
        if units not in ('metric', 'imperial'):
            raise ValueError('Unsupported weather units')
        if units == 'imperial':
            weather_params.update(temperature_unit='fahrenheit', wind_speed_unit='mph', precipitation_unit='inch')
        weather_url = 'https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(weather_params)
        
        with urllib.request.urlopen(weather_url, timeout=10) as response:
            weather_data = json.loads(response.read().decode())
        
        # Air Quality from Open-Meteo
        aqi_params = {
            'latitude': lat,
            'longitude': lon,
            'current': 'us_aqi,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone',
            'timezone': 'auto'
        }
        
        aqi_url = 'https://air-quality-api.open-meteo.com/v1/air-quality?' + urllib.parse.urlencode(aqi_params)
        
        try:
            with urllib.request.urlopen(aqi_url, timeout=10) as response:
                aqi_data = json.loads(response.read().decode())
        except:
            aqi_data = None
        
        # Parse weather code
        weather_code = weather_data['current'].get('weather_code', 0)
        weather_desc = get_weather_description(weather_code)
        
        # Current time for sun position
        now = datetime.now()
        sunrise = datetime.fromisoformat(weather_data['daily']['sunrise'][0].replace('Z', '+00:00'))
        sunset = datetime.fromisoformat(weather_data['daily']['sunset'][0].replace('Z', '+00:00'))
        
        # Calculate sun position
        is_day = sunrise.replace(tzinfo=None) <= now.replace(tzinfo=None) <= sunset.replace(tzinfo=None)
        sun_position = calculate_sun_position(now.replace(tzinfo=None), sunrise.replace(tzinfo=None), sunset.replace(tzinfo=None)) if is_day else None
        
        result = {
            'status': 'success',
            'units': units,
            'location': {
                'city': city,
                'lat': lat,
                'lon': lon
            },
            'current': {
                'temperature': round(weather_data['current']['temperature_2m'], 1),
                'feels_like': round(weather_data['current']['apparent_temperature'], 1),
                'humidity': weather_data['current']['relative_humidity_2m'],
                'pressure': weather_data['current']['pressure_msl'],
                'wind_speed': round(weather_data['current']['wind_speed_10m'], 1),
                'wind_direction': weather_data['current']['wind_direction_10m'],
                'precipitation': weather_data['current'].get('precipitation', 0),
                'weather_code': weather_code,
                'description': weather_desc,
                'icon': get_weather_icon(weather_code, is_day)
            },
            'sun': {
                'sunrise': weather_data['daily']['sunrise'][0],
                'sunset': weather_data['daily']['sunset'][0],
                'is_day': is_day,
                'position': sun_position,
                'uv_index': weather_data['daily']['uv_index_max'][0]
            },
            'forecast': {
                'precipitation_probability': weather_data['daily']['precipitation_probability_max'][0]
            }
        }
        
        # Add AQI if available
        if aqi_data and 'current' in aqi_data:
            aqi_current = aqi_data['current']
            result['air_quality'] = {
                'aqi': aqi_current.get('us_aqi'),
                'pm25': aqi_current.get('pm2_5'),
                'pm10': aqi_current.get('pm10'),
                'co': aqi_current.get('carbon_monoxide'),
                'no2': aqi_current.get('nitrogen_dioxide'),
                'so2': aqi_current.get('sulphur_dioxide'),
                'o3': aqi_current.get('ozone'),
                'level': get_aqi_level(aqi_current.get('us_aqi', 0))
            }
        
        return result
        
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }


def calculate_sun_position(now, sunrise, sunset):
    """Calculate sun position in the sky (0-100%)"""
    try:
        total_daylight = (sunset - sunrise).total_seconds()
        elapsed = (now - sunrise).total_seconds()
        
        if elapsed < 0:
            return 0
        elif elapsed > total_daylight:
            return 100
        else:
            # Peak at noon (50% of day)
            position = (elapsed / total_daylight) * 100
            # Convert to arc: 0 -> 100 -> 0
            if position <= 50:
                return position * 2  # 0 to 100
            else:
                return (100 - position) * 2  # 100 to 0
    except:
        return 50


def get_aqi_level(aqi):
    """Get AQI level description"""
    if aqi <= 50:
        return {'level': 'خوب', 'color': '#00e400'}
    elif aqi <= 100:
        return {'level': 'متوسط', 'color': '#ffff00'}
    elif aqi <= 150:
        return {'level': 'ناسالم برای گروه‌های حساس', 'color': '#ff7e00'}
    elif aqi <= 200:
        return {'level': 'ناسالم', 'color': '#ff0000'}
    elif aqi <= 300:
        return {'level': 'بسیار ناسالم', 'color': '#8f3f97'}
    else:
        return {'level': 'خطرناک', 'color': '#7e0023'}


def get_weather_description(code):
    """Get Persian weather description from WMO code"""
    descriptions = {
        0: 'آسمان صاف',
        1: 'عمدتاً صاف',
        2: 'قسمتاً ابری',
        3: 'ابری',
        45: 'مه',
        48: 'مه یخ‌زده',
        51: 'نم‌نم باران خفیف',
        53: 'نم‌نم باران',
        55: 'نم‌نم باران شدید',
        61: 'باران خفیف',
        63: 'باران',
        65: 'باران شدید',
        71: 'برف خفیف',
        73: 'برف',
        75: 'برف شدید',
        80: 'بارش‌های پراکنده',
        81: 'بارش',
        82: 'بارش شدید',
        95: 'رعد و برق',
        96: 'رعد و برق با تگرگ',
        99: 'رعد و برق شدید با تگرگ'
    }
    return descriptions.get(code, 'نامشخص')


def get_weather_icon(code, is_day=True):
    """Get weather icon emoji"""
    day_icons = {
        0: '☀️', 1: '🌤️', 2: '⛅', 3: '☁️',
        45: '🌫️', 48: '🌫️',
        51: '🌦️', 53: '🌦️', 55: '🌦️',
        61: '🌧️', 63: '🌧️', 65: '🌧️',
        71: '🌨️', 73: '🌨️', 75: '🌨️',
        80: '🌦️', 81: '🌧️', 82: '⛈️',
        95: '⛈️', 96: '⛈️', 99: '⛈️'
    }
    
    night_icons = {
        0: '🌙', 1: '🌙', 2: '☁️', 3: '☁️'
    }
    
    if not is_day and code in night_icons:
        return night_icons[code]
    
    return day_icons.get(code, '❓')


if __name__ == '__main__':
    # Test
    print("🌍 Testing location detection...")
    location = get_location_from_ip()
    
    if location:
        print(f"📍 Location: {location['city']}, {location['country']}")
        print(f"   Coordinates: {location['lat']}, {location['lon']}")
        weather = get_weather_data(location['lat'], location['lon'], location['city'])
    else:
        print("📍 Using default: Tehran")
        weather = get_weather_data()
    
    print("\n" + "="*70)
    print(json.dumps(weather, indent=2, ensure_ascii=False))
