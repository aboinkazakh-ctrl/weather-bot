import telebot
import requests
import schedule
import time
import threading
from datetime import datetime

BOT_TOKEN = "8753105900:AAG-kX0IaCATMX1QJPKHN91g_0KrHaAF7Ks"
WEATHER_API = "54d439db40461ca4042cfc3f76ee4c4d"

bot = telebot.TeleBot(BOT_TOKEN)

# Пайдаланушылар деректері
user_data = {}

# Ауа райы иконкалары
def get_icon(condition):
    icons = {
        "Clear": "☀️", "Clouds": "☁️", "Rain": "🌧️",
        "Drizzle": "🌦️", "Thunderstorm": "⛈️", "Snow": "❄️",
        "Mist": "🌫️", "Fog": "🌫️", "Haze": "🌫️"
    }
    return icons.get(condition, "🌡️")

# Киім кеңесі
def get_clothing(temp):
    if temp >= 30:
        return "🩳 Жеңіл киім: шорт, жеңіл футболка. Күн көзінен қорған!"
    elif temp >= 20:
        return "👕 Жайлы: жеңіл футболка немесе жұқа жейде жеткілікті."
    elif temp >= 10:
        return "🧥 Жеңіл куртка немесе кофта киген жөн."
    elif temp >= 0:
        return "🧣 Жылы куртка, шарф, қолғап ұмытпа!"
    else:
        return "🥶 Өте суық! Тон, бас киім, жылы етік міндетті."

# Ауа райын алу
def get_weather(city):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API}&units=metric&lang=ru"
    res = requests.get(url).json()
    if res.get("cod") != 200:
        return None
    return res

# 5 күндік болжам алу
def get_forecast(city):
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API}&units=metric&lang=ru&cnt=40"
    res = requests.get(url).json()
    if res.get("cod") != "200":
        return None
    return res

# Ауа райы хабарламасын қалыптастыру
def format_weather(city):
    data = get_weather(city)
    if not data:
        return "Қала табылмады. Дұрыс жазғаныңды тексер."

    temp = round(data["main"]["temp"])
    feels = round(data["main"]["feels_like"])
    humidity = data["main"]["humidity"]
    wind = round(data["wind"]["speed"])
    condition = data["weather"][0]["main"]
    desc = data["weather"][0]["description"]
    icon = get_icon(condition)
    clothing = get_clothing(temp)

    return (
        f"{icon} *{city.upper()} — Қазіргі ауа райы*\n\n"
        f"🌡️ Температура: *{temp}°C* (сезіледі {feels}°C)\n"
        f"💧 Ылғалдылық: *{humidity}%*\n"
        f"💨 Жел: *{wind} м/с*\n"
        f"🌤️ Жағдай: *{desc}*\n\n"
        f"👗 *Киім кеңесі:*\n{clothing}"
    )

# 5 күндік болжам хабарламасы
def format_forecast(city):
    data = get_forecast(city)
    if not data:
        return "Болжам алу мүмкін болмады."

    msg = f"📅 *{city.upper()} — 5 күндік болжам*\n\n"
    seen_days = []
    for item in data["list"]:
        date = item["dt_txt"].split(" ")[0]
        if date not in seen_days and "12:00:00" in item["dt_txt"]:
            seen_days.append(date)
            temp = round(item["main"]["temp"])
            condition = item["weather"][0]["main"]
            desc = item["weather"][0]["description"]
            icon = get_icon(condition)
            humidity = item["main"]["humidity"]
            wind = round(item["wind"]["speed"])
            msg += (
                f"{icon} *{date}*\n"
                f"🌡️ {temp}°C | 💧 {humidity}% | 💨 {wind} м/с\n"
                f"☁️ {desc}\n\n"
            )
    return msg

# /start
@bot.message_handler(commands=["start"])
def start(message):
    uid = message.chat.id
    user_data[uid] = {"city": None, "notify_time": None}
    bot.send_message(uid,
        "👋 Сәлем! Мен ауа райы ботымын!\n\n"
        "📍 Қалаңды жаз, ауа райын айтайын!\n\n"
        "Командалар:\n"
        "/weather — қазіргі ауа райы\n"
        "/forecast — 5 күндік болжам\n"
        "/setcity — қала орнату\n"
        "/notify — автохабарлама уақытын орнату\n"
        "/stopnotify — автохабарламаны өшіру\n"
        "/help — көмек",
        parse_mode="Markdown"
    )

# /help
@bot.message_handler(commands=["help"])
def help_cmd(message):
    bot.send_message(message.chat.id,
        "🆘 *Командалар тізімі:*\n\n"
        "/weather — қазіргі ауа райы\n"
        "/forecast — 5 күндік болжам\n"
        "/setcity [қала] — қала орнату\n"
        "/notify [HH:MM] — автохабарлама уақыты\n"
        "/stopnotify — автохабарламаны өшіру\n\n"
        "Мысал: `/setcity Almaty`\n"
        "Мысал: `/notify 07:30`",
        parse_mode="Markdown"
    )

# /setcity
@bot.message_handler(commands=["setcity"])
def set_city(message):
    uid = message.chat.id
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.send_message(uid, "📍 Қаланы осылай жаз:\n`/setcity Almaty`", parse_mode="Markdown")
        return
    city = parts[1].strip()
    data = get_weather(city)
    if not data:
        bot.send_message(uid, "❌ Қала табылмады. Ағылшынша жазып көр.\nМысал: `Almaty`, `Astana`", parse_mode="Markdown")
        return
    if uid not in user_data:
        user_data[uid] = {}
    user_data[uid]["city"] = city
    bot.send_message(uid, f"✅ Қала орнатылды: *{city}*", parse_mode="Markdown")

# /weather
@bot.message_handler(commands=["weather"])
def weather_cmd(message):
    uid = message.chat.id
    city = user_data.get(uid, {}).get("city")
    if not city:
        bot.send_message(uid, "📍 Алдымен қаланды орнат:\n`/setcity Almaty`", parse_mode="Markdown")
        return
    bot.send_message(uid, format_weather(city), parse_mode="Markdown")

# /forecast
@bot.message_handler(commands=["forecast"])
def forecast_cmd(message):
    uid = message.chat.id
    city = user_data.get(uid, {}).get("city")
    if not city:
        bot.send_message(uid, "📍 Алдымен қаланды орнат:\n`/setcity Almaty`", parse_mode="Markdown")
        return
    bot.send_message(uid, format_forecast(city), parse_mode="Markdown")

# /notify
@bot.message_handler(commands=["notify"])
def set_notify(message):
    uid = message.chat.id
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.send_message(uid, "⏰ Уақытты осылай жаз:\n`/notify 07:30`", parse_mode="Markdown")
        return
    t = parts[1].strip()
    try:
        datetime.strptime(t, "%H:%M")
    except ValueError:
        bot.send_message(uid, "❌ Формат дұрыс емес. Мысал: `07:30`", parse_mode="Markdown")
        return
    if uid not in user_data:
        user_data[uid] = {}
    user_data[uid]["notify_time"] = t
    bot.send_message(uid, f"✅ Автохабарлама орнатылды: *{t}* сайын күнде жіберіледі.", parse_mode="Markdown")

# /stopnotify
@bot.message_handler(commands=["stopnotify"])
def stop_notify(message):
    uid = message.chat.id
    if uid in user_data:
        user_data[uid]["notify_time"] = None
    bot.send_message(uid, "🔕 Автохабарлама өшірілді.")

# Автохабарлама функциясы
def send_auto_notifications():
    now = datetime.now().strftime("%H:%M")
    for uid, data in user_data.items():
        if data.get("notify_time") == now and data.get("city"):
            try:
                bot.send_message(uid, format_weather(data["city"]), parse_mode="Markdown")
            except:
                pass

# Schedule жіберу
def run_schedule():
    schedule.every().minute.do(send_auto_notifications)
    while True:
        schedule.run_pending()
        time.sleep(30)

# Кез келген мәтін
@bot.message_handler(func=lambda m: True)
def any_text(message):
    bot.send_message(message.chat.id,
        "Қаланы тікелей жазсаң ауа райын айтамын!\n"
        "Немесе /help деп жаз.",
        parse_mode="Markdown"
    )

# Іске қосу
if __name__ == "__main__":
    t = threading.Thread(target=run_schedule)
    t.daemon = True
    t.start()
    print("Бот іске қосылды!")
    bot.infinity_polling()
