# TheWeatherUz — Product Roadmap

## Maqsad
TheWeatherUz'ni O'zbekiston hududlariga mos, Telegram-first ob-havo platformasiga aylantirish. Mavjud aiogram bot, Render deploy va cron-job.org oqimi saqlanadi; katta o'zgarishlar kichik, tekshiriladigan bosqichlarda qilinadi.

## Hozirgi holat va audit
- Python + aiogram bot, aiohttp HTTP server, SQLite saqlash.
- Open-Meteo geocoding va forecast ishlatiladi.
- Telegram private chat va guruh buyruqlari mavjud; kanalni ulash boshlang'ich holatda.
- `/health` health-check va `POST /cron` maxfiy header bilan himoyalangan endpoint sifatida mavjud.
- GPS joylashuvini foydalanuvchi ixtiyoriy yuborishi uchun `/gps` va Telegram location handler qo'shilgan.
- SQLite Render ephemeral diskida saqlansa, deploy/restart yoki instance almashtirilganda ma'lumot yo'qolishi mumkin.
- Joriy ob-havo maydonlari Open-Meteo model mahsuloti; buni bevosita stansiya kuzatuvi deb ko'rsatmaslik kerak.
- Hozircha avtomatik testlar va to'liq production monitoring tasdiqlanmagan.

## Ishlash tamoyillari
1. Mavjud endpoint, buyruq va ma'lumotlar sxemasini sababsiz buzmaslik.
2. Har bosqichda kichik o'zgarish, test, GitHub commit, keyin Render deploy.
3. GPS faqat foydalanuvchi Telegram orqali aniq yuborganda olinadi; fon rejimida kuzatish yo'q.
4. Ob-havo manbasi va ma'lumot turi xabarda ochiq ko'rsatiladi.
5. API kalitlari, bot tokeni va cron siri faqat Render Environment Variables'da saqlanadi.
6. Aniqlik, qamrov va yangilanish chastotasi provayder imkoniyatidan ortiq deb va'da qilinmaydi.

## Bosqichlar

### 0. Barqarorlik va xavfsizlik
- Python modullarini sintaksis/import testlari bilan tekshirish.
- `/health`, `/cron`, Telegram polling va Render port ishini sinash.
- Cron secret, xatolar, takroriy yuborish va timeout boshqaruvi.
- Render uchun doimiy ma'lumotlar bazasi/disk strategiyasini tanlash.
**Tugatish mezoni:** deploydan keyin bot ishlaydi, cron autentifikatsiyasi va xato holatlari sinovdan o'tadi.

### 1. O'zbekiston geografik katalogi
- Qoraqalpog'iston Respublikasi, 12 viloyat va Toshkent shahrini alohida ma'muriy birlik sifatida ko'rsatish.
- Tanlash oqimi: mamlakat → viloyat/respublika/Toshkent shahri → tuman yoki mustaqil shahar → (keyingi kengayish) shaharcha/mahalla.
- Har bir viloyat tarkibidagi barcha amaldagi tumanlar va viloyatga bo'ysunuvchi shaharlarni kiritish.
- Samarqand shahri va Samarqand viloyatini, shuningdek Kattaqo'rg'on shahri va Kattaqo'rg'on tumanini alohida saqlash.
- Rasmiy Milliy statistika qo'mitasi SIAT ma'lumotidagi 2026-yil kesimidan foydalanish: tumanlar ko'rsatkichi O'zbekiston bo'yicha 177 ta; shaharlar alohida birlik sifatida ham ko'rsatiladi.
- Katalogda har bir hudud uchun yagona ID, ota-hudud IDsi, toifa, ko'rsatiladigan nom, geokodlash so'rovi va tasdiqlangan koordinata bo'lishi kerak.
- Geokodlash natijalarini faqat tanlangan viloyat/tuman bilan mos kelsa qabul qilish; nomdosh joylarni boshqa viloyatlardan aralashtirmaslik.
- Dastlab viloyat/tuman/shahar darajasi; mahalla va qishloq/shaharchalar alohida ishonchli koordinata manbasi topilgach qo'shiladi.
**Tugatish mezoni:** har bir ma'muriy birlik to'g'ri ota-hudud ostida chiqadi, shahar va tuman nomdoshlari chalkashmaydi, tanlangan joy koordinatasi tekshiriladi.

### 2. Joylashuv va shaxsiy sozlamalar
- Telegram GPS yuborish.
- Joylashuvni o'zgartirish/o'chirish, maxfiylik haqida tushuntirish.
- Har bir foydalanuvchi va kanal/guruh uchun alohida joylashuv.
- Vaqt zonasi va til sozlamalari.

### 3. Prognoz markazi
- Joriy sharoit, soatlik 24/48 soatlik prognoz.
- 7 va 14 kunlik prognoz.
- Harorat, seziladigan harorat, yog'in, shamol, namlik, bosim.
- Keshlangan so'rovlar va provayder limitlarini boshqarish.

### 4. Ogohlantirishlar
- Kuchli shamol, yog'in, issiq/sovuq va boshqa hodisalar.
- Rasmiy ogohlantirish manbasi mavjud hududlarda faqat tasdiqlangan ogohlantirish.
- Takroriy xabarlarni cheklash va foydalanuvchi roziligi bilan obuna.

### 5. Havo sifati va quyosh ma'lumotlari
- AQI, PM2.5, PM10 va UV indeksi (ma'lumot mavjud bo'lgan joylarda).
- Quyosh chiqishi/botishi.
- Har bir ko'rsatkichning manbasi va yangilanish vaqti.

### 6. Xaritalar
- Yog'ingarchilik/radar qatlami, agar hudud va litsenziya bo'yicha ishonchli provayder topilsa.
- Joylashuv markerlari va xarita orqali nuqta tanlash.
- Xarita ma'lumotining vaqt tamg'asi.

### 7. Telegram tajribasi
- O'zbek, rus, ingliz tillari.
- Shaxsiy chat, guruh va kanal uchun mustaqil sozlamalar.
- Post shablonlari, rasmli prognoz, yuborish jadvali.
- Kanal administratorlari uchun sodda ulash/boshqarish oqimi.

### 8. Admin panel va analitika
- Foydalanuvchi, chat, kanal va hudud statistikasi.
- Cron/deploy/API holati va xatolar jurnali.
- Admin autentifikatsiyasi va rollar.
- Sozlamalarni xavfsiz boshqarish.

### 9. Production tayyorgarligi
- Avtomatik testlar, backup/restore, monitoring.
- Ma'lumotlar bazasi migratsiyalari.
- Rate limit, retry/backoff va API xarajat nazorati.
- Maxfiylik siyosati va xizmat holati sahifasi.

## Birinchi bajariladigan ish
Avval 0-bosqich: mavjud kodni to'liq testlash va deploy/cron oqimini barqarorlashtirish. Keyin 1-bosqichdagi O'zbekiston geografik katalogi. Katta funksiyalar bir yo'la qo'shilmaydi.
