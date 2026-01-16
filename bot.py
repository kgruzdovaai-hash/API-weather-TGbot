import telebot
import os
from dotenv import load_dotenv
import threading
import time
import json
from datetime import datetime

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("Не установлен BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)

# Импортируем необходимые функции из weather_app.py и storage.py
from weather_app import get_current_weather, get_coordinates, get_weather_by_coordinates, analyze_air_pollution, get_5_day_forecast_by_city, get_5_day_forecast_by_coordinates, get_extended_weather_data
from storage import get_user_data, set_user_data, del_user_data, is_subscribed, subscribe_user, unsubscribe_user, user_data_storage

# Команда /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
	markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
	btn1 = telebot.types.KeyboardButton("🌤️ Текущая погода")
	btn2 = telebot.types.KeyboardButton("📅 Прогноз на 5 дней")
	btn3 = telebot.types.KeyboardButton("📍 Поиск по геолокации")
	btn4 = telebot.types.KeyboardButton("🔔 Погодные уведомления")
	btn5 = telebot.types.KeyboardButton("🌓 Сравнить города")
	btn6 = telebot.types.KeyboardButton("📊 Расширенные данные")
	markup.add(btn1, btn2)
	markup.add(btn3, btn4)
	markup.add(btn5, btn6)
	
	bot.send_message(message.chat.id, "🌤️ Добро пожаловать в WeatherBot!\nЯ помогу вам получить актуальную информацию о погоде:\n\n🌡️Текущая погода в любом городе\n📅 Прогноз на 5 дней\n📍 Погода по вашему местоположению\n🔔 Погодные уведомления\n🌓 Сравнение погоды в разных городах\n📊 Расширенная информация о погоде\n\nВыберите действие из меню ниже:", reply_markup=markup)

# Обработка текстовых сообщений
@bot.message_handler(content_types=['text'])
def handle_text(message):
	if message.text == "🌤️ Текущая погода":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		bot.send_message(message.chat.id, "Введите название города для получения прогноза погоды:")
		user_info = get_user_data(message.chat.id)
		user_info['state'] = 'waiting_for_city'
		set_user_data(message.chat.id, user_info)
	elif get_user_data(message.chat.id).get('state') == 'waiting_for_city':
		# Отправляем сообщение о загрузке
		wait_msg = bot.send_message(message.chat.id, "⏳ Получаю данные о погоде...")
		
		city = message.text.strip()
		weather = get_current_weather(city=city)
		
		if weather:
			temp = weather['main']['temp']
			humidity = weather['main']['humidity']
			wind_speed = weather['wind']['speed']
			pressure = weather['main']['pressure']
			description = weather['weather'][0]['description']
			
			response = f"⛅Погода в 📍 {city}:\n\n"
			response += f"🌡️ Температура: {temp}°C\n"
			response += f"💧 Влажность: {humidity}%\n"
			response += f"💨 Ветер: {wind_speed} м/с\n"
			response += f"🔽 Давление: {pressure} гПа\n"
			response += f"☁️ Описание: {description.capitalize()}"
			
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text=response)
		else:
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text="Город не найден.")

		# Сброс состояния пользователя
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
	elif message.text == "📅 Прогноз на 5 дней" or message.text == "Прогноз на 5 дней":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		bot.send_message(message.chat.id, "Введите название города для получения 5-дневного прогноза погоды:")
		user_info = get_user_data(message.chat.id)
		user_info['state'] = 'waiting_for_5day_forecast'
		set_user_data(message.chat.id, user_info)
	elif get_user_data(message.chat.id).get('state') == 'waiting_for_5day_forecast':
		# Отправляем сообщение о загрузке
		wait_msg = bot.send_message(message.chat.id, "⏳ Получаю 5-дневный прогноз погоды...")
		
		city = message.text.strip()
		forecast = get_5_day_forecast_by_city(city)
		
		if forecast:
			# Создаем inline-клавиатуру с днями недели
			markup = telebot.types.InlineKeyboardMarkup()
			for date, data in forecast['forecasts'].items():
				button_text = f"{date} ({data['min_temp']:.0f}°/{data['max_temp']:.0f}°)"
				callback_data = f"day_{date}_{city}"
				markup.add(telebot.types.InlineKeyboardButton(button_text, callback_data=callback_data))
			
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text=f"5-дневный прогноз для {forecast['city']['name']}:", reply_markup=markup)
		else:
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text="Не удалось получить 5-дневный прогноз для указанного города. Проверьте название и попробуйте снова.")
		
		# Сброс состояния пользователя
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
	elif message.text == "📍 Поиск по геолокации" or message.text == "Поиск по геолокации" or message.text == "📍 Поиск по геолокации":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		bot.send_message(message.chat.id, "Отправьте ваше местоположение, чтобы получить информацию о погоде в этой точке.\n\nЧтобы поделиться местоположением:\n1. Нажмите на значок скрепки (или плюса) в чате\n2. Выберите 'Геопозиция' или 'Location'\n3. Нажмите 'Отправить свою текущую геопозицию' или 'Share my location'")
		user_info = get_user_data(message.chat.id)
		user_info['state'] = 'waiting_for_location'
		set_user_data(message.chat.id, user_info)
	elif get_user_data(message.chat.id).get('state') == 'waiting_for_location':
		bot.send_message(message.chat.id, "Для получения погоды по вашему местоположению, пожалуйста, используйте кнопку 'Поделиться местоположением' в Telegram.")
		# Состояние остается активным до получения реальных координат
	elif message.text == "🔔 Погодные уведомления" or message.text == "Погодные уведомления" or message.text == "🔔 Погодные":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		if is_subscribed(message.chat.id):
			bot.send_message(message.chat.id, "Вы уже подписаны на погодные уведомления.", reply_markup=unsubscribe_markup())
		else:
			bot.send_message(message.chat.id, "Подпишитесь, чтобы получать погодные уведомления каждые 2 часа.", reply_markup=subscribe_markup())
	elif message.text == "Сравнение городов" or message.text == "Сравнить города" or message.text == "🌓 Сравнить города":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		bot.send_message(message.chat.id, "Введите названия двух городов для сравнения погоды между ними (через запятую).\n\nНапример: Москва, Санкт-Петербург")
		user_info = get_user_data(message.chat.id)
		user_info['state'] = 'waiting_for_cities_comparison'
		set_user_data(message.chat.id, user_info)
	elif get_user_data(message.chat.id).get('state') == 'waiting_for_cities_comparison':
		# Отправляем сообщение о загрузке
		wait_msg = bot.send_message(message.chat.id, "⏳ Получаю данные о погоде в указанных городах...")
		
		cities_input = message.text.strip()
		cities = [city.strip() for city in cities_input.split(',')]
		if len(cities) != 2:
			bot.edit_message_text("Неверный формат ввода. Пожалуйста, введите два названия города через запятую.", chat_id=message.chat.id, message_id=wait_msg.message_id)
		else:
			city1, city2 = cities
			weather1 = get_current_weather(city=city1)
			weather2 = get_current_weather(city=city2)
			
			if weather1 and weather2:
				temp1 = weather1['main']['temp']
				temp2 = weather2['main']['temp']
				
				humidity1 = weather1['main']['humidity']
				humidity2 = weather2['main']['humidity']
				
				wind1 = weather1['wind']['speed']
				wind2 = weather2['wind']['speed']
				
				desc1 = weather1['weather'][0]['description']
				desc2 = weather2['weather'][0]['description']
				
				# Формируем улучшенное сообщение сравнения
				comparison = f"Сравнение погоды \n {city1} vs {city2}\n\n"
				comparison += f"🌡️ Температура: \n  {city1}: {temp1}°C\n  {city2}: {temp2}°C\n\n"
				comparison += f"💧 Влажность: \n  {city1}: {humidity1}%\n  {city2}: {humidity2}%\n\n"
				comparison += f"💨 Ветер: \n  {city1}: {wind1} м/с\n {city2}: {wind2} м/с\n\n"
				comparison += f"☁️ Описание: \n  {city1}: {desc1.capitalize()}\n  {city2}: {desc2.capitalize()}\n\n"
				
				
				bot.edit_message_text(comparison, chat_id=message.chat.id, message_id=wait_msg.message_id)
			else:
				error_msg = "Не удалось получить данные о погоде для "
				if not weather1:
					error_msg += f"{city1}"
				if not weather1 and not weather2:
					error_msg += " и "
				if not weather2:
					error_msg += f"{city2}"
				error_msg += ". Проверьте названия городов и попробуйте снова."
				
				bot.edit_message_text(error_msg, chat_id=message.chat.id, message_id=wait_msg.message_id)

		# Сброс состояния пользователя
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
	elif message.text == "📊 Расширенные данные" or message.text == "Расширенные данные" or message.text == "Расширенные":
		# Сброс состояния перед началом нового действия
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		
		bot.send_message(message.chat.id, "Введите название города для получения расширенных данных о погоде:")
		user_info = get_user_data(message.chat.id)
		user_info['state'] = 'waiting_for_extended_weather'
		set_user_data(message.chat.id, user_info)
	elif get_user_data(message.chat.id).get('state') == 'waiting_for_extended_weather':
		# Отправляем сообщение о загрузке
		wait_msg = bot.send_message(message.chat.id, "⏳ Получаю расширенные данные о погоде...")
		
		city = message.text.strip()
		extended_weather = get_extended_weather_data(city=city)
		
		if extended_weather:
			basic = extended_weather['basic_weather']
			uv_index = extended_weather['uv_index']
			sun_times = extended_weather['sunrise_sunset']
			pressure = extended_weather['pressure']
			cloudiness = extended_weather['cloudiness']
			visibility = extended_weather['visibility']
			feels_like = extended_weather['feels_like']
			
			# Формируем сообщение с расширенными данными
			extended_info = f"Расширенная информация о погоде в {basic['name']}:\n\n"
			extended_info += f"🌡️ Температура: {basic['main']['temp']}°C (ощущается как {feels_like}°C)\n"
			extended_info += f"💧 Влажность: {basic['main']['humidity']}%\n"
			extended_info += f"🔽 Давление: {pressure} hPa\n"
			extended_info += f"💨 Ветер: {basic['wind']['speed']} м/с\n\n"
			
			extended_info += f"☀️ УФ-индекс: {uv_index}\n"
			extended_info += f"🌅 Восход: {sun_times['sunrise']}\n"
			extended_info += f"🌇 Закат: {sun_times['sunset']}\n\n"
			
			
			extended_info += f"☁️ Облачность: {cloudiness}%\n"
			extended_info += f"👁️ Видимость: {visibility} м\n\n"
			
			extended_info += f"☁️ Описание: {basic['weather'][0]['description'].capitalize()}\n"
			# Добавляем информацию о загрязнении воздуха, если доступна
			if extended_weather.get('air_pollution') and 'list' in extended_weather['air_pollution']:
				air_components = extended_weather['air_pollution']['list'][0]['components'] if extended_weather['air_pollution']['list'] else None
				if air_components:
					extended_info += f"\n🍃 Качество воздуха:\n"
					
					# Добавляем оценку для каждого параметра
					pm25_val = air_components.get('pm2_5', 0)
					pm10_val = air_components.get('pm10', 0)
					o3_val = air_components.get('o3', 0)
					no2_val = air_components.get('no2', 0)
					
					# Нормативные значения из функции analyze_air_pollution
					standards = {
						'pm2_5': 15.0,  # мкг/м³
						'pm10': 45.0,   # мкг/м³
						'o3': 100.0,    # мкг/м³
						'no2': 40.0     # мкг/м³
					}
					
					# Оценка PM2.5
					pm25_status = "норма" if pm25_val <= standards['pm2_5'] else f"превышение в {pm25_val/standards['pm2_5']:.1f} раз"
					extended_info += f"   PM2.5: {pm25_val} μg/m³ ({pm25_status})\n"
					
					# Оценка PM10
					pm10_status = "норма" if pm10_val <= standards['pm10'] else f"превышение в {pm10_val/standards['pm10']:.1f} раз"
					extended_info += f"   PM10: {pm10_val} μg/m³ ({pm10_status})\n"
					
					# Оценка O3
					o3_status = "норма" if o3_val <= standards['o3'] else f"превышение в {o3_val/standards['o3']:.1f} раз"
					extended_info += f"   O3: {o3_val} μg/m³ ({o3_status})\n"
					
					# Оценка NO2
					no2_status = "норма" if no2_val <= standards['no2'] else f"превышение в {no2_val/standards['no2']:.1f} раз"
					extended_info += f"   NO2: {no2_val} μg/m³ ({no2_status})\n"
			
			# Добавляем общий статус качества воздуха, если доступен
			if extended_weather.get('air_quality_analysis') and 'status_description' in extended_weather['air_quality_analysis']:
				air_status = extended_weather['air_quality_analysis']['status_description']
				extended_info += f"\n🌍 Общий статус воздуха: {air_status}\n"
			
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text=extended_info)

		else:
			bot.edit_message_text(chat_id=message.chat.id, message_id=wait_msg.message_id, text="Не удалось получить расширенные данные о погоде для указанного города. Проверьте название и попробуйте снова.")
		
		# Сброс состояния пользователя
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
	else:
		# Сброс состояния при выборе неизвестной команды или кнопки меню
		user_info = get_user_data(message.chat.id)
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
		bot.send_message(message.chat.id, "Для управления ботом используйте кнопки меню.")

# Обработка нажатий на inline-кнопки для управления подпиской
@bot.callback_query_handler(func=lambda call: call.data in ["subscribe", "unsubscribe"])
def handle_subscription(call):
	if call.data == "subscribe":
		subscribe_user(call.message.chat.id)
		bot.answer_callback_query(call.id, "")
		bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="✅ Уведомления включены!\n\nВы будете получать уведомления каждые 2 часа о важных изменениях погоды.", reply_markup=unsubscribe_markup())
	elif call.data == "unsubscribe":
		unsubscribe_user(call.message.chat.id)
		bot.answer_callback_query(call.id, "")
		bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="❌ Уведомления отключены.\n\nВы больше не будете получать автоматические уведомления о погоде.", reply_markup=subscribe_markup())

# Обработка нажатий на inline-кнопки
@bot.callback_query_handler(func=lambda call: True)
def handle_inline_buttons(call):
	if call.data.startswith('day_'):
		parts = call.data.split('_')
		if len(parts) >= 3:
			date = parts[1]
			city = '_'.join(parts[2:])  # Восстанавливаем название города, если в нем были подчеркивания
			
			# Получаем полный прогноз для города
			forecast = get_5_day_forecast_by_city(city)
			
			if forecast and date in forecast['forecasts']:
				day_data = forecast['forecasts'][date]
				
				# Формируем подробный прогноз для выбранного дня
				detail_response = f"Подробный прогноз на {date} для {forecast['city']['name']}:\n\n"
				detail_response += f"🌡️ Минимальная температура: {day_data['min_temp']:.0f}°C\n"
				detail_response += f"🔥 Максимальная температура: {day_data['max_temp']:.0f}°C\n"
				detail_response += f"☁️ Описание: {day_data['description'].capitalize()}\n\n"
				
				# Добавляем информацию из списка прогнозов за день
				for i, forecast_item in enumerate(day_data['forecasts_list'][:4]):  # Берем первые 4 прогноза за день
					time = forecast_item['dt_txt'].split(' ')[1][:5]  # Извлекаем время (HH:MM)
					temp = forecast_item['main']['temp']
					desc = forecast_item['weather'][0]['description']
					detail_response += f"{time}: {temp:.0f}°C, {desc.capitalize()}\n"
				
				# Отправляем подробный прогноз и редактируем предыдущее сообщение
				bot.send_message(call.message.chat.id, detail_response)
				bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
			else:
				bot.answer_callback_query(call.id, "Не удалось получить данные для выбранного дня.")

# Функции для создания клавиатур
def subscribe_markup():
	markup = telebot.types.InlineKeyboardMarkup()
	button = telebot.types.InlineKeyboardButton("🔔 Включить уведомления", callback_data="subscribe")
	markup.add(button)
	return markup

def unsubscribe_markup():
	markup = telebot.types.InlineKeyboardMarkup()
	button = telebot.types.InlineKeyboardButton("❌ Отключить уведомления", callback_data="unsubscribe")
	markup.add(button)
	return markup

# Обработка получения местоположения от пользователя
@bot.message_handler(content_types=['location'])
def handle_location(message):
	user_info = get_user_data(message.chat.id)
	if user_info.get('state') == 'waiting_for_location':
		# Проверяем, что местоположение не пустое
		if message.location is None:
			bot.send_message(message.chat.id, "Не удалось получить местоположение. Пожалуйста, отправьте ваше местоположение, используя кнопку 'Поделиться местоположением' в Telegram.")
			return
		
		latitude = message.location.latitude
		longitude = message.location.longitude
		
		# Проверяем, что координаты действительны
		if latitude is None or longitude is None or not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
			bot.send_message(message.chat.id, "Некорректные данные местоположения. Пожалуйста, отправьте ваше местоположение, используя кнопку 'Поделиться местоположением' в Telegram.")
			return
		
		# Получаем погоду по координатам
		weather = get_current_weather(latitude=latitude, longitude=longitude)
		
		if weather:
			temp = weather['main']['temp']
			humidity = weather['main']['humidity']
			wind_speed = weather['wind']['speed']
			pressure = weather['main']['pressure']
			description = weather['weather'][0]['description']
			city_name = weather.get('name', 'неизвестное место')
			
			response = f"Погода в вашем местоположении ({city_name}):\n\n"
			response += f"🌡️ Температура: {temp}°C\n"
			response += f"💧 Влажность: {humidity}%\n"
			response += f"💨 Ветер: {wind_speed} м/с\n"
			response += f"🔽 Давление: {pressure} hPa\n"
			response += f"☁️ Описание: {description.capitalize()}"
			
			bot.send_message(message.chat.id, response)
		else:
			bot.send_message(message.chat.id, "Не удалось получить данные о погоде для вашего местоположения.")
		
		# Сброс состояния пользователя
		if 'state' in user_info:
			del user_info['state']
			set_user_data(message.chat.id, user_info)
	else:
		bot.send_message(message.chat.id, "Для получения погоды по местоположению сначала нажмите 'Поиск по геолокации'.")

# Заглушка для остальных команд, которые будем реализовывать по мере продвижения
@bot.message_handler(commands=['help'])
def send_help(message):
	bot.send_message(message.chat.id, "Это бот для получения информации о погоде.")

# Функция для отправки уведомлений о погоде
def send_weather_notifications():
	while True:
		for chat_id_str in user_data_storage["subscriptions"].keys():
			chat_id = int(chat_id_str)
			try:
				# Получаем текущую погоду для пользователя (если у нас есть его местоположение или город)
				user_info = get_user_data(chat_id)
				if 'city' in user_info:
					weather = get_current_weather(city=user_info['city'])
					if weather:
						temp = weather['main']['temp']
						description = weather['weather'][0]['description']
						message = f"🌤️ Погодное уведомление: В {weather['name']} сейчас {temp}°C, {description}."
						
						bot.send_message(chat_id, message)
				else:
					# Если нет сохраненного города, отправляем стандартное сообщение
					bot.send_message(chat_id, "🌤️ Погодное уведомление: Не забудьте проверить погоду в вашем регионе!")
					
			except Exception as e:
				print(f"Ошибка при отправке уведомления пользователю {chat_id}: {e}")
			
			# Ждем 2 часа перед следующей отправкой
			time.sleep(7200)  # 7200 секунд = 2 часа

# Запускаем поток для уведомлений в фоне
notification_thread = threading.Thread(target=send_weather_notifications, daemon=True)
notification_thread.start()

# Обработка inline-запросов
@bot.inline_handler(lambda query: len(query.query) > 0)
def handle_inline_query(query):
	city = query.query.strip()
	weather = get_current_weather(city=city)
	
	results = []
	
	if weather:
		temp = weather['main']['temp']
		description = weather['weather'][0]['description'].capitalize()
		city_name = weather['name']
		# Получаем 5-дневный прогноз для формирования ссылки
		forecast = get_5_day_forecast_by_city(city_name)
		forecast_link = f"https://openweathermap.org/city/{weather.get('id', '')}" if weather.get('id') else ""
		
		# Создаем карточку с погодой
		result = telebot.types.InlineQueryResultArticle(
			id='1',
			title=f"Погода в {city_name}",
			description=f"{temp}°C, {description}",
			input_message_content=telebot.types.InputTextMessageContent(
				message_text=f"🌤️ Погода в 📍 {city_name}:\n\n"
				            f"🌡️ Температура: {temp}°C\n"
				            f"☁️ Описание: {description}\n\n"
				            f"🔗 [{city_name} - 5-дневный прогноз]({forecast_link})\n\n"
				            f"Для получения более подробной информации воспользуйтесь командами бота."
			)
		)
		results.append(result)

	else:
		# Если не удалось получить погоду, показываем сообщение об ошибке
		result = telebot.types.InlineQueryResultArticle(
			id='2',
			title="Город не найден",
			description="Проверьте название и попробуйте снова",
			input_message_content=telebot.types.InputTextMessageContent(
				message_text="Город не найден. Проверьте название и попробуйте снова."
			)
		)
		results.append(result)
	
	bot.answer_inline_query(query.id, results)

# Запуск бота
if __name__ == "__main__":
	print("🌤️ WeatherBot запущен!")
	bot.polling(none_stop=True)