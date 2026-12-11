# TheWeatherUz

Telegram ob-havo boti. Shaxsiy chat, guruh va kanallarda ishlaydi. Har bir manzil o'z shahrini tanlaydi.

## Ishga tushirish

Python 3.11 yoki yangiroq versiya kerak. `requirements.txt` paketlarini o'rnating, `.env.example` faylidan `.env` nusxa oling va BotFather tokenini faqat `.env` ichiga kiriting. Ishga tushirish: `python -m app.main`.

## Render sozlamalari

- Service turi: **Web Service**
- Build Command: `pip install -r requirements.txt`
- Start Command: `python -m app.main`
- Environment: `BOT_TOKEN`, `CRON_SECRET`, `DB_PATH=data/weather.db`, `UPDATE_INTERVAL_MINUTES=10`

`CRON_SECRET` uchun uzun, tasodifiy maxfiy qiymat belgilang. Uni GitHub'ga joylamang.

## Cron-job.org

Cron-job.org'da har 10 daqiqada quyidagi so'rovni yuboring:

- URL: `https://YOUR-RENDER-SERVICE.onrender.com/cron`
- Method: `POST`
- Header: `X-Cron-Secret: YOUR_CRON_SECRET`
- Body: bo'sh

`GET /health` faqat xizmat holatini tekshiradi va ob-havo yubormaydi. `POST /cron` esa faol manzillarga ob-havo xabarini yuboradi. Himoya uchun to'g'ri `X-Cron-Secret` headeri shart.

## Buyruqlar

- `/start` — boshlash
- `/regions` — avval viloyat, keyin shahar yoki tumanni tanlash; Namangan shahri ichida Davlatobod va Yangi Namangan tumanlari alohida
- `/gps` — shaxsiy chatda GPS yuborish tugmasi
- `/map` — saqlangan joyni Telegram xaritasida ko'rsatish
- `/coords` — saqlangan joy koordinatalarini ko'rsatish
- `/forecast` — keyingi 24 soat va 7 kunlik prognoz
- `/forecast14` — 14 kunlik prognoz
- `/addchannel @kanal` — kanal ulash; keyin `/regions` dagidek viloyat, shahar yoki tumanni tanlash (bot kanal administratori bo'lishi shart)
- `/pause` va `/resume` — joriy chat xabarlarini to'xtatish yoki qayta yoqish
- `/pausechannel @kanal` va `/resumechannel @kanal` — kanal xabarlarini shaxsiy chatdan boshqarish
- `/destinations` — ulangan manzillar ro'yxati

Guruh shahrini faqat guruh administratori o'zgartira oladi.

## Aniqlik va saqlash

Ob-havo manbasi Open-Meteo prognoz modeli. Joriy qiymatlar har doim ham meteorologik stansiyadan olingan bevosita kuzatuv emas; bot buni xabarda ko'rsatadi. Cron-job yuborish chastotasini belgilaydi, provayder ma'lumotlari esa o'z yangilanish jadvaliga ega.

Render bepul xizmatidagi fayl tizimi doimiy saqlash kafolatiga ega emas. Xizmat qayta yaratilsa, SQLite bazasidagi ulangan manzillar yo'qolishi mumkin. Barqaror ishlatish uchun doimiy disk yoki tashqi ma'lumotlar bazasi kerak bo'ladi.

Bot tokeni va cron maxfiy kalitini hech qachon GitHub'ga joylamang.
