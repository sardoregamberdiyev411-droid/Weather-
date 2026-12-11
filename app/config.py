import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
@dataclass(frozen=True)
class Config:
    bot_token: str
    db_path: str
    interval: int
def load_config():
    token=os.getenv('BOT_TOKEN','').strip()
    if not token or token=='PASTE_TELEGRAM_BOT_TOKEN_HERE': raise RuntimeError('BOT_TOKEN .env faylida sozlanmagan')
    interval=int(os.getenv('UPDATE_INTERVAL_MINUTES','10'))
    if interval<1: raise RuntimeError('Interval kamida 1 bo‘lishi kerak')
    return Config(token,os.getenv('DB_PATH','data/weather.db'),interval)
