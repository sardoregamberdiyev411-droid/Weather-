import asyncio,logging,os
from aiogram import Bot,Dispatcher,F
from aiogram.enums import ChatType
from aiogram.filters import Command,CommandStart
from aiogram.types import Message,CallbackQuery,InlineKeyboardMarkup,InlineKeyboardButton
from aiohttp import web
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from .config import load_config
from .database import Database
from .weather import search_cities,get_weather,format_weather
logging.basicConfig(level=logging.INFO); log=logging.getLogger('theweatheruz')
cfg=load_config(); bot=Bot(cfg.bot_token); dp=Dispatcher(); db=Database(cfg.db_path); pending={}
def keyboard(results,user_id,request_chat_id,target_id,target_type):
    pending[(user_id,request_chat_id)]={'results':results,'target_id':target_id,'target_type':target_type}
    rows=[]
    for i,v in enumerate(results):
        label=', '.join(str(x) for x in [v.get('name'),v.get('admin1'),v.get('country')] if x)
        rows.append([InlineKeyboardButton(text=label[:60],callback_data=f'pick:{i}')])
    return InlineKeyboardMarkup(inline_keyboard=rows)
async def send_weather(chat_id,city,lat,lon): await bot.send_message(chat_id,format_weather(city,await get_weather(lat,lon)),parse_mode='HTML')
@dp.message(CommandStart())
async def start(m:Message): await m.answer('Assalomu alaykum! 🌦 TheWeatherUz\\nShahar tanlash: /city Toshkent\\nKanal ulash: /addchannel @kanal (bot kanal administratori bo‘lishi kerak). Ob-havo har 10 daqiqada yuboriladi.')
@dp.message(Command('city'))
async def city(m:Message):
    q=(m.text or '').partition(' ')[2].strip()
    if not q: return await m.answer('Shahar nomini yozing: /city Toshkent')
    if m.chat.type in (ChatType.GROUP,ChatType.SUPERGROUP):
        member=await bot.get_chat_member(m.chat.id,m.from_user.id)
        if member.status not in ('administrator','creator'): return await m.answer('Guruh shahrini faqat administrator o‘zgartira oladi.')
    try: results=await search_cities(q)
    except Exception: log.exception('Geocoding error'); return await m.answer('Shahar qidirishda xatolik. Keyinroq urinib ko‘ring.')
    if not results: return await m.answer('Shahar topilmadi.')
    await m.answer('Shaharni tanlang:',reply_markup=keyboard(results,m.from_user.id,m.chat.id,m.chat.id,m.chat.type))
@dp.message(Command('addchannel'))
async def addchannel(m:Message):
    if m.chat.type!=ChatType.PRIVATE: return await m.answer('Bu buyruqni bot bilan shaxsiy chatda yuboring.')
    username=(m.text or '').partition(' ')[2].strip()
    if not username.startswith('@'): return await m.answer('Masalan: /addchannel @my_channel')
    try:
        ch=await bot.get_chat(username); me=await bot.me(); bm=await bot.get_chat_member(ch.id,me.id)
        if bm.status!='administrator': return await m.answer('Avval botni kanalga administrator qiling.')
        owner=await bot.get_chat_member(ch.id,m.from_user.id)
        if owner.status not in ('administrator','creator'): return await m.answer('Siz kanal administratori bo‘lishingiz kerak.')
        results=await search_cities(ch.title)
        if not results: results=await search_cities('Toshkent')
        await m.answer(f'«{ch.title}» uchun shaharni tanlang:',reply_markup=keyboard(results,m.from_user.id,m.chat.id,ch.id,'channel'))
    except Exception: log.exception('Channel setup error'); await m.answer('Kanal tekshirilmadi. Username va bot admin huquqini tekshiring.')
@dp.callback_query(F.data.startswith('pick:'))
async def pick(c:CallbackQuery):
    state=pending.get((c.from_user.id,c.message.chat.id))
    if not state: return await c.answer('Tanlov eskirgan. Shaharni qayta qidiring.',show_alert=True)
    try:
        item=state['results'][int(c.data.split(':')[1])]; name=', '.join(str(x) for x in [item.get('name'),item.get('admin1'),item.get('country')] if x)
        target=state['target_id']; lat=float(item['latitude']); lon=float(item['longitude'])
        await db.save(target,state['target_type'],name,name,lat,lon,c.from_user.id); pending.pop((c.from_user.id,c.message.chat.id),None)
        await c.answer('Shahar saqlandi'); await c.message.edit_text(f'✅ {name} tanlandi. Avtomatik xabarlar yoqildi.')
        await send_weather(target,name,lat,lon)
    except Exception: log.exception('City selection error'); await c.answer('Xatolik. Qayta urinib ko‘ring.',show_alert=True)
@dp.message(Command('pause'))
async def pause(m:Message): await db.active(m.chat.id,False); await m.answer('⏸ Avtomatik xabarlar to‘xtatildi.')
@dp.message(Command('resume'))
async def resume(m:Message): await db.active(m.chat.id,True); await m.answer('▶️ Avtomatik xabarlar yoqildi.')
@dp.message(Command('destinations'))
async def destinations(m:Message):
    if m.chat.type!=ChatType.PRIVATE: return
    rows=await db.list()
    if not rows: return await m.answer('Ulangan manzillar yo‘q.')
    await m.answer('Ulangan manzillar:\\n'+'\\n'.join(f"• {x['title']} — {x['city']} ({'faol' if x['active'] else 'to‘xtatilgan'})" for x in rows))
async def scheduled():
    for row in await db.list(True):
        try: await send_weather(row['chat_id'],row['city'],row['lat'],row['lon']); await asyncio.sleep(.05)
        except Exception: log.exception('Send failed: %s',row['chat_id'])
async def health(_request): return web.Response(text='TheWeatherUz is running',status=200)
async def main():
    await db.init()
    app=web.Application()
    app.router.add_get('/health',health)
    runner=web.AppRunner(app); await runner.setup()
    site=web.TCPSite(runner,'0.0.0.0',int(os.getenv('PORT','10000')))
    await site.start()
    scheduler=AsyncIOScheduler(); scheduler.add_job(scheduled,'interval',minutes=cfg.interval,id='weather',max_instances=1,coalesce=True); scheduler.start()
    log.info('TheWeatherUz started; interval=%s; HTTP health endpoint ready',cfg.interval)
    try: await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False); await runner.cleanup(); await bot.session.close()
if __name__=='__main__': asyncio.run(main())
