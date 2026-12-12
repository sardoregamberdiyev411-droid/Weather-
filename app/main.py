import asyncio
import hmac
import json
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from html import escape

from aiogram.types import (
    Message,
    Update,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)

from .config import load_config
from .webhook import webhook_credentials, verify_webhook_secret
from .database import Database
from .weather import search_cities, match_city_districts, match_region_areas, get_weather, format_weather, format_forecast
from .regions import REGIONS, area_menu_options

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("theweatheruz")

cfg = load_config()
bot = Bot(cfg.bot_token)
dp = Dispatcher()
db = Database(cfg.db_path)
pending = {}
region_targets = {}
cron_lock = asyncio.Lock()
webhook_secret = None


def place_label(item):
    city_name = str(item.get("name") or "").strip()
    region_name = str(item.get("admin1") or "").strip()
    region_key = region_name.casefold().replace(" viloyati", "").strip()
    if city_name.casefold() == region_key:
        return f"{city_name} shahri"
    if region_name:
        return f"{city_name}, {region_name}"
    return city_name


def keyboard(results, user_id, request_chat_id, target_id, target_type):
    pending[(user_id, request_chat_id)] = {
        "results": results,
        "target_id": target_id,
        "target_type": target_type,
    }
    rows = []
    for i, item in enumerate(results):
        label = place_label(item)
        rows.append([
            InlineKeyboardButton(
                text=label[:60],
                callback_data=f"pick:{i}",
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_weather(chat_id, city, lat, lon):
    try:
        data = await get_weather(lat, lon)
        await bot.send_message(
            chat_id,
            format_weather(escape(city), data),
            parse_mode="HTML",
        )
        return True
    except Exception:
        log.exception("Weather fetch/send failed for chat_id=%s", chat_id)
        try:
            await bot.send_message(
                chat_id,
                "⚠️ Hozir ob-havo ma’lumotini olishda vaqtinchalik muammo bor. "
                "Birozdan keyin qayta urinib ko‘ring.",
            )
        except Exception:
            log.exception("Could not send weather error notice to chat_id=%s", chat_id)
        return False


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Assalomu alaykum! 🌦 TheWeatherUz\n\n"
        "🗺 Hududlar katalogi: /regions\n"
        "📍 GPS orqali joylashuv: /gps\n"
        "🗺 Xaritada hudud: /map • Koordinatalar: /coords\n"
        "🕒 24 soat + 7 kunlik prognoz: /forecast\n"
        "📆 14 kunlik prognoz: /forecast14\n"
        "📢 Kanal ulash: /addchannel @kanal\n"
        "(Bot kanal administratori bo‘lishi kerak.)\n\n"
        "Ob-havo xabarlari har 10 daqiqada yuboriladi."
    )


@dp.message(Command("gps"))
async def request_gps(message: Message):
    if message.chat.type == ChatType.PRIVATE:
        markup = ReplyKeyboardMarkup(
            keyboard=[[
                KeyboardButton(
                    text="📍 Joriy joylashuvimni yuborish",
                    request_location=True,
                )
            ]],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        return await message.answer(
            "GPS joylashuvingizni yuborish uchun tugmani bosing. "
            "Joylashuv faqat siz yuborganingizdan keyin olinadi.",
            reply_markup=markup,
        )

    if message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        member = await bot.get_chat_member(
            message.chat.id,
            message.from_user.id,
        )
        if member.status not in ("administrator", "creator"):
            return await message.answer(
                "Guruh joylashuvini faqat administrator belgilashi mumkin."
            )
        return await message.answer(
            "Telefoningizdagi 📎 → Location orqali joylashuvingizni "
            "guruhga yuboring. Faqat yuborganingizdan keyin saqlanadi."
        )

    await message.answer(
        "Kanal uchun GPS koordinatasini kanal administratorining "
        "bot bilan shaxsiy chatida belgilash kerak."
    )


@dp.message(F.location)
async def receive_gps(message: Message):
    if message.chat.type not in (
        ChatType.PRIVATE,
        ChatType.GROUP,
        ChatType.SUPERGROUP,
    ):
        return

    if message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        member = await bot.get_chat_member(
            message.chat.id,
            message.from_user.id,
        )
        if member.status not in ("administrator", "creator"):
            return await message.answer(
                "Guruh joylashuvini faqat administrator o‘zgartira oladi."
            )

    location = message.location
    city_name = "GPS joylashuvi"
    await db.save(
        message.chat.id,
        message.chat.type,
        message.chat.title or message.from_user.full_name,
        city_name,
        location.latitude,
        location.longitude,
        message.from_user.id,
    )
    await message.answer(
        "✅ GPS joylashuvi saqlandi. Ob-havo shu koordinata bo‘yicha "
        "hisoblanadi. Avtomatik xabarlar yoqildi.\n"
        f"Koordinatalar: {location.latitude:.5f}, {location.longitude:.5f}",
        reply_markup=ReplyKeyboardRemove(),
    )
    await send_weather(
        message.chat.id,
        city_name,
        location.latitude,
        location.longitude,
    )



def regions_keyboard():
    rows = []
    for index, region in enumerate(REGIONS):
        rows.append([InlineKeyboardButton(
            text=region["name"][:60],
            callback_data=f"region:{index}",
        )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def areas_keyboard(region_index):
    region = REGIONS[region_index]
    rows = []
    for kind, index, label in area_menu_options(region):
        if kind == "citydistricts":
            callback_data = f"citydistricts:{region_index}:{index}"
        else:
            callback_data = f"area:{region_index}:{index}"
        rows.append([InlineKeyboardButton(
            text=label[:60],
            callback_data=callback_data,
        )])
    rows.append([InlineKeyboardButton(text="⬅️ Hududlar ro‘yxati", callback_data="regions:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)



def city_districts_keyboard(region_index, city_index):
    region = REGIONS[region_index]
    city_name = region["cities"][city_index]
    districts = region.get("city_districts", {}).get(city_name, [])
    rows = [
        [InlineKeyboardButton(
            text=name[:60],
            callback_data=f"cityarea:{region_index}:{city_index}:{index}",
        )]
        for index, name in enumerate(districts)
    ]
    rows.append([InlineKeyboardButton(
        text="⬅️ Shahar va tumanlar",
        callback_data=f"region:{region_index}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.callback_query(F.data.startswith("citydistricts:"))
async def open_city_districts(callback: CallbackQuery):
    try:
        _, region_raw, city_raw = callback.data.split(":")
        region_index, city_index = int(region_raw), int(city_raw)
        region = REGIONS[region_index]
        city_name = region["cities"][city_index]
        districts = region.get("city_districts", {}).get(city_name)
        if not districts:
            raise ValueError("No city districts")
    except (ValueError, IndexError, KeyError):
        return await callback.answer("Shahar bo‘linmalari topilmadi.", show_alert=True)

    await callback.message.edit_text(
        f"📍 {city_name}\nIchki tumanni tanlang:",
        reply_markup=city_districts_keyboard(region_index, city_index),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("cityarea:"))
async def choose_city_district(callback: CallbackQuery):
    try:
        _, region_raw, city_raw, district_raw = callback.data.split(":")
        region_index, city_index, district_index = (
            int(region_raw), int(city_raw), int(district_raw)
        )
        region = REGIONS[region_index]
        city_name = region["cities"][city_index]
        district_name = region["city_districts"][city_name][district_index]
    except (ValueError, IndexError, KeyError):
        return await callback.answer("Hudud topilmadi. Qayta urinib ko‘ring.", show_alert=True)

    # Geokoder natijasida aynan ichki tuman ko‘rsatilgan bo‘lishi shart.
    query_name = district_name.replace(" tumani", "")
    try:
        matches = await search_cities(query_name)
    except Exception:
        log.exception("City district geocoding failed")
        matches = []

    exact = match_city_districts(matches, district_name, region["name"], city_name)

    if not exact:
        await callback.answer("Koordinata hali tasdiqlanmagan", show_alert=True)
        return await callback.message.answer(
            f"«{district_name}» nomi rasmiy katalogga qo‘shildi, ammo "
            f"«{region['name']}» ichida uning koordinatasi geokoder orqali "
            "mustaqil tasdiqlanmadi. Noto‘g‘ri prognoz yubormaslik uchun joy saqlanmadi."
        )

    item = exact[0]
    latitude, longitude = float(item["latitude"]), float(item["longitude"])
    title = f"{district_name}, {city_name}, {region['name']}"
    key = (callback.from_user.id, callback.message.chat.id)
    target_state = region_targets.pop(key, {
        "target_id": callback.message.chat.id,
        "target_type": callback.message.chat.type,
        "title": callback.message.chat.title or callback.from_user.full_name,
    })
    target_id = target_state["target_id"]
    await db.save(
        target_id, target_state["target_type"], target_state["title"],
        title, latitude, longitude, callback.from_user.id,
    )
    await callback.answer("Ichki tuman saqlandi")
    delivered = await send_weather(target_id, title, latitude, longitude)
    confirmation = (
        f"✅ {title} saqlandi. Ob-havo ma’lumoti yuborildi."
        if delivered else
        f"✅ {title} saqlandi, lekin hozir prognoz olinmadi. Keyinroq urinib ko‘ring."
    )
    await callback.message.answer(confirmation)


@dp.message(Command("regions"))
async def regions_command(message: Message):
    if message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        member = await bot.get_chat_member(message.chat.id, message.from_user.id)
        if member.status not in ("administrator", "creator"):
            return await message.answer("Guruh hududini faqat administrator tanlay oladi.")
    region_targets[(message.from_user.id, message.chat.id)] = {
        "target_id": message.chat.id,
        "target_type": message.chat.type,
        "title": message.chat.title or message.from_user.full_name,
    }
    await message.answer(
        "🇺🇿 O‘zbekiston hududlaridan birini tanlang:",
        reply_markup=regions_keyboard(),
    )


@dp.callback_query(F.data == "regions:back")
async def regions_back(callback: CallbackQuery):
    await callback.message.edit_text(
        "🇺🇿 O‘zbekiston hududlaridan birini tanlang:",
        reply_markup=regions_keyboard(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("region:"))
async def choose_region(callback: CallbackQuery):
    try:
        index = int(callback.data.split(":")[1])
        region = REGIONS[index]
    except (ValueError, IndexError):
        return await callback.answer("Hudud topilmadi. Qayta urinib ko‘ring.", show_alert=True)
    key = (callback.from_user.id, callback.message.chat.id)
    if key not in region_targets:
        region_targets[key] = {
            "target_id": callback.message.chat.id,
            "target_type": callback.message.chat.type,
            "title": callback.message.chat.title or callback.from_user.full_name,
        }
    await callback.message.edit_text(
        f"📍 {region['name']}\nTuman yoki shaharni tanlang:",
        reply_markup=areas_keyboard(index),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("area:"))
async def choose_area(callback: CallbackQuery):
    try:
        _, region_raw, area_raw = callback.data.split(":")
        region_index, area_index = int(region_raw), int(area_raw)
        region = REGIONS[region_index]
        areas = region["cities"] + region["districts"]
        area_name = areas[area_index]
    except (ValueError, IndexError):
        return await callback.answer("Hudud topilmadi. Qayta urinib ko‘ring.", show_alert=True)

    # Hozircha katalog tanlovi va koordinata aniqlash alohida:
    # geokoder ota-viloyatga mos kelmagan natijani hech qachon qabul qilmaymiz.
    query_name = area_name.replace(" shahri", "").replace(" tumani", "")
    try:
        matches = await search_cities(query_name)
    except Exception:
        log.exception("Administrative area geocoding failed")
        matches = []

    exact = match_region_areas(matches, area_name, region["name"])
    if not exact:
        await callback.answer("Koordinata hali tasdiqlanmagan", show_alert=True)
        return await callback.message.answer(
            f"«{area_name}» katalogda bor, ammo uning koordinatasi "
            f"«{region['name']}» bo‘yicha ishonchli tasdiqlanmadi. "
            "Noto‘g‘ri prognoz yubormaslik uchun joy saqlanmadi."
        )

    item = exact[0]
    latitude, longitude = float(item["latitude"]), float(item["longitude"])
    title = f"{area_name}, {region['name']}"
    key = (callback.from_user.id, callback.message.chat.id)
    target_state = region_targets.pop(key, {
        "target_id": callback.message.chat.id,
        "target_type": callback.message.chat.type,
        "title": callback.message.chat.title or callback.from_user.full_name,
    })
    target_id = target_state["target_id"]
    await db.save(
        target_id,
        target_state["target_type"],
        target_state["title"],
        title,
        latitude,
        longitude,
        callback.from_user.id,
    )
    await callback.answer("Hudud saqlandi")
    delivered = await send_weather(target_id, title, latitude, longitude)
    confirmation = (
        f"✅ {title} saqlandi. Ob-havo ma’lumoti yuborildi."
        if delivered else
        f"✅ {title} saqlandi, lekin hozir prognoz olinmadi. Keyinroq urinib ko‘ring."
    )
    await callback.message.answer(confirmation)




async def send_forecast(message: Message, days: int):
    destination = await db.get(message.chat.id)
    if not destination:
        return await message.answer(
            "Avval hudud tanlang: /regions"
        )
    try:
        data = await get_weather(destination["lat"], destination["lon"])
        forecast_text = format_forecast(escape(destination["city"]), data, days)
        # Telegram limits a message to 4096 characters. Split only at line
        # boundaries so HTML tags and individual forecast rows stay intact.
        chunks = []
        current_chunk = ""
        for line in forecast_text.splitlines(keepends=True):
            if current_chunk and len(current_chunk) + len(line) > 3800:
                chunks.append(current_chunk.rstrip())
                current_chunk = ""
            current_chunk += line
        if current_chunk:
            chunks.append(current_chunk.rstrip())
        for chunk in chunks:
            await message.answer(chunk, parse_mode="HTML")
    except Exception:
        log.exception("Forecast request failed for chat_id=%s", message.chat.id)
        await message.answer(
            "Prognozni olishda vaqtinchalik muammo yuz berdi. Keyinroq urinib ko‘ring."
        )




@dp.message(Command("map"))
async def show_map(message: Message):
    destination = await db.get(message.chat.id)
    if not destination:
        return await message.answer(
            "Avval hududni tanlang: /regions yoki GPS yuboring."
        )
    await message.answer(
        f"🗺 <b>{escape(destination['city'])}</b>\n"
        f"Koordinatalar: {destination['lat']:.5f}, {destination['lon']:.5f}",
        parse_mode="HTML",
    )
    # Never push a Telegram location pin automatically. Keep map access
    # as an explicit link that appears only after the user sends /map.
    map_url = (
        "https://www.google.com/maps?q="
        f"{destination['lat']:.6f},{destination['lon']:.6f}"
    )
    log.info(
        "Map link requested: chat_id=%s message_id=%s",
        message.chat.id,
        message.message_id,
    )
    await message.answer(f"🧭 Xaritani ochish: {map_url}")


@dp.message(Command("coords"))
async def show_coordinates(message: Message):
    destination = await db.get(message.chat.id)
    if not destination:
        return await message.answer(
            "Avval hududni tanlang: /regions yoki GPS yuboring."
        )
    await message.answer(
        f"📍 {destination['city']}\n"
        f"Latitude: {destination['lat']:.6f}\n"
        f"Longitude: {destination['lon']:.6f}"
    )

@dp.message(Command("forecast"))
async def forecast(message: Message):
    await send_forecast(message, 7)


@dp.message(Command("forecast14"))
async def forecast14(message: Message):
    await send_forecast(message, 14)

@dp.message(Command("addchannel"))
async def addchannel(message: Message):
    if message.chat.type != ChatType.PRIVATE:
        return await message.answer(
            "Bu buyruqni bot bilan shaxsiy chatda yuboring."
        )

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].startswith("@"):
        return await message.answer(
            "Foydalanish: /addchannel @kanal"
        )

    try:
        channel = await bot.get_chat(parts[1])
        me = await bot.me()
        bot_member = await bot.get_chat_member(channel.id, me.id)
        if bot_member.status != "administrator":
            return await message.answer(
                "Avval botni kanalga administrator qiling."
            )

        owner = await bot.get_chat_member(channel.id, message.from_user.id)
        if owner.status not in ("administrator", "creator"):
            return await message.answer(
                "Siz kanal administratori bo‘lishingiz kerak."
            )

        region_targets[(message.from_user.id, message.chat.id)] = {
            "target_id": channel.id,
            "target_type": "channel",
            "title": channel.title,
        }
        await message.answer(
            f"«{channel.title}» kanali uchun avval viloyatni, "
            "keyin shahar yoki tumanni tanlang:",
            reply_markup=regions_keyboard(),
        )
    except Exception:
        log.exception("Channel setup error")
        await message.answer(
            "Kanal tekshirilmadi. Username va bot admin huquqini tekshiring."
        )


@dp.callback_query(F.data.startswith("pick:"))
async def pick(callback: CallbackQuery):
    state = pending.get(
        (callback.from_user.id, callback.message.chat.id)
    )
    if not state:
        return await callback.answer(
            "Tanlov eskirgan. Shaharni qayta qidiring.",
            show_alert=True,
        )

    try:
        item = state["results"][int(callback.data.split(":")[1])]
        name = place_label(item)
        target = state["target_id"]
        latitude = float(item["latitude"])
        longitude = float(item["longitude"])

        await db.save(
            target,
            state["target_type"],
            name,
            name,
            latitude,
            longitude,
            callback.from_user.id,
        )
        pending.pop(
            (callback.from_user.id, callback.message.chat.id),
            None,
        )
        await callback.answer("Shahar saqlandi")
        delivered = await send_weather(target, name, latitude, longitude)
        if delivered:
            confirmation = (
                f"✅ {name} saqlandi. Ob-havo ma’lumoti yuborildi. "
                "Avtomatik xabarlar yoqilgan."
            )
        else:
            confirmation = (
                f"✅ {name} saqlandi. Lekin hozir ob-havo ma’lumotini olish "
                "imkoni bo‘lmadi. Birozdan keyin qayta urinib ko‘ring. "
                "Avtomatik xabarlar yoqilgan."
            )
        await callback.message.edit_text(confirmation)
    except Exception:
        log.exception("City selection error")
        await callback.answer(
            "Xatolik. Qayta urinib ko‘ring.",
            show_alert=True,
        )


async def can_manage_destination(message: Message) -> bool:
    if message.chat.type == ChatType.PRIVATE:
        return True
    if message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        if not message.from_user:
            return False
        member = await bot.get_chat_member(
            message.chat.id,
            message.from_user.id,
        )
        return member.status in ("administrator", "creator")
    # Kanal sozlamalari hozircha shaxsiy boshqaruv oqimida amalga oshiriladi.
    return False


@dp.message(Command("pause"))
async def pause(message: Message):
    if not await can_manage_destination(message):
        return await message.answer(
            "Avtomatik xabarlarni faqat shaxsiy chat egasi yoki "
            "guruh administratori boshqara oladi."
        )
    await db.active(message.chat.id, False)
    await message.answer("⏸ Avtomatik xabarlar to‘xtatildi.")


@dp.message(Command("resume"))
async def resume(message: Message):
    if not await can_manage_destination(message):
        return await message.answer(
            "Avtomatik xabarlarni faqat shaxsiy chat egasi yoki "
            "guruh administratori boshqara oladi."
        )
    await db.active(message.chat.id, True)
    await message.answer("▶️ Avtomatik xabarlar yoqildi.")


async def set_channel_active(message: Message, active: bool):
    if message.chat.type != ChatType.PRIVATE:
        return await message.answer(
            "Kanal xabarlarini boshqarish uchun bot bilan shaxsiy chatdan foydalaning."
        )
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].startswith("@"):
        action = "/resumechannel" if active else "/pausechannel"
        return await message.answer(f"Foydalanish: {action} @kanal")
    try:
        channel = await bot.get_chat(parts[1])
        me = await bot.me()
        bot_member = await bot.get_chat_member(channel.id, me.id)
        if bot_member.status != "administrator":
            return await message.answer("Bot kanal administratori bo‘lishi kerak.")
        owner = await bot.get_chat_member(channel.id, message.from_user.id)
        if owner.status not in ("administrator", "creator"):
            return await message.answer("Bu amalni faqat kanal administratori bajarishi mumkin.")
        await db.active(channel.id, active)
        state = "yoqildi" if active else "to‘xtatildi"
        await message.answer(f"«{channel.title}» kanalida avtomatik xabarlar {state}.")
    except Exception:
        log.exception("Channel schedule update failed")
        await message.answer("Kanalni tekshirib bo‘lmadi. Username va admin huquqlarini tekshiring.")


@dp.message(Command("pausechannel"))
async def pause_channel(message: Message):
    await set_channel_active(message, False)


@dp.message(Command("resumechannel"))
async def resume_channel(message: Message):
    await set_channel_active(message, True)


@dp.message(Command("destinations"))
async def destinations(message: Message):
    if message.chat.type != ChatType.PRIVATE:
        return

    rows = await db.list()
    if not rows:
        return await message.answer("Ulangan manzillar yo‘q.")

    lines = [
        f"• {row['title']} — {row['city']} "
        f"({'faol' if row['active'] else 'to‘xtatilgan'})"
        for row in rows
    ]
    await message.answer("Ulangan manzillar:\n" + "\n".join(lines))


async def health(_request):
    return web.json_response(
        {"status": "ok", "service": "TheWeatherUz"}
    )


async def telegram_webhook(request):
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not verify_webhook_secret(supplied, webhook_secret):
        return web.Response(status=403, text="Forbidden")

    try:
        payload = await request.json()
        update = Update.model_validate(payload, context={"bot": bot})
    except (json.JSONDecodeError, ValueError):
        return web.Response(status=400, text="Invalid update")

    # Telegram may retry the same webhook update. Claim its update_id
    # atomically before dispatch so a GPS/message handler cannot run twice.
    claimed = await db.claim_update(update.update_id)
    if not claimed:
        log.info("Duplicate Telegram update ignored: update_id=%s", update.update_id)
        return web.Response(text="OK")

    try:
        await dp.feed_update(bot, update)
    except Exception:
        # Let Telegram retry if dispatch failed before completing.
        await db.release_update(update.update_id)
        raise
    return web.Response(text="OK")


async def cron(request):
    expected = os.getenv("CRON_SECRET", "").strip()
    supplied = request.headers.get("X-Cron-Secret", "")
    if not expected:
        return web.json_response(
            {"status": "error", "message": "CRON_SECRET is not configured"},
            status=503,
        )
    if not hmac.compare_digest(supplied, expected):
        return web.json_response(
            {"status": "error", "message": "Unauthorized"},
            status=401,
        )

    if cron_lock.locked():
        return web.json_response(
            {"status": "busy", "message": "Previous run is still active"},
            status=409,
        )

    sent = 0
    failed = 0
    async with cron_lock:
        for row in await db.list(only_active=True):
            try:
                delivered = await send_weather(
                    row["chat_id"],
                    row["city"],
                    row["lat"],
                    row["lon"],
                )
                if delivered:
                    sent += 1
                else:
                    failed += 1
            except Exception:
                failed += 1
                log.exception("Cron send failed: %s", row["chat_id"])

    log.info("Cron completed: sent=%s failed=%s", sent, failed)
    return web.json_response(
        {"status": "ok", "sent": sent, "failed": failed}
    )


async def main():
    global webhook_secret

    await db.init()

    external_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    webhook_mode = bool(external_url)
    app = web.Application()
    app.router.add_get("/health", health)
    app.router.add_post("/cron", cron)

    if webhook_mode:
        webhook_path, webhook_secret = webhook_credentials(cfg.bot_token)
        app.router.add_post(webhook_path, telegram_webhook)
        log.info("Telegram webhook endpoint configured")
    else:
        webhook_path = None
        webhook_secret = None
        log.warning(
            "RENDER_EXTERNAL_URL is missing; using polling mode. "
            "Set this variable on Render to avoid deployment polling conflicts."
        )

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(
        runner,
        "0.0.0.0",
        int(os.getenv("PORT", "10000")),
    )
    await site.start()

    log.info(
        "TheWeatherUz started; HTTP health and protected cron endpoints ready"
    )
    try:
        if webhook_mode:
            await bot.set_webhook(
                url=f"{external_url}{webhook_path}",
                secret_token=webhook_secret,
                allowed_updates=dp.resolve_used_update_types(),
            )
            log.info("Telegram webhook registered; polling disabled")
            await asyncio.Event().wait()
        else:
            await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
