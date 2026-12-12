# TheWeatherUz

Telegram ob-havo boti. Shaxsiy chat, guruh va kanallarda ishlaydi. Har bir manzil o'z shahrini tanlaydi.

## Ishga tushirish

Python 3.11 yoki yangiroq versiya kerak. `requirements.txt` paketlarini o'rnating, `.env.example` faylidan `.env` nusxa oling va BotFather tokenini faqat `.env` ichiga kiriting. Ishga tushirish: `python -m app.main`.

## Render sozlamalari

- Service turi: **Web Service**
- Build Command: `pip install -r requirements.txt`
- Start Command: `python -m app.main`
- Environment: `BOT_TOKEN`, `CRON_SECRET`, `DB_PATH=data/weather.db`, `UPDATE_INTERVAL_MINUTES=10`.
- Render automatically provides `RENDER_EXTERNAL_URL`; the bot uses this to register a Telegram webhook. Do not run a second polling process with the same bot token.

`CRON_SECRET` uchun uzun, tasodifiy maxfiy qiymat belgilang. Uni GitHub'ga joylamang.

## Cron-job.org

Cron-job.org'da har 10 daqiqada quyidagi so'rovni yuboring:

- URL: `https://YOUR-RENDER-SERVICE.onrender.com/cron`
- Method: `POST`
- Header: `X-Cron-Secret: YOUR_CRON_SECRET`
- Body: bo'sh

Render’da Telegram yangilanishlari maxfiy, token asosida yaratilgan webhook manzili orqali qabul qilinadi; webhook siri bot tokenidan hosil qilinadi va alohida environment qiymati talab qilmaydi. Mahalliy ishga tushirishda `RENDER_EXTERNAL_URL` bo‘lmasa polling rejimi ishlaydi.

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

Ob-havo ma'lumotlari ko'p manbali tartibda olinadi: Open-Meteo asosiy prognoz xizmati, u vaqtincha ishlamasa MET Norway zaxira prognozi ishga tushadi. Zaxira xizmatining ma'lumotlari ichki formatga moslashtiriladi; 14 kunlik so'rovda zaxira manbada mavjud bo'lgan kunlargina ko'rsatiladi. Har bir xabarda amaldagi ma'lumot manbasi va CC BY 4.0 litsenziyasi bo'yicha qisqa havola beriladi. Bu manba ko'rsatish litsenziya talabidir; manbani butunlay yashirish mumkin emas.

MET Norway global prognozlarini odatda 6 soatda yangilaydi; bir xil koordinata bo'yicha so'rovlar kamida 3 soat keshlanadi va javobning Expires sarlavhasi uzoqroq muddat belgilasa, o'sha muddatga rioya qilinadi. Open-Meteo va MET Norway prognozlari meteorologik stansiyaning bevosita kuzatuvi yoki rasmiy ogohlantirish o'rnini bosmaydi. Open-Meteo bepul API rejimi notijorat foydalanish uchun; tijorat maqsadida ishlatishdan oldin alohida ruxsat/shartlarni tekshirish kerak.

Cron-job xabar yuborish chastotasini belgilaydi, prognoz ma'lumotlari esa har bir xizmatning o'z yangilanish jadvaliga ega.

Render bepul xizmatidagi fayl tizimi doimiy saqlash kafolatiga ega emas. Xizmat qayta yaratilsa, SQLite bazasidagi ulangan manzillar yo'qolishi mumkin. Barqaror ishlatish uchun doimiy disk yoki tashqi ma'lumotlar bazasi kerak bo'ladi.

Bot tokeni va cron maxfiy kalitini hech qachon GitHub'ga joylamang.


## Hudud koordinatalari va manba

175 ta tuman va 31 ta viloyatga bo'ysunuvchi shahar uchun koordinatalar hududlarning ma'muriy chegara poligonlaridan hisoblangan WGS84 maydon markazlaridir. Bu nuqtalar meteorologik stansiya joylashuvi yoki rasmiy kuzatuv qiymati degani emas.

- Chegara ma'lumotlari: [Uzbekistan administrative boundaries](https://github.com/negeloT/uzbekistan_borders), `LVL_3/GEOJSON_LVL_3/UZB_OSM_BORDER_LVL_3.geojson`.
- Litsenziya: CC BY 4.0.
- OSM ma'lumotlari: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

Namangan shahrining Davlatobod va Yangi Namangan ichki tumanlari ushbu 175+31 qatlamida alohida poligon sifatida berilmagan. Shu sababli ularga ota-shahar koordinatasi avtomatik berilmaydi; ular alohida geokoder natijasi viloyat va ota-shahar bilan tasdiqlangandagina saqlanadi.
