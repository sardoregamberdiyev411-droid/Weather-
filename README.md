# TheWeatherUz

Telegram ob-havo boti. Shaxsiy chat, guruh va kanallarda ishlaydi; har bir manzil o'z shahrini tanlaydi va ob-havo xabarlarini 10 daqiqada oladi.

## O'rnatish

Python 3.11 yoki yangiroq versiya kerak. Virtual muhit yarating, requirements.txt paketlarini o'rnating, .env.example faylidan .env nusxa oling va BotFather tokenini faqat .env ichiga kiriting. Ishga tushirish: python -m app.main

## Buyruqlar

- /start — boshlash
- /city Toshkent — shahar tanlash
- /addchannel @kanal — shaxsiy chatdan kanal ulash (bot kanal administratori bo'lishi shart)
- /pause va /resume — joriy chat xabarlarini to'xtatish yoki qayta yoqish
- /destinations — ulangan manzillar ro'yxati

Guruh shahrini faqat guruh administratori o'zgartira oladi.

## Aniqlik

Hozirgi manba Open-Meteo prognoz modeli. Joriy qiymatlar har doim ham meteorologik stansiyadan olingan bevosita kuzatuv emas; bot xabarda buni aniq belgilaydi. 10 daqiqa — bot yuborish jadvali, provayder yangilanish chastotasi emas.

Tokenni GitHub'ga joylamang. SQLite ma'lumotlar bazasi data/ ichida saqlanadi va Git'dan chiqarilgan.
