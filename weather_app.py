import requests
from dotenv import load_dotenv
import os
from datetime import datetime

from urllib3 import response
from weather_cache import WeatherCache, retry_request

load_dotenv()
API_KEY = os.getenv("API_KEY")
cache = WeatherCache()

def get_current_weather(city: str=None, latitude: float=None, longitude: float=None) -> dict:
    if city:
        print(f"\nПолучаем погоду для города: {city}")
        try:
            latitude, longitude = get_coordinates(city)
            if latitude is None or longitude is None:
                print("Не удалось получить координаты для указанного города.")
                # Проверяем, есть ли кэшированные данные для этого города
                cached_data = cache.load_from_cache()
                if cached_data and cached_data.get("city") == city and cache.is_cache_fresh():
                    print("Используем кэшированные данные из-за ошибки получения новых.")
                    return cache.get_cached_weather()
                return None
            
            weather = get_weather_by_coordinates(latitude, longitude)
            if weather:
                # Сохраняем в кэш при успешном получении
                cache.save_to_cache(weather, city=city, lat=latitude, lon=longitude)
            else:
                # Если не удалось получить новые данные, пробуем использовать кэш
                cached_data = cache.load_from_cache()
                if cached_data and cached_data.get("city") == city and cache.is_cache_fresh():
                    print("Используем кэшированные данные из-за ошибки получения новых.")
                    return cache.get_cached_weather()
            return weather
        except Exception as e:
            print(f"Ошибка при получении погоды для города: {e}")
            # Если произошла ошибка, проверяем кэш
            cached_data = cache.load_from_cache()
            if cached_data and cached_data.get("city") == city and cache.is_cache_fresh():
                print("Используем кэшированные данные из-за ошибки получения новых.")
                return cache.get_cached_weather()
            return None
    elif latitude is not None and longitude is not None:
        print(f"\nПолучаем погоду для координат: {latitude}, {longitude}")
        weather = get_weather_by_coordinates(latitude, longitude)
        if weather:
            # Сохраняем в кэш при успешном получении
            cache.save_to_cache(weather, lat=latitude, lon=longitude)
        else:
            # Если не удалось получить новые данные, пробуем использовать кэш
            cached_data = cache.load_from_cache()
            if cached_data and cached_data.get("lat") == latitude and cached_data.get("lon") == longitude and cache.is_cache_fresh():
                print("Используем кэшированные данные из-за ошибки получения новых.")
                return cache.get_cached_weather()
        return weather

    return None


@retry_request
def get_coordinates_with_retry(city: str):
    """Внутренняя функция для получения координат с ретраями"""
    url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={API_KEY}"
    return requests.get(url)

def get_coordinates(city: str) -> tuple:
    response = get_coordinates_with_retry(city)
    if response and response.status_code == 200:
        data = response.json()
        if data and len(data) > 0:
            return data[0]['lat'], data[0]['lon']
        else:
            print("Город не найден в геокодере.")
            return None, None
    else:
        print(f"Ошибка при получении координат: {response.status_code if response else 'No response'}")
        return None, None

@retry_request
def get_weather_by_coordinates_with_retry(latitude: float, longitude: float):
    """Внутренняя функция для получения погоды по координатам с ретраями"""
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={latitude}&lon={longitude}&appid={API_KEY}&units=metric&lang=ru"
    return requests.get(url)

def get_weather_by_coordinates(latitude: float, longitude: float) -> dict:
    response = get_weather_by_coordinates_with_retry(latitude, longitude)
    if response and response.status_code == 200:
        return response.json()
    else:
        print(f"Ошибка при получении погоды: {response.status_code if response else 'No response'}")
        return None

def get_forecast_5_days(latitude: float, longitude: float) -> dict:
    """Получает 5-дневный прогноз погоды с 3-часовыми интервалами"""
    url = f"https://api.openweathermap.org/data/2.5/forecast?lat={latitude}&lon={longitude}&appid={API_KEY}&units=metric&lang=ru"
    print(url)
    return requests.get(url)

def get_hourly_wether(latitude: float, longitude: float) -> dict:
    """Внутренняя функция для получения погоды по часам"""
    """Прогноз выдается с шагом 3 часа на протяжении 5 дней подряд"""
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={latitude}&lon={longitude}&appid={API_KEY}&units=metric&lang=ru"
    print(url)
    return requests.get(url)
    # print(response.json())

@retry_request
def get_air_pollution_with_retry(latitude: float, longitude: float):
    """Внутренняя функция для получения данных о загрязнении воздуха с ретраями"""
    url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={latitude}&lon={longitude}&appid={API_KEY}"
    return requests.get(url)

def get_air_pollution(latitude: float, longitude: float) -> dict:
    """
    Получает данные о загрязнении воздуха для заданных координат.
    
    Args:
        latitude: Широта
        longitude: Долгота
    
    Returns:
        Словарь с данными о загрязнении воздуха
    """
    response = get_air_pollution_with_retry(latitude, longitude)
    # Проверяем, является ли response объектом Response или None (в случае ошибки)
    if response is None:
        print("Ошибка при получении данных о загрязнении воздуха: все попытки исчерпаны")
        return None
    elif hasattr(response, 'status_code'):
        if response and response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"Ошибка при получении данных о загрязнении воздуха: {response.status_code if response else 'No response'}")
            return None
    else:
        # Если response - это словарь или другой объект, значит произошла ошибка
        print(f"Ошибка при получении данных о загрязнении воздуха: {response}")
        return None

def analyze_air_pollution(latitude: float, longitude: float) -> dict:
    """
    Анализирует данные о загрязнении воздуха для заданных координат.
    
    Args:
        latitude: Широта
        longitude: Долгота
    
    Returns:
        Словарь с результатами анализа загрязнения воздуха
    """
    # Получаем данные о загрязнении воздуха
    pollution_data = get_air_pollution(latitude, longitude)
    
    if not pollution_data:
        return {"error": "Не удалось получить данные о загрязнении воздуха"}
    
    # Извлекаем данные о текущих уровнях загрязняющих веществ
    current_values = pollution_data.get('list', [{}])[0].get('components', {})
    
    # Нормативные значения из таблицы (мкг/м³, кроме CO - мг/м³)
    standards = {
        'co': 4.0,      # мг/м³
        'no': 0.04,     # мкг/м³
        'no2': 40.0,    # мкг/м³
        'o3': 100.0,    # мкг/м³
        'so2': 20.0,    # мкг/м³
        'pm2_5': 15.0,  # мкг/м³
        'pm10': 45.0,   # мкг/м³
        'nh3': 200.0    # мкг/м³
    }
    
    # Результаты анализа
    analysis_results = {
        'coordinates': {'latitude': latitude, 'longitude': longitude},
        'current_values': current_values,
        'standards': standards,
        'exceedances': {},  # Превышения норм
        'below_standards': {},  # Ниже норм
        'status': 'good' # Статус качества воздуха
    }
    
    # Сравниваем текущие значения с нормативами
    for pollutant, current_value in current_values.items():
        # Пропускаем параметры, которые не входят в нашу таблицу нормативов
        if pollutant not in standards:
            continue
            
        standard_value = standards[pollutant]
        
        if current_value > standard_value:
            analysis_results['exceedances'][pollutant] = {
                'current': current_value,
                'standard': standard_value,
                'ratio': round(current_value / standard_value, 2)
            }
            # Если есть превышение хотя бы по одному параметру, меняем статус
            analysis_results['status'] = 'poor'
        else:
            analysis_results['below_standards'][pollutant] = {
                'current': current_value,
                'standard': standard_value,
                'ratio': round(current_value / standard_value, 2)
            }
    
    # Дополнительная оценка статуса в зависимости от степени превышения
    if analysis_results['exceedances']:
        max_exceedance_ratio = max([item['ratio'] for item in analysis_results['exceedances'].values()])
        if max_exceedance_ratio > 2:
            analysis_results['status'] = 'very_poor'
        elif max_exceedance_ratio > 1.5:
            analysis_results['status'] = 'poor'
        else:
            analysis_results['status'] = 'moderate'
    
    # Определяем общий статус на основе самого высокого уровня превышения
    status_description = {
        'very_poor': 'Очень плохое качество воздуха',
        'poor': 'Плохое качество воздуха',
        'moderate': 'Умеренное качество воздуха',
        'good': 'Хорошее качество воздуха'
    }
    
    analysis_results['status_description'] = status_description[analysis_results['status']]
    
    return analysis_results

def get_5_day_forecast_by_city(city: str) -> dict:
    """Получает 5-дневный прогноз погоды по названию города"""
    coordinates = get_coordinates(city)
    if coordinates[0] is not None and coordinates[1] is not None:
        latitude, longitude = coordinates
        return get_5_day_forecast_by_coordinates(latitude, longitude)
    return None

def get_extended_weather_data(city: str=None, latitude: float=None, longitude: float=None) -> dict:
    """Получает расширенные данные о погоде для указанного города или координат"""
    # Получаем основные данные о погоде
    weather = get_current_weather(city, latitude, longitude)
    if not weather:
        return None
    
    # Получаем координаты, если они не были предоставлены
    if not latitude or not longitude:
        if city:
            lat, lon = get_coordinates(city)
            if lat is None or lon is None:
                return None
            latitude = lat
            longitude = lon
        else:
            return None
    
    # Получаем данные о загрязнении воздуха
    air_pollution = get_air_pollution(latitude, longitude)
    
    # Анализируем качество воздуха
    air_quality_analysis = analyze_air_pollution(latitude, longitude)
    
    # Добавляем расширенные данные к основному ответу
    extended_data = {
        'basic_weather': weather,
        'uv_index': get_uv_index(latitude, longitude),  # пока что фиктивная функция
        'sunrise_sunset': get_sunrise_sunset(weather.get('sys', {}).get('sunrise'), weather.get('sys', {}).get('sunset')),
        'air_pollution': air_pollution,
        'air_quality_analysis': air_quality_analysis,
        'pressure': weather['main'].get('pressure', 'N/A'),
        'cloudiness': weather['clouds'].get('all', 'N/A'),
        'visibility': weather.get('visibility', 'N/A'),
        'feels_like': weather['main'].get('feels_like', weather['main'].get('temp', 'N/A'))
    }
    
    return extended_data

def get_uv_index(latitude: float, longitude: float) -> float:
    """Получает уровень ультрафиолетового излучения"""
    # OpenWeatherMap не предоставляет прямой UV index через бесплатный API
    # Вместо этого мы можем использовать другой сервис или рассчитать приближенное значение
    # Пока возвращаем фиктивное значение
    return 3.5  # средний уровень

def get_sunrise_sunset(sunrise_timestamp: int, sunset_timestamp: int) -> dict:
    """Форматирует время восхода и заката солнца"""
    if sunrise_timestamp and sunset_timestamp:
        sunrise_time = datetime.fromtimestamp(sunrise_timestamp)
        sunset_time = datetime.fromtimestamp(sunset_timestamp)
        return {
            'sunrise': sunrise_time.strftime('%H:%M:%S'),
            'sunset': sunset_time.strftime('%H:%M:%S')
        }
    else:
        return {
            'sunrise': 'N/A',
            'sunset': 'N/A'
        }

def get_5_day_forecast_by_coordinates(latitude: float, longitude: float) -> dict:
    """Получает 5-дневный прогноз погоды по координатам"""
    response = get_forecast_5_days(latitude, longitude)
    if response and response.status_code == 200:
        data = response.json()
        # Группируем прогноз по дням
        daily_forecasts = {}
        for item in data['list']:
            date = item['dt_txt'].split(' ')[0]  # Получаем дату в формате YYYY-MM-DD
            if date not in daily_forecasts:
                daily_forecasts[date] = []
            daily_forecasts[date].append(item)
        
        # Формируем итоговый прогноз по дням
        result = {
            'city': data['city'],
            'forecasts': {}
        }
        for date, forecasts in daily_forecasts.items():
            # Берем минимальную и максимальную температуру за день
            temps = [f['main']['temp'] for f in forecasts]
            descs = [f['weather'][0]['description'] for f in forecasts]
            result['forecasts'][date] = {
                'min_temp': min(temps),
                'max_temp': max(temps),
                'description': max(set(descs), key=descs.count),  # Наиболее частое описание погоды за день
                'forecasts_list': forecasts # Сохраняем полный список для детального просмотра
            }
        return result
    else:
        print(f"Ошибка при получении 5-дневного прогноза: {response.status_code if response else 'No response'}")
        return None

if __name__ == "__main__":
    # Тестирование функции анализа загрязнения воздуха
    print("Тестирование функции анализа загрязнения воздуха:")
    result = analyze_air_pollution(55.7558, 37.6173)  # Москва
    
    if 'error' in result:
        print(f"Ошибка: {result['error']}")
    else:
        print(f"Статус качества воздуха: {result['status_description']}")
        # print(f"Описание статуса: {result['status_description']}")
        
        print("\nТекущие уровни загрязняющих веществ:")
        for pollutant, value in result['current_values'].items():
            if pollutant in result['standards']:
                standard = result['standards'][pollutant]
                status = "превышено" if value > standard else "в пределах нормы"
                print(f"{pollutant.upper()}: {value} (норма: {standard}) - {status}")
        
        if result['exceedances']:
            print("\nПревышения норм:")
            for pollutant, data in result['exceedances'].items():
                print(f"{pollutant.upper()}: {data['current']} (норма: {data['standard']}) - "
                      f"превышение в {data['ratio']} раз")
        
        print("\nДанные о загрязнении воздуха успешно проанализированы!")
    
    # get_air_pollution(5.7558, 37.6173)
    # get_hourly_wether(55.7558, 37.6173)
    # weather = get_current_weather("Moscow")
    # if weather:
    #     print(f"Погода в {weather['name']}: {weather['main']['temp']}°C, {weather['weather'][0]['description']}")
    # else:
    #     print("Не удалось получить данные о погоде.")