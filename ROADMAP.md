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
- Birinchi ekranda 14 ta yuqori darajadagi hudud alohida tugma sifatida ko'rsatiladi: Qoraqalpog'iston Respublikasi, 12 viloyat va Toshkent shahri.
- Foydalanuvchi bitta hududni tanlagach, faqat shu hududga tegishli ichki ma'muriy birliklar ro'yxati ochiladi.
- Viloyatlar uchun: viloyat → tuman va viloyatga bo'ysunuvchi shahar → (keyingi bosqich) shaharcha/qishloq/mahalla.
- Toshkent shahri uchun: shahar → uning tumanlari.
- Qoraqalpog'iston Respublikasi uchun: respublika → uning tumanlari va tegishli shaharlar.
- Har bir tuman va shahar alohida tanlanadi; nomdosh joylar boshqa viloyatlardan aralashtirilmaydi.
- Samarqand shahri va Samarqand tumani, Kattaqo'rg'on shahri va Kattaqo'rg'on tumani alohida birliklar bo'ladi.
- SIATning 2026-yil 12-iyunda yangilangan 2.01.01.0036 'Tumanlar' jadvali asosiy tekshiruv manbasi: https://siat.stat.uz/data/307/ . SIAT bo‘yicha respublika jami 177 ta. Botdagi 175 ta asosiy `districts` yozuviga Namangan shahri tarkibidagi 2 ta ichki tuman — Davlatobod va Yangi Namangan — `city_districts` orqali qo‘shib hisoblanganda jami 177 ta bo‘ladi. Namangan viloyati SIAT yig‘indisi 13: 11 ta viloyat tumani va 2 ta shahar tumani. Shu sabab ichki shahar tumanlari viloyat tumanlari ro‘yxatiga aralashtirilmaydi. Ularning mavjudligi hukumat portali va tegishli rasmiy hujjatlar bilan tasdiqlangan. Manbalar: https://gov.uz/oz/namangan/departments/regional va https://gov.uz/oz/namangancity/departments/regional .
- Har bir yozuvda yagona MHOBT kodi, ota-hudud kodi, birlik turi, nomi va ob-havo koordinatasi saqlanishi kerak.
- Shaharcha va qishloq aholi punktlari bo‘yicha SIAT 2.01.01.0031 va 2.01.01.0032 jadvallari 2026-yil 12-iyun holatiga hudud/tuman kesimida faqat sonlarni beradi; ular alohida punkt nomlari ro‘yxati emas. Masalan, 2026-yilda respublika bo‘yicha 1 060 ta shaharcha va 10 987 ta qishloq aholi punkti ko‘rsatilgan. Shu sabab bu jadvallardan nomlar ro‘yxatini avtomatik yasash yoki taxminiy nom qo‘shish mumkin emas. Manbalar: https://siat.stat.uz/data/287/ va https://siat.stat.uz/data/280/ .
- 2025-yil 30-iyuldagi 475-son qaror geografik obyekt turlarini (shahar, tuman, shaharcha, qishloq, ovul) tasniflaydi, ammo SIAT jadvallaridagi sonlar har bir obyektning MHOBT kodi va nomi bilan to‘liq katalog o‘rnini bosa olmaydi. To‘liq katalog uchun rasmiy MHOBT/ma’muriy manzillar reyestridan obyekt kodi, ota-hudud kodi, turi va nomi olinishi shart. Manba: https://lex.uz/uz/mact/-7655102 .
- To‘liq rasmiy nomlar va ota-hudud bog‘lanishi topilmaguncha shaharcha/qishloq/ovul tanlash menyusi ishlab chiqilmaydi; hozirgi 14 hudud → tuman/shahar tanlovi saqlanadi. Keyin katalogni alohida data faylga ajratib, har bir yozuvning MHOBT kodi va parent kodini test bilan tekshirish kerak.
- Geokodlash natijasi tanlangan ota-hududga mosligi tekshirilgandan keyingina qabul qilinadi.
- Qidiruv ham qo'shiladi, lekin u bosqichma-bosqich ro'yxat tanlashning o'rnini bosmaydi.
**Tugatish mezoni:** 14 ta hudud alohida ko'rinadi; ulardan biri tanlanganda faqat uning ichki rasmiy birliklari chiqadi; tanlangan tuman/shahar uchun to'g'ri koordinata va prognoz olinadi.
### 2. Joylashuv va shaxsiy sozlamalar
- Telegram GPS yuborish.
- Joylashuvni o'zgartirish/o'chirish, maxfiylik haqida tushuntirish.
- Har bir foydalanuvchi va kanal/guruh uchun alohida joylashuv.
- Vaqt zonasi va til sozlamalari.

### 3. Prognoz markazi
- Hozirgi ob-havo va soatbay prognoz: kamida keyingi 24 soat.
- 7 kunlik va 14 kunlik prognoz; 14 kunlik davrda noaniqlik oshishini foydalanuvchiga tushuntirish.
- Harorat, seziladigan harorat, namlik, shamol tezligi/yo'nalishi va kuchayishi, yomg'ir/qor/yog'ingarchilik miqdori va ehtimoli, atmosfera bosimi.
- Kunlik eng yuqori/past harorat va quyosh chiqishi/botishi.
- Ko'rsatkichlar uchun birlik, vaqt zonasi, manba va oxirgi yangilanish vaqti.
- Keshlangan so'rovlar va provayder limitlarini boshqarish.

### 4. Xavfli ob-havo hodisalari va ogohlantirishlar
- Kuchli shamol va shamol tezligi/gust ko'rsatkichlari.
- Kuchli yomg'ir, jala, qor, do'l, momaqaldiroq va chaqmoq xavfi.
- Haddan tashqari issiq, keskin sovuq, muzlama va tuman.
- Suv toshqini yoki boshqa xavf haqida faqat vakolatli rasmiy manba ma'lumoti mavjud bo'lsa xabar berish.
- Prognozga asoslangan xavf signali bilan rasmiy favqulodda ogohlantirishni aniq ajratish; model prognozini rasmiy ogohlantirish deb ko'rsatmaslik.
- Har bir ogohlantirishda hudud, amal qilish davri, chiqarilgan vaqt, manba va tavsiya etilgan ehtiyot chorasi.
- Foydalanuvchi/guruh/kanal bo'yicha hodisa turlari va ogohlantirish chegaralarini sozlash.
- Bir hodisa uchun takroriy xabarlarni birlashtirish, yangilanish yoki bekor qilinishini alohida ko'rsatish.
**Tugatish mezoni:** ogohlantirishlar hududga mos, manbasi va vaqti ko'rsatilgan, takrorlanishi nazorat qilingan va rasmiy xabarlardan farqlangan bo'ladi.

### 5. Ekologik ma'lumotlar va quyosh ko'rsatkichlari
- AQI (indeks turi va rangli/toifali izoh bilan), PM2.5 va PM10 konsentratsiyasi.
- UV indeksi va xavfsiz ta'sirlanish bo'yicha qisqa izoh.
- Quyosh chiqishi va botishi, kunduz davomiyligi.
- Ma'lumot mavjud bo'lmagan hududda taxminiy qiymatni o'ylab topmaslik; "ma'lumot mavjud emas" deb ko'rsatish.
- AQI shkalasi, birliklar, manba, o'lchov/prognoz turi va yangilangan vaqtni aniq ko'rsatish.
- Ekologik ma'lumotlarni ob-havo prognozidan alohida keshlash va provayder limitlarini boshqarish.
**Tugatish mezoni:** AQI, PM2.5, PM10, UV, quyosh chiqishi/botishi manba va vaqt belgisi bilan ko'rsatiladi; qamrov bo'lmagan joyda noto'g'ri qiymat chiqarilmaydi.

### 6. Xaritalar
- O'zbekiston xaritasi va tanlangan hudud/foydalanuvchi GPS nuqtasi markerlari.
- GPS koordinatalari (kenglik/uzunlik) va xaritadan nuqta tanlash.
- Yomg'ir va qor qatlamlari; radar animatsiyasi faqat ishonchli, litsenziyasi mos va O'zbekistonni qamrab oluvchi provayder mavjud bo'lsa.
- Xarita qatlamlari uchun vaqt tamg'asi, qamrov chegarasi va manba.
- Radar mavjud bo'lmasa, uni jonli radar deb ko'rsatmaslik; model prognoz qatlamini alohida belgilash.

### 7. Telegram platformasi
- To'liq o'zbek, rus va ingliz tillari: menyu, tugma, xatolik, prognoz, ogohlantirish va admin xabarlari.
- Shaxsiy chat, guruh va kanalni alohida manzil sifatida boshqarish; har birida mustaqil hudud, til, jadval va faol/to'xtatilgan holat.
- Bir chatga bir nechta hudud qo'shish va bitta xabarda yoki alohida postlarda ko'rsatish.
- Har 10 daqiqalik avtomatik postni sozlanadigan jadvalga aylantirish; keraksiz takroriy postlarni oldini olish.
- Kanalni ulash, bot admin huquqini tekshirish, kanal egasi/admini tomonidan tasdiqlash va kanal sozlamalarini shaxsiy chatdan boshqarish.
- Ob-havo, 24 soatlik prognoz, haftalik prognoz, ekologik ko'rsatkich va xavf ogohlantirishi uchun alohida post shablonlari.
- Telegram rate limit, retry_after, xabar uzunligi va yuborish xatolarini boshqarish.
**Tugatish mezoni:** private/group/channel rejimlari bir-birining sozlamasini buzmaydi; uch til to'liq; ko'p hudud va rejalashtirilgan postlar barqaror ishlaydi.

### 8. Web admin panel va monitoring
- Alohida himoyalangan web admin panel; faqat ruxsat berilgan admin ID/rollar kira oladi.
- Foydalanuvchilar, shaxsiy chatlar, guruhlar, kanallar va faol hududlar ro'yxati.
- Kunlik/haftalik/oylik statistika: foydalanuvchilar, faol manzillar, yuborilgan postlar, ogohlantirishlar va xatolar.
- Kanal/guruhni vaqtincha to'xtatish, qayta yoqish, hududini va tilini boshqarish.
- API holati: so'nggi muvaffaqiyatli so'rov, 429/5xx xatolari, javob vaqti, kesh samaradorligi va provayder qamrovi.
- Cron holati: oxirgi ishga tushish, keyingi rejalashtirilgan vaqt, yuborilgan/muvaffaqiyatsiz xabarlar.
- Xatolar jurnali: vaqt, modul, chat identifikatori (keraksiz shaxsiy ma'lumotlarsiz), xato turi va kuzatish identifikatori.
- Admin amallari auditi; token va maxfiy kalitlarni panelda hech qachon ochiq ko'rsatmaslik.
- Xavfsiz autentifikatsiya, CSRF himoyasi, rate limit va sessiya muddati.
**Tugatish mezoni:** admin foydalanuvchi/chat/kanalni ko'ra oladi va boshqaradi, statistika va API/cron/xato holatini kuzatadi; maxfiy ma'lumotlar himoyalangan.

### 9. Production tayyorgarligi
- Avtomatik testlar, backup/restore, monitoring.
- Ma'lumotlar bazasi migratsiyalari.
- Rate limit, retry/backoff va API xarajat nazorati.
- Maxfiylik siyosati va xizmat holati sahifasi.

## Birinchi bajariladigan ish
Avval 0-bosqich: mavjud kodni to'liq testlash va deploy/cron oqimini barqarorlashtirish. Keyin 1-bosqichdagi O'zbekiston geografik katalogi. Katta funksiyalar bir yo'la qo'shilmaydi.
