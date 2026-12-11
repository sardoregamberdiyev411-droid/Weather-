import aiohttp
GEO='https://geocoding-api.open-meteo.com/v1/search'; API='https://api.open-meteo.com/v1/forecast'
CODES={0:'Ochiq osmon',1:'Asosan ochiq',2:'Qisman bulutli',3:'Bulutli',45:'Tuman',48:'Qirovli tuman',51:'Yengil shivalama',53:'Shivalama',55:'Kuchli shivalama',61:'Yengil yomg‘ir',63:'Yomg‘ir',65:'Kuchli yomg‘ir',71:'Yengil qor',73:'Qor',75:'Kuchli qor',80:'Yengil jala',81:'Jala',82:'Kuchli jala',95:'Momaqaldiroq',96:'Do‘lli momaqaldiroq',99:'Kuchli do‘lli momaqaldiroq'}
async def search_cities(name):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
        async with s.get(GEO,params={'name':name,'count':8,'language':'uz','format':'json'}) as r: r.raise_for_status(); return (await r.json()).get('results',[])
async def get_weather(lat,lon):
    p={'latitude':lat,'longitude':lon,'current':'temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m','daily':'temperature_2m_max,temperature_2m_min,precipitation_probability_max','forecast_days':1,'timezone':'auto'}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
        async with s.get(API,params=p) as r: r.raise_for_status(); return await r.json()
def format_weather(city,d):
    c=d.get('current',{}); day=d.get('daily',{}); code=c.get('weather_code'); val=lambda k:(day.get(k) or ['—'])[0]
    return (f"🌤 <b>{city}</b>\n\n<b>{CODES.get(code,'Ob-havo holati aniqlanmadi')}</b>\n🌡 Harorat: <b>{c.get('temperature_2m','—')}°C</b> (his qilinishi {c.get('apparent_temperature','—')}°C)\n💧 Namlik: {c.get('relative_humidity_2m','—')}%\n💨 Shamol: {c.get('wind_speed_10m','—')} km/soat\n🌧 Yog‘ingarchilik: {c.get('precipitation','—')} mm\n📈 Bugun: {val('temperature_2m_min')}°C / {val('temperature_2m_max')}°C\n☔ Yog‘ingarchilik ehtimoli: {val('precipitation_probability_max')}%\n\n<i>Model ma’lumoti • {c.get('time','—')} (mahalliy vaqt). Manba: Open-Meteo.</i>\n<i>Bu bevosita meteorologik stansiya kuzatuvi bo‘lmasligi mumkin.</i>")
