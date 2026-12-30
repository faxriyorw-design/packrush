import asyncio
import hashlib
import hmac
import os
import random
import re
import time
from contextlib import asynccontextmanager
from html import escape as html_escape

import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher, F, types
from aiogram.exceptions import TelegramRetryAfter
from aiogram.filters import CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    PreCheckoutQuery,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiogram.utils.web_app import safe_parse_webapp_init_data
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://packrush.onrender.com/app")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")
MAIN_CHANNEL_ID = os.getenv("MAIN_CHANNEL_ID", "").strip()  # /post_ref_top uchun: @kanal yoki -100...
CARD_NUMBER = os.getenv("CARD_NUMBER", "9860 1201 6367 0934")
CARD_OWNER = os.getenv("CARD_OWNER", "FAXRIYOR O'RMONOV")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db_pool: asyncpg.Pool | None = None

IMG_BASE = "https://raw.githubusercontent.com/faxriyorw-design/packrush/main/assets/players"

ALL_PLAYERS = [
    # c01: European Clubs Selection (500 token keys)
    {"id": "p1", "name": "K. Kvaratskhelia", "ovr": 84, "pos": "LWF", "rarity": "Highlight", "value": 1100, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_3_105874970506960_l.png"},
    {"id": "p2", "name": "Goncalo Inacio", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 850, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_105874970516724_l.png"},
    {"id": "p3", "name": "Ramy Bensebaini", "ovr": 82, "pos": "CB", "rarity": "Highlight", "value": 650, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_105874970486932_l.png"},
    {"id": "p4", "name": "Ueda Ayase", "ovr": 82, "pos": "CF", "rarity": "Highlight", "value": 550, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_6_105874970511219_l.png"},
    {"id": "p5", "name": "Malik Tillman", "ovr": 82, "pos": "AMF", "rarity": "Highlight", "value": 450, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_105874970513108_l.png"},
    {"id": "p6", "name": "Can Uzun", "ovr": 82, "pos": "AMF", "rarity": "Highlight", "value": 420, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_105874970548180_l.png"},
    {"id": "p7", "name": "Marc ter Stegen", "ovr": 82, "pos": "GK", "rarity": "Highlight", "value": 700, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_105874970439912_l.png"},
    {"id": "p8", "name": "Lamine Camara", "ovr": 82, "pos": "CMF", "rarity": "Highlight", "value": 380, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105874970539507_l.png"},
    {"id": "p9", "name": "Rafa Silva", "ovr": 82, "pos": "RMF", "rarity": "Highlight", "value": 350, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105874970438631_l.png"},
    {"id": "p10", "name": "Timothy Weah", "ovr": 81, "pos": "RB", "rarity": "Highlight", "value": 300, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105874970496075_l.png"},
    {"id": "p11", "name": "Joaquin Seys", "ovr": 81, "pos": "LB", "rarity": "Highlight", "value": 250, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_105874970541278_l.png"},

    # c02: FC Barcelona Selection (600 token keys)
    {"id": "p12", "name": "Lamine Yamal", "ovr": 85, "pos": "RWF", "rarity": "Highlight", "value": 1350, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_105891613538626_l.png"},
    {"id": "p13", "name": "Rodrigo", "ovr": 84, "pos": "DMF", "rarity": "Highlight", "value": 1050, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_105891613487327_l.png"},
    {"id": "p14", "name": "Anthony Gordon", "ovr": 84, "pos": "LWF", "rarity": "Highlight", "value": 950, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_106802683434011_l.png"},
    {"id": "p15", "name": "Pedri", "ovr": 84, "pos": "CMF", "rarity": "Highlight", "value": 900, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_6_105891613509669_l.png"},
    {"id": "p16", "name": "Pau Cubarsi", "ovr": 84, "pos": "CB", "rarity": "Highlight", "value": 800, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_105891613542208_l.png"},
    {"id": "p17", "name": "Raphinha", "ovr": 84, "pos": "CF", "rarity": "Highlight", "value": 750, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_105891613487156_l.png"},
    {"id": "p18", "name": "Joan Garcia", "ovr": 83, "pos": "GK", "rarity": "Highlight", "value": 550, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_105891613517550_l.png"},
    {"id": "p19", "name": "Jules Kounde", "ovr": 82, "pos": "RB", "rarity": "Highlight", "value": 480, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105891613487296_l.png"},
    {"id": "p20", "name": "Dani Olmo", "ovr": 82, "pos": "AMF", "rarity": "Highlight", "value": 420, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105891613487414_l.png"},
    {"id": "p21", "name": "Eric Garcia", "ovr": 82, "pos": "CB", "rarity": "Highlight", "value": 360, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105891613502849_l.png"},
    {"id": "p22", "name": "Xavi Espart", "ovr": 80, "pos": "LB", "rarity": "Highlight", "value": 300, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_105891613556231_l.png"},

    # c03: Arsenal FC Selection (600 token keys)
    {"id": "p23", "name": "Bukayo Saka", "ovr": 84, "pos": "RWF", "rarity": "Highlight", "value": 1300, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_3_106802415006264_l.png"},
    {"id": "p24", "name": "Martin Odegaard", "ovr": 84, "pos": "AMF", "rarity": "Highlight", "value": 1100, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_105891345044460_l.png"},
    {"id": "p25", "name": "Declan Rice", "ovr": 84, "pos": "CMF", "rarity": "Highlight", "value": 1000, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_105891345050015_l.png"},
    {"id": "p26", "name": "Kai Havertz", "ovr": 84, "pos": "CF", "rarity": "Highlight", "value": 850, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_6_105891345055562_l.png"},
    {"id": "p27", "name": "Jurrien Timber", "ovr": 84, "pos": "RB", "rarity": "Highlight", "value": 750, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_105891345073211_l.png"},
    {"id": "p28", "name": "Riccardo Calafiori", "ovr": 84, "pos": "LB", "rarity": "Highlight", "value": 680, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_105891345074734_l.png"},
    {"id": "p29", "name": "Bruno Guimaraes", "ovr": 83, "pos": "CMF", "rarity": "Highlight", "value": 540, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_105891345058105_l.png"},
    {"id": "p30", "name": "Gabriel Magalhaes", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 480, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105891345052263_l.png"},
    {"id": "p31", "name": "David Raya", "ovr": 83, "pos": "GK", "rarity": "Highlight", "value": 420, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105891345042576_l.png"},
    {"id": "p32", "name": "Ezri Konsa", "ovr": 82, "pos": "CB", "rarity": "Highlight", "value": 360, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105891345051850_l.png"},
    {"id": "p33", "name": "Christos Tzolis", "ovr": 81, "pos": "LWF", "rarity": "Highlight", "value": 300, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_105891345079046_l.png"},

    # c04: AFC Champions League (500 token keys)
    {"id": "p34", "name": "Riyad Mahrez", "ovr": 84, "pos": "RWF", "rarity": "Highlight", "value": 1050, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_6_106771293270235_l.png"},
    {"id": "p35", "name": "Darwin Nunez", "ovr": 83, "pos": "CF", "rarity": "Highlight", "value": 850, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_3_106771293204765_l.png"},
    {"id": "p36", "name": "Inigo Martinez", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 720, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_106771293316203_l.png"},
    {"id": "p37", "name": "Eliano Reijnders", "ovr": 83, "pos": "LB", "rarity": "Highlight", "value": 600, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_105833916663989_l.png"},
    {"id": "p38", "name": "Nawata Gaku", "ovr": 82, "pos": "AMF", "rarity": "Highlight", "value": 480, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_105833916575978_l.png"},
    {"id": "p39", "name": "Bergson", "ovr": 82, "pos": "CF", "rarity": "Highlight", "value": 450, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_106771293203810_l.png"},
    {"id": "p40", "name": "Peter Zulj", "ovr": 80, "pos": "CMF", "rarity": "Highlight", "value": 380, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_105833916653820_l.png"},
    {"id": "p41", "name": "Krzysztof Piatek", "ovr": 80, "pos": "CF", "rarity": "Highlight", "value": 350, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105833916656428_l.png"},
    {"id": "p42", "name": "Osako Keisuke", "ovr": 79, "pos": "GK", "rarity": "Highlight", "value": 320, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105833916652530_l.png"},
    {"id": "p43", "name": "Jonathan Khemdee", "ovr": 77, "pos": "CB", "rarity": "Highlight", "value": 280, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105833916674592_l.png"},
    {"id": "p44", "name": "Sandesh Jhingan", "ovr": 77, "pos": "CB", "rarity": "Highlight", "value": 260, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_105833916678346_l.png"},
    {"id": "p45", "name": "Patiwat Khammai", "ovr": 76, "pos": "GK", "rarity": "Highlight", "value": 240, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_14_105833916656238_l.png"},

    # c05: National Teams Selection (550 token keys)
    {"id": "p46", "name": "Rodrigo", "ovr": 85, "pos": "DMF", "rarity": "Highlight", "value": 1200, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_3_105874165182687_l.png"},
    {"id": "p47", "name": "Jonathan Tah", "ovr": 84, "pos": "CB", "rarity": "Highlight", "value": 950, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_105874165184248_l.png"},
    {"id": "p48", "name": "Dayot Upamecano", "ovr": 84, "pos": "CB", "rarity": "Highlight", "value": 850, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_105874165188527_l.png"},
    {"id": "p49", "name": "Diogo Costa", "ovr": 83, "pos": "GK", "rarity": "Highlight", "value": 650, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_6_105874165198910_l.png"},
    {"id": "p50", "name": "Djed Spence", "ovr": 82, "pos": "LB", "rarity": "Highlight", "value": 520, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_105874165198697_l.png"},
    {"id": "p51", "name": "Ismael Saibari", "ovr": 82, "pos": "CF", "rarity": "Highlight", "value": 460, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_105874165213340_l.png"},
    {"id": "p52", "name": "Christian Eriksen", "ovr": 81, "pos": "CMF", "rarity": "Highlight", "value": 420, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_105874165112743_l.png"},
    {"id": "p53", "name": "Lucas Paqueta", "ovr": 81, "pos": "AMF", "rarity": "Highlight", "value": 380, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105874165183676_l.png"},
    {"id": "p54", "name": "Mateo Retegui", "ovr": 81, "pos": "CF", "rarity": "Highlight", "value": 350, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105874165191683_l.png"},
    {"id": "p55", "name": "Julian Ryerson", "ovr": 81, "pos": "RB", "rarity": "Highlight", "value": 320, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105874165214108_l.png"},
    {"id": "p56", "name": "Ruben Vargas", "ovr": 80, "pos": "LMF", "rarity": "Highlight", "value": 280, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_105874165191335_l.png"},

  # c06: World Player of the Year 2026 (1000 token keys)
    {"id": "p57", "name": "Harry Kane", "ovr": 88, "pos": "SS", "rarity": "Big Time", "value": 2800, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_88046024308919_l.png"},
    {"id": "p58", "name": "Lamine Yamal", "ovr": 88, "pos": "RWF", "rarity": "Big Time", "value": 2800, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_4_88047366601026_l.png"},
    {"id": "p59", "name": "Kylian Mbappe", "ovr": 87, "pos": "CF", "rarity": "Big Time", "value": 2200, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_5_88047366549630_l.png"},
    {"id": "p60", "name": "Erling Haaland", "ovr": 86, "pos": "CF", "rarity": "Highlight", "value": 1600, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_6_105879802349991_l.png"},
    {"id": "p61", "name": "Rodrigo", "ovr": 84, "pos": "DMF", "rarity": "Highlight", "value": 900, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_7_105879802327263_l.png"},
    {"id": "p62", "name": "Michael Olise", "ovr": 84, "pos": "RMF", "rarity": "Highlight", "value": 850, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_105879802345817_l.png"},
    {"id": "p63", "name": "Lionel Messi", "ovr": 84, "pos": "SS", "rarity": "Highlight", "value": 1150, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_9_105879802223959_l.png"},
    {"id": "p64", "name": "Ousmane Dembele", "ovr": 84, "pos": "CF", "rarity": "Highlight", "value": 750, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_105879802327074_l.png"},
    {"id": "p65", "name": "K. Kvaratskhelia", "ovr": 84, "pos": "LWF", "rarity": "Highlight", "value": 680, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_105879802345168_l.png"},
    {"id": "p66", "name": "Fabian Ruiz", "ovr": 83, "pos": "CMF", "rarity": "Highlight", "value": 580, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_105879802324687_l.png"},

    # c07: Top CB Big Time (900 token keys)
    {"id": "p68", "name": "Marcel Desailly", "ovr": 87, "pos": "CB", "rarity": "Big Time", "value": 2700, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_89138288270047_l.png"},
    {"id": "p69", "name": "Fabio Cannavaro", "ovr": 87, "pos": "CB", "rarity": "Big Time", "value": 2650, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_4_89063126342373_l.png"},
    {"id": "p70", "name": "Alessandro Nesta", "ovr": 86, "pos": "CB", "rarity": "Big Time", "value": 2500, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_16_89131308851115_l.png"},
    {"id": "p71", "name": "Gabriel Magalhaes", "ovr": 86, "pos": "CB", "rarity": "Big Time", "value": 2400, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_5_89138019807847_l.png"},
    {"id": "p72", "name": "Virgil van Dijk", "ovr": 86, "pos": "CB", "rarity": "Big Time", "value": 2300, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_6_89135066951464_l.png"},
    {"id": "p73", "name": "Paolo Maldini", "ovr": 85, "pos": "CB", "rarity": "Big Time", "value": 2100, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_7_89067421306306_l.png"},
    {"id": "p74", "name": "Chris Smalling", "ovr": 85, "pos": "CB", "rarity": "Big Time", "value": 1850, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_8_89131845721409_l.png"},
    {"id": "p75", "name": "Josko Gvardiol", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 760, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_89068495045728_l.png"},
    {"id": "p76", "name": "Stefan de Vrij", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 700, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_89132382592939_l.png"},
    {"id": "p77", "name": "Fikayo Tomori", "ovr": 83, "pos": "CB", "rarity": "Highlight", "value": 640, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_89131308923305_l.png"},
# c08: Epic Strikers (CF) Pack (1200 token keys)
    {"id": "p78", "name": "Ruud Gullit", "ovr": 89, "pos": "CF", "rarity": "Epic", "value": 3400, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_88041460993514_l.png"},
    {"id": "p79", "name": "Pele", "ovr": 88, "pos": "CF", "rarity": "Epic", "value": 3200, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_4_88037702764935_l.png"},
    {"id": "p80", "name": "Johan Cruyff", "ovr": 88, "pos": "CF", "rarity": "Epic", "value": 3000, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_5_88039581945323_l.png"},
    {"id": "p81", "name": "Luis Suarez", "ovr": 88, "pos": "CF", "rarity": "Epic", "value": 2800, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_6_88044145248321_l.png"},
    {"id": "p82", "name": "Andriy Shevchenko", "ovr": 88, "pos": "CF", "rarity": "Epic", "value": 2600, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_7_88045755964138_l.png"},
    {"id": "p83", "name": "Zlatan Ibrahimovic", "ovr": 88, "pos": "CF", "rarity": "Epic", "value": 2400, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_8_88040387119642_l.png"},
    {"id": "p84", "name": "Luis Suarez (Liverpool)", "ovr": 87, "pos": "CF", "rarity": "Epic", "value": 2100, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_9_88039044974657_l.png"},
    {"id": "p85", "name": "Diego Costa", "ovr": 87, "pos": "CF", "rarity": "Epic", "value": 1800, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_10_88045487427597_l.png"},
    {"id": "p86", "name": "Johan Cruyff (Ajax)", "ovr": 87, "pos": "CF", "rarity": "Epic", "value": 1500, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_88033139494379_l.png"},
    {"id": "p87", "name": "Eric Cantona", "ovr": 86, "pos": "CF", "rarity": "Epic", "value": 1100, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_88036360588001_l.png"},

    # c09: Epic Right Midfielders (RMF) Pack (1100 token keys)
    {"id": "p88", "name": "Luis Figo (Real Madrid)", "ovr": 87, "pos": "RMF", "rarity": "Epic", "value": 3100, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_88036360719797_l%20(1).png"},
    {"id": "p89", "name": "David Beckham (Man Utd)", "ovr": 87, "pos": "RMF", "rarity": "Epic", "value": 3000, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_7_88036360719793_l%20(1).png"},
    {"id": "p90", "name": "Lamine Yamal", "ovr": 86, "pos": "RMF", "rarity": "Epic", "value": 2800, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_6_88040118843714_l%20(1).png"},
    {"id": "p91", "name": "Christian Karembeu", "ovr": 86, "pos": "RMF", "rarity": "Epic", "value": 2500, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_5_88040655555524_l%20(1).png"},
    {"id": "p92", "name": "Luis Figo (Portugal)", "ovr": 86, "pos": "RMF", "rarity": "Epic", "value": 2300, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_8_88035555413429_l%20(1).png"},
    {"id": "p93", "name": "David Beckham (England '02)", "ovr": 86, "pos": "RMF", "rarity": "Epic", "value": 2100, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_4_88044145348017_l%20(1).png"},
    {"id": "p94", "name": "Luis Figo (Classic)", "ovr": 86, "pos": "RMF", "rarity": "Epic", "value": 1900, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_9_88033139494325_l%20(1).png"},
    {"id": "p95", "name": "David Beckham (Classic)", "ovr": 85, "pos": "RMF", "rarity": "Epic", "value": 1600, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_88033139494321_l%20(1).png"},
    {"id": "p96", "name": "Kubo Takefusa", "ovr": 85, "pos": "RMF", "rarity": "Epic", "value": 1400, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_88039581932552_l%20(1).png"},
    {"id": "p97", "name": "David Beckham (England '06)", "ovr": 85, "pos": "RMF", "rarity": "Epic", "value": 1100, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_12_88032065752497_l%20(1).png"},

   # c10: El Clasico Legends Pack (2000 token keys)
    {"id": "p98",  "name": "Johan Cruyff",       "ovr": 88, "pos": "CF",  "rarity": "Big Time", "value": 3400, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_3_88039581945323_l.png"},
    {"id": "p99",  "name": "Gareth Bale",        "ovr": 88, "pos": "RWF", "rarity": "Big Time", "value": 3250, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_4_88041460894376_l.png"},
    {"id": "p100", "name": "Kaka",               "ovr": 88, "pos": "AMF", "rarity": "Epic",     "value": 3100, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_6_88045755829934_l.png"},
    {"id": "p101", "name": "Raphael Varane",     "ovr": 88, "pos": "CB",  "rarity": "Epic",     "value": 2950, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_7_88045755869252_l.png"},
    {"id": "p102", "name": "Luis Figo",          "ovr": 88, "pos": "RWF", "rarity": "Epic",     "value": 2800, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_8_88046292831669_l.png"},
    {"id": "p103", "name": "Lamine Yamal",       "ovr": 88, "pos": "RWF", "rarity": "Big Time", "value": 2700, "color": "#f59e0b", "img": f"{IMG_BASE}/imgi_14_88035555440962_l.png"},
    {"id": "p104", "name": "Ronaldinho Gaucho",  "ovr": 87, "pos": "LWF", "rarity": "Epic",     "value": 2500, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_16_88036360719824_l.png"},
    {"id": "p105", "name": "Samuel Eto'o",       "ovr": 87, "pos": "CF",  "rarity": "Epic",     "value": 2350, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_21_88040387118554_l.png"},
    {"id": "p106", "name": "Roberto Carlos",     "ovr": 87, "pos": "LB",  "rarity": "Epic",     "value": 2200, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_24_88046292831692_l.png"},
    {"id": "p107", "name": "Andres Iniesta",     "ovr": 87, "pos": "CMF", "rarity": "Epic",     "value": 2050, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_14_88036360589289_l.png"},
    {"id": "p108", "name": "Xavi",               "ovr": 87, "pos": "CMF", "rarity": "Epic",     "value": 1900, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_20_88040387117922_l.png"},
    {"id": "p109", "name": "Iker Casillas",      "ovr": 87, "pos": "GK",  "rarity": "Epic",     "value": 1800, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_13_87962272400212_l.png"},
    {"id": "p110", "name": "David Beckham",      "ovr": 87, "pos": "CMF", "rarity": "Epic",     "value": 1700, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_12_88035555413425_l.png"},
    {"id": "p111", "name": "Edgar Davids",       "ovr": 87, "pos": "DMF", "rarity": "Epic",     "value": 1600, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_7_88033407796123_l.png"},
    {"id": "p112", "name": "Lilian Thuram",      "ovr": 87, "pos": "CB",  "rarity": "Epic",     "value": 1520, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_17_88036360723168_l.png"},
    {"id": "p113", "name": "Pepe",               "ovr": 87, "pos": "CB",  "rarity": "Epic",     "value": 1450, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_22_88045755835309_l.png"},
    {"id": "p114", "name": "Marcelo",            "ovr": 87, "pos": "LB",  "rarity": "Epic",     "value": 1380, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_23_88045755861084_l.png"},
    {"id": "p115", "name": "Fabio Cannavaro",    "ovr": 87, "pos": "CB",  "rarity": "Epic",     "value": 1320, "color": "#a855f7", "img": f"{IMG_BASE}/imgi_25_88033407933157_l.png"},
    {"id": "p116", "name": "Romario",            "ovr": 85, "pos": "CF",  "rarity": "Epic",     "value": 1250, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_3_88032065752527_l.png"},
    {"id": "p117", "name": "Claude Makelele",    "ovr": 85, "pos": "DMF", "rarity": "Epic",     "value": 1180, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_4_88032065755874_l.png"},
    {"id": "p118", "name": "Hristo Stoichkov",   "ovr": 85, "pos": "CF",  "rarity": "Epic",     "value": 1120, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_5_88033139362093_l.png"},
    {"id": "p119", "name": "Jordi Alba",         "ovr": 85, "pos": "LB",  "rarity": "Epic",     "value": 1060, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_8_88033407835625_l.png"},
    {"id": "p120", "name": "Michael Owen",       "ovr": 85, "pos": "CF",  "rarity": "Epic",     "value": 1000, "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_9_88033407929878_l.png"},
    {"id": "p121", "name": "David Villa",        "ovr": 85, "pos": "CF",  "rarity": "Epic",     "value": 950,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_10_88035555286292_l.png"},
    {"id": "p122", "name": "Raul",               "ovr": 85, "pos": "AMF", "rarity": "Epic",     "value": 900,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_11_88035555342710_l.png"},
    {"id": "p123", "name": "Xabi Alonso",        "ovr": 85, "pos": "DMF", "rarity": "Epic",     "value": 860,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_13_88035555413501_l.png"},
    {"id": "p124", "name": "Gerard Pique",       "ovr": 85, "pos": "CB",  "rarity": "Epic",     "value": 820,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_17_88036897464767_l.png"},
    {"id": "p125", "name": "Pep Guardiola",      "ovr": 85, "pos": "DMF", "rarity": "Epic",     "value": 780,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_20_88039045074359_l.png"},
    {"id": "p126", "name": "Thiago Alcantara",   "ovr": 85, "pos": "CMF", "rarity": "Epic",     "value": 740,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_23_88039850287270_l.png"},
    {"id": "p127", "name": "Lionel Messi",       "ovr": 85, "pos": "SS",  "rarity": "Epic",     "value": 700,  "color": "#38bdf8", "img": f"{IMG_BASE}/imgi_26_88046829575511_l.png"},
]

RAW_CASES = [
    ("c01", "European Clubs Selection", "3 Dec '26 Pack", 500, "⚽", ["p11", "p10", "p9", "p8", "p7", "p6", "p5", "p4", "p3", "p2", "p1"]),
    ("c04", "AFC Champions League", "Feb '26 Pack", 500, "🌏", ["p45", "p44", "p43", "p42", "p41", "p40", "p39", "p38", "p37", "p36", "p35", "p34"]),
    ("c05", "National Teams Selection", "10 Sep '26 Pack", 550, "🌍", ["p56", "p55", "p54", "p53", "p52", "p51", "p50", "p49", "p48", "p47", "p46"]),
    ("c02", "FC Barcelona Selection", "Club Pack", 600, "🔵🔴", ["p22", "p21", "p20", "p19", "p18", "p17", "p16", "p15", "p14", "p13", "p12"]),
    ("c03", "Arsenal FC Selection", "Club Pack", 600, "🔴⚪", ["p33", "p32", "p31", "p30", "p29", "p28", "p27", "p26", "p25", "p24", "p23"]),
    ("c07", "Top CB Big Time", "Defense Pack", 1200, "🛡️", ["p77", "p76", "p75", "p74", "p73", "p72", "p71", "p70", "p69", "p68"]),
    ("c06", "World Player of the Year", "2026 Pack", 1000, "🏆", ["p66", "p65", "p64", "p63", "p62", "p61", "p60", "p59", "p58", "p57"]),
("c09", "Epic Right Midfielders", "RMF Legends Pack", 1600, "⚡", ["p97", "p96", "p95", "p94", "p93", "p92", "p91", "p90", "p89", "p88"]),
    ("c08", "Epic Strikers (CF)", "CF Legends Pack", 1700, "🔥", ["p87", "p86", "p85", "p84", "p83", "p82", "p81", "p80", "p79", "p78"]),
("c10", "El Clasico Legends", "Barca vs Madrid Pack", 2000, "👑", ["p127", "p126", "p125", "p124", "p123", "p122", "p121", "p120", "p119", "p118", "p117", "p116", "p115", "p114", "p113", "p112", "p111", "p110", "p109", "p108", "p107", "p106", "p105", "p104", "p103", "p102", "p101", "p100", "p99", "p98"]),
]
COIN_PACKAGES = [
    {"id": "coin_525", "coins": 525, "tokens_required": 85000, "title": "525 eFootball Coins"},
    {"id": "coin_840", "coins": 840, "tokens_required": 130000, "title": "840 eFootball Coins"},
    {"id": "coin_1050", "coins": 1050, "tokens_required": 160000, "title": "1,050 eFootball Coins"},
    {"id": "coin_2100", "coins": 2100, "tokens_required": 310000, "title": "2,100 eFootball Coins"},
]
TOKEN_PACKAGES = [
    {"id": "pkg1", "tokens": 1500,  "stars": 15,  "price_uzs": "5 000 so'm",   "tag": "START"},
    {"id": "pkg2", "tokens": 3000,  "stars": 30,  "price_uzs": "10 000 so'm",  "tag": "BASIC"},
    {"id": "pkg3", "tokens": 6200,  "stars": 55,  "price_uzs": "19 000 so'm",  "tag": "POPULAR"},
    {"id": "pkg4", "tokens": 9500,  "stars": 80,  "price_uzs": "28 000 so'm",  "tag": "PRO"},
    {"id": "pkg5", "tokens": 15000, "stars": 120, "price_uzs": "42 000 so'm",  "tag": "MEGA"},
    {"id": "pkg6", "tokens": 30000, "stars": 240, "price_uzs": "80 000 so'm",  "tag": "ULTIMATE"},
]
def calc_card_weight(card_value: int, case_price: int, cid: str = "") -> int:
    ratio = card_value / max(case_price, 1)
    if cid in ("c06", "c08", "c09", "c10"):
        # Katta/Epic packlar: ~15–20 ta ochishda 1 ta kuchli karta
        if ratio >= 1.8:      # Eng zo'r afsonalar (Cruyff, Gullit, Figo, Kane)
            return 1
        elif ratio >= 1.4:    # Yuqori reytingli kartalar
            return 3
        elif ratio >= 1.05:   # Pack narxidan biroz baland
            return 8
        elif ratio >= 0.75:   # O'rta kartalar
            return 60
        else:                 # Asosiy arzon ("filler") kartalar
            return 350

    # Qolgan barcha oddiy packlar uchun
    if ratio >= 1.4:
        return 3
    elif ratio >= 1.0:
        return 10
    elif ratio >= 0.75:
        return 45
    elif ratio >= 0.55:
        return 160
    else:
        return 340
PLAYER_MAP = {p["id"]: p for p in ALL_PLAYERS}
CASES = {}
# Tushish og'irliklari kartadan alohida turadi: CASES ilovaga yuboriladi, bu ro'yxat esa faqat serverda qoladi
CASE_WEIGHTS: dict[str, list[int]] = {}
# Bu packlar qimmatlashgan, lekin kartalarning tushish ehtimoli eski narx bo'yicha qoladi
WEIGHT_PRICE = {"c07": 900, "c09": 1500, "c08": 1600}
for cid, title, sub, price, emoji, pids in RAW_CASES:
    cards = []
    for pid in pids:
        p = PLAYER_MAP.get(pid)
        if p:
            cards.append(dict(p))
    CASES[cid] = {
        "id": cid,
        "title": title,
        "sub": sub,
        "price": price,
        "emoji": emoji,
        "cards": cards,
    }
    CASE_WEIGHTS[cid] = [calc_card_weight(c.get("value", 300), WEIGHT_PRICE.get(cid, price), cid) for c in cards]

# Yangi yil sovg'asi: har kimga bir marta. CASES ichida emas, shuning uchun battle va kafolatga kirmaydi
FREE_END = 1798743600  # 2027-yil 1-yanvar 00:00 (Toshkent): pack 2026-yil 31-dekabr 23:59:59 dan keyin yo'qoladi
FREE_CASE = {
    "id": "ny2027",
    "title": "New Year Legends",
    "sub": "2027 Gift Pack",
    "price": 0,
    "free": True,
    "emoji": "🎁",
    "cards": [],  # doim bo'sh: ichida kim borligi sir, ilovaga yuborilmaydi
}
# Har bir packning 1-o'rindagi (eng qimmat) kartasi, qimmatidan arzoniga qarab
FREE_CARDS = sorted((max(reversed(c["cards"]), key=lambda p: p["value"]) for c in CASES.values()), key=lambda p: -p["value"])
FREE_ODDS = [10, 10, 10, 10, 15, 15, 15, 5, 5, 5]  # shu tartibdagi kartalarning tushish foizi


class AdminStates(StatesGroup):
    waiting_broadcast = State()
    waiting_promo_code = State()
    waiting_promo_reward = State()
    waiting_promo_uses = State()
    waiting_sponsor = State()
    waiting_receipt = State()


MENU_TEXTS = {
    "🏆 Top 30 foydalanuvchilar", "💰 Token berish / ayirish", "📊 Foydalanuvchilar soni",
    "📢 Habar", "📢 Homiy kanal", "🎟 Promokod",
}
MENU_COMMANDS = {"/start", "/top30", "/token", "/post_ref_top", "/reset_ref_top"}


@dp.message.outer_middleware()
async def menu_cancels_stage(handler, event: types.Message, data: dict):
    """Menyu tugmasi yoki buyruq boshlangan bosqichni bekor qiladi: tugma nomi umumiy xabar bo'lib ketmaydi."""
    text = event.text or ""
    if data.get("raw_state") and (text in MENU_TEXTS or text.split(" ", 1)[0] in MENU_COMMANDS):
        await data["state"].clear()
        data["raw_state"] = None
    return await handler(event, data)


async def call_telegram(make_call):
    """Telegram 'sekinroq' desa, kutib qayta uradi: hech kim tashlab ketilmaydi."""
    for _ in range(4):
        try:
            return await make_call()
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 0.5)
    return await make_call()


async def init_db():
    global db_pool
    if not DATABASE_URL:
        return
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=20, statement_cache_size=0)
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT 'Manager',
                lang TEXT DEFAULT 'uz',
                tokens INT DEFAULT 500,
                referred_by BIGINT DEFAULT NULL,
                ref_count INT DEFAULT 0,
                last_daily BIGINT DEFAULT 0,
                daily_streak INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT NOW()
            );
            ALTER TABLE users ADD COLUMN IF NOT EXISTS tokens INT DEFAULT 500;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS referred_by BIGINT DEFAULT NULL;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS ref_count INT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS last_daily BIGINT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS daily_streak INT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS pity_count INT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS pay_pkg TEXT;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS new_kb BOOLEAN;
            CREATE TABLE IF NOT EXISTS free_packs (
                user_id BIGINT,
                case_id TEXT,
                player_id TEXT NOT NULL,
                PRIMARY KEY (user_id, case_id)
            );
            CREATE TABLE IF NOT EXISTS pack_pity (
                user_id BIGINT,
                case_id TEXT,
                cnt INT NOT NULL DEFAULT 0,
                PRIMARY KEY (user_id, case_id)
            );
            CREATE TABLE IF NOT EXISTS bot_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
           
            CREATE TABLE IF NOT EXISTS user_players (
                id SERIAL PRIMARY KEY,
                user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
                player_id TEXT NOT NULL,
                player_name TEXT NOT NULL,
                ovr INT NOT NULL,
                pos TEXT NOT NULL,
                rarity TEXT NOT NULL,
                value INT NOT NULL,
                color TEXT DEFAULT '#38bdf8',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT NOW()
            );
            CREATE INDEX IF NOT EXISTS idx_user_players_uid_status ON user_players(user_id, status);

            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                reward INT NOT NULL,
                uses_left INT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS promo_uses (
                user_id BIGINT,
                code TEXT,
                PRIMARY KEY (user_id, code)
            );
            CREATE TABLE IF NOT EXISTS sponsor_channels (
                channel TEXT PRIMARY KEY,
                reward INT DEFAULT 250
            );
            CREATE TABLE IF NOT EXISTS sponsor_claims (
                user_id BIGINT,
                channel TEXT,
                PRIMARY KEY (user_id, channel)
            );
            ALTER TABLE sponsor_claims ADD COLUMN IF NOT EXISTS taken INT DEFAULT NULL;
            CREATE TABLE IF NOT EXISTS coin_withdrawals (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                package_id TEXT NOT NULL,
                coins INT NOT NULL,
                tokens_spent INT NOT NULL,
                efootball_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            );
            ALTER TABLE coin_withdrawals ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'pending';
            CREATE INDEX IF NOT EXISTS idx_coin_withdrawals_user ON coin_withdrawals(user_id, created_at);
            CREATE TABLE IF NOT EXISTS admin_actions (
                chat_id BIGINT,
                message_id BIGINT,
                action TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT NOW(),
                PRIMARY KEY (chat_id, message_id)
            );
            CREATE INDEX IF NOT EXISTS idx_users_referred_by ON users(referred_by);
            CREATE TABLE IF NOT EXISTS broadcasts (
                id SERIAL PRIMARY KEY,
                created_at TIMESTAMP DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS broadcast_messages (
                broadcast_id INT REFERENCES broadcasts(id) ON DELETE CASCADE,
                chat_id BIGINT,
                message_id BIGINT
            );
        """)


async def get_or_create_user(user_id: int, username: str = "", first_name: str = "Manager", ref_id: int | None = None):
    default_user = {
        "user_id": user_id,
        "username": username,
        "first_name": first_name or "Manager",
        "tokens": 500,
        "ref_count": 0,
        "last_daily": 0,
        "daily_streak": 0,
    }
    if not db_pool:
        return default_user

    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)
        if not row:
            valid_ref = ref_id if (ref_id and ref_id != user_id) else None
            row = await conn.fetchrow(
                """
                INSERT INTO users (user_id, username, first_name, tokens, referred_by, daily_streak)
                VALUES ($1, $2, $3, 500, $4, 0)
                RETURNING *
                """,
                user_id,
                username,
                first_name or "Manager",
                valid_ref,
            )
            if valid_ref:
                ref_row = await conn.fetchrow(
                    "UPDATE users SET tokens = COALESCE(tokens, 500) + 500, ref_count = COALESCE(ref_count, 0) + 1 WHERE user_id = $1 RETURNING tokens, ref_count",
                    valid_ref,
                )
                if ref_row and BOT_TOKEN:
                    inviter_label = html_escape(f"@{username}" if username else (first_name or "Doʻstingiz"))
                    ref_total = await conn.fetchval("SELECT COUNT(*) FROM users WHERE referred_by = $1", valid_ref)
                    try:
                        await bot.send_message(
                            valid_ref,
                            f"🎉 <b>Yangi referal!</b>\n\n"
                            f"👤 <b>{inviter_label}</b> sizning havolangiz orqali botga qoʻshildi!\n"
                            f"🪙 Mukofot: <b>+500 Token</b>\n"
                            f"💳 Yangi balans: <b>{ref_row['tokens']:,} Token</b> (Jami takliflar: {ref_total} ta)",
                            parse_mode="HTML",
                        )
                    except Exception:
                        pass

        data = dict(row)
        if data.get("tokens") is None:
            data["tokens"] = data.get("coins") or 500
        if data.get("ref_count") is None:
            data["ref_count"] = 0
        if data.get("daily_streak") is None:
            data["daily_streak"] = 0
        return data


def is_admin(user_id: int) -> bool:
    # ADMIN_ID sozlanmagan bo'lsa, hech kim admin emas
    return ADMIN_ID != 0 and user_id == ADMIN_ID


def get_reply_kb(user_id: int):
    rows = [[KeyboardButton(text="⚽ O'yinni ochish (Mini App)", web_app=WebAppInfo(url=webapp_link(user_id)), style="primary")]]
    if is_admin(user_id):
        rows.append([KeyboardButton(text="📊 Foydalanuvchilar soni", style="success"), KeyboardButton(text="📢 Habar")])
        rows.append([KeyboardButton(text="🎟 Promokod"), KeyboardButton(text="📢 Homiy kanal")])
        rows.append([KeyboardButton(text="🏆 Top 30 foydalanuvchilar", style="primary"), KeyboardButton(text="💰 Token berish / ayirish", style="danger")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


@dp.message(F.text.in_({"🏆 Top 30 foydalanuvchilar", "/top30"}))
async def admin_top_users(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    if not db_pool:
        await message.answer("⚠️ Baza (DATABASE_URL) ulanmagan.")
        return

    async with db_pool.acquire() as conn:
        top_rows = await conn.fetch("""
            SELECT user_id, first_name, username, COALESCE(tokens, 0) AS tokens
            FROM users
            ORDER BY COALESCE(tokens, 0) DESC, created_at ASC
            LIMIT 30
        """)

    if not top_rows:
        await message.answer("Hozircha foydalanuvchilar yoʻq.", reply_markup=get_reply_kb(message.from_user.id))
        return

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = ["🏆 <b>Eng koʻp tokeni bor Top 30 foydalanuvchi:</b>\n"]
    for idx, r in enumerate(top_rows, start=1):
        rank = medals.get(idx, f"<b>{idx}.</b>")
        name = (r["first_name"] or "Manager").replace("<", "").replace(">", "")
        u_tag = f" (@{r['username']})" if r["username"] else ""
        lines.append(f"{rank} {name}{u_tag} — <b>{r['tokens']:,} 🪙</b> [<code>{r['user_id']}</code>]")

    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=get_reply_kb(message.from_user.id))
        
@dp.message(F.text == "💰 Token berish / ayirish")
async def admin_token_prompt(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "💰 <b>Balansni oʻzgartirish uchun buyruq yuboring:</b>\n\n"
        "• Qoʻshish: <code>/token 123456789 +500</code>\n"
        "• Ayirish: <code>/token 123456789 -200</code>",
        parse_mode="HTML",
        reply_markup=get_reply_kb(message.from_user.id)
    )


@dp.message(F.text.startswith("/token "))
async def admin_token_command(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").strip().split()
    if len(parts) != 3 or not parts[1].isdigit():
        await message.answer("⚠️ Format: <code>/token 123456789 +500</code>", parse_mode="HTML")
        return
    try:
        target_id = int(parts[1])
        delta = int(parts[2])
    except ValueError:
        await message.answer("⚠️ Miqdor butun son boʻlishi kerak.", parse_mode="HTML")
        return
    if not db_pool:
        await message.answer("⚠️ Baza ulanmagan.")
        return
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT first_name, COALESCE(tokens, 0) AS tokens FROM users WHERE user_id = $1", target_id)
        if not row:
            await message.answer(f"❌ <code>{target_id}</code> ID topilmadi.", parse_mode="HTML")
            return
        new_bal = max(0, row["tokens"] + delta)
        await conn.execute("UPDATE users SET tokens = $1 WHERE user_id = $2", new_bal, target_id)
    sign = f"+{delta:,}" if delta >= 0 else f"{delta:,}"
    await message.answer(
        f"✅ <b>{html_escape(row['first_name'] or 'Manager')}</b> (<code>{target_id}</code>)\n"
        f"🔄 Oʻzgarish: <b>{sign} 🪙</b>\n"
        f"💳 Yangi balans: <b>{new_bal:,} 🪙</b>",
        parse_mode="HTML",
        reply_markup=get_reply_kb(message.from_user.id)
    )
    try:
        if delta > 0:
            await bot.send_message(target_id, f"🎁 Admin tomonidan hisobingizga <b>+{delta:,} 🪙</b> qoʻshildi!\nYangi balans: <b>{new_bal:,} 🪙</b>", parse_mode="HTML")
        elif delta < 0:
            await bot.send_message(target_id, f"ℹ️ Admin tomonidan hisobingizdan <b>{abs(delta):,} 🪙</b> yechildi.\nYangi balans: <b>{new_bal:,} 🪙</b>", parse_mode="HTML")
    except Exception:
        pass
def new_year_greeting(now: float) -> str:
    """15-dekabrdan 14-yanvargacha (Toshkent vaqti) /start xabariga tabrik qo'shadi, keyin o'zi yo'qoladi."""
    t = time.gmtime(now + 5 * 3600)
    if t.tm_mon == 12 and t.tm_mday >= 15:
        return "🎄 <b>Kirib kelayotgan Yangi yilingiz muborak!</b> ❄️\n\n"
    if t.tm_mon == 1 and t.tm_mday <= 14:
        return "🎉 <b>Yangi yilingiz muborak!</b> 🎄\n\n"
    return ""


@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    ref_id = None
    args = (command.args or "").strip()
    if args.isdigit():
        ref_id = int(args)

    u = await get_or_create_user(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "Manager",
        ref_id=ref_id,
    )

    try:
        from aiogram.types import MenuButtonWebApp
        await bot.set_chat_menu_button(
            chat_id=message.from_user.id,
            menu_button=MenuButtonWebApp(text="PackRush", web_app=WebAppInfo(url=f"{WEBAPP_URL}?uid={message.from_user.id}"))
        )
    except Exception:
        pass

    if args.startswith("pay_"):
        pid = args.replace("pay_", "")
        pkg = next((x for x in TOKEN_PACKAGES if x["id"] == pid), None)
        if pkg:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ To'lov qildim (Chek yuborish)", callback_data=f"paid:{pid}")]
            ])
            await message.answer(
                f"💳 <b>Karta orqali toʻlov:</b>\n\n"
                f"📦 Paket: <b>{pkg['tokens']:,} Token</b>\n"
                f"💰 Summa: <b>{pkg['price_uzs']}</b>\n"
                f"💳 Karta: <code>{CARD_NUMBER}</code>\n"
                f"👤 Egasi: <b>{CARD_OWNER}</b>\n\n"
                f"Toʻlovni amalga oshirgach, pastdagi tugmani bosib chek rasmini yuboring:",
                parse_mode="HTML",
                reply_markup=kb,
            )
            return

    inline_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚽ PackRush o'yinini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?uid={message.from_user.id}"))]
    ])
    await message.answer(
    f"{new_year_greeting(time.time())}⚽ <b>PackRush — eFootball</b> ga xush kelibsiz, {html_escape(message.from_user.first_name or 'Manager')}!\n\n"
    f"🪙 Balansingiz: <b>{u['tokens']} Token</b>\n"
    f"🎁 Keys Battle va afsonaviy kartalar sizni kutmoqda!",
    parse_mode="HTML",
    reply_markup=inline_kb,
)
    await message.answer("👇 Quyidagi tugma orqali o'yinga kiring:", reply_markup=get_reply_kb(message.from_user.id))
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET new_kb = TRUE WHERE user_id = $1", message.from_user.id)


@dp.message(F.text == "📊 Foydalanuvchilar soni")
async def admin_users_count(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    if not db_pool:
        await message.answer("⚠️ Baza ulanmagan.")
        return
    async with db_pool.acquire() as conn:
        total = await conn.fetchval("SELECT COUNT(*) FROM users") or 0
        today_new = await conn.fetchval("SELECT COUNT(*) FROM users WHERE created_at::date = CURRENT_DATE") or 0
        total_cards = await conn.fetchval("SELECT COUNT(*) FROM user_players") or 0
        active_cards = await conn.fetchval("SELECT COUNT(*) FROM user_players WHERE status = 'active'") or 0
        total_tokens = await conn.fetchval("SELECT COALESCE(SUM(tokens), 0) FROM users") or 0
        recent_rows = await conn.fetch("""
            SELECT user_id, first_name, username, COALESCE(tokens, 0) AS tokens
            FROM users
            ORDER BY created_at DESC
            LIMIT 5
        """)
    lines = [
        "📊 <b>Bot foydalanuvchilar statistikasi</b>\n",
        f"👥 Jami /start bosganlar: <b>{total} ta</b>",
        f"🆕 Bugun qoʻshilganlar: <b>{today_new} ta</b>",
        f"🟢 Hozir Mini App'da onlayn: <b>{get_online_count()} ta</b>",
        f"🃏 Jami tushgan kartalar: <b>{total_cards} ta</b> (aktiv: <b>{active_cards}</b>)",
        f"🪙 Foydalanuvchilardagi jami token: <b>{total_tokens:,}</b>\n",
        "🕒 <b>Oxirgi 5 ta foydalanuvchi:</b>",
    ]
    for r in recent_rows:
        u_label = html_escape(f"@{r['username']}" if r["username"] else (r["first_name"] or "Manager"))
        lines.append(f"• {u_label} (<code>{r['user_id']}</code>) — <b>{r['tokens']:,} 🪙</b>")
    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=get_reply_kb(message.from_user.id))

@dp.callback_query(F.data.startswith("paid:"))
async def user_paid_prompt(call: CallbackQuery, state: FSMContext):
    pid = call.data.split(":")[1]
    await state.update_data(pay_pkg=pid)
    if db_pool:  # server qayta ishga tushsa ham qaysi paket ekani unutilmaydi
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET pay_pkg = $1 WHERE user_id = $2", pid, call.from_user.id)
    await state.set_state(AdminStates.waiting_receipt)
    await call.message.answer("📸 Toʻlov chekini (rasm yoki skrinshot) shu yerga yuboring:")
    await call.answer()


@dp.message(StateFilter(None, AdminStates.waiting_receipt), F.chat.type == "private", F.photo | F.document)
async def user_send_receipt(message: types.Message, state: FSMContext):
    pid = (await state.get_data()).get("pay_pkg")
    if not pid and db_pool:
        async with db_pool.acquire() as conn:
            pid = await conn.fetchval("SELECT pay_pkg FROM users WHERE user_id = $1", message.from_user.id)
    pkg = next((x for x in TOKEN_PACKAGES if x["id"] == pid), None)
    if not pkg:
        await message.answer("🧾 Bu toʻlov chekimi? Avval oʻyinda balans yonidagi <b>+</b> tugmasini bosib, paketning narxini tanlang, keyin chekni yuboring.", parse_mode="HTML")
        return
    doc = message.document
    if doc and not (doc.mime_type or "").startswith("image/") and doc.mime_type != "application/pdf":
        await message.answer("❌ Chekni rasm yoki PDF qilib yuboring.")
        return
    sent = False
    if ADMIN_ID:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"ok_pay:{message.from_user.id}:{pkg['tokens']}"),
                    InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"rej_pay:{message.from_user.id}"),
                ]
            ]
        )
        caption = (
            f"💳 <b>Yangi toʻlov cheki!</b>\n"
            f"👤 User: {html_escape(message.from_user.first_name or 'Manager')} (<code>{message.from_user.id}</code>)\n"
            f"🪙 Paket: <b>{pkg['tokens']} Token</b> ({pkg['price_uzs']})"
        )
        try:
            if doc:
                await call_telegram(lambda: bot.send_document(ADMIN_ID, document=doc.file_id, caption=caption, parse_mode="HTML", reply_markup=kb))
            else:
                await call_telegram(lambda: bot.send_photo(ADMIN_ID, photo=message.photo[-1].file_id, caption=caption, parse_mode="HTML", reply_markup=kb))
            sent = True
        except Exception as e:
            print(f"Chek adminga yuborilmadi: {e}")
    if not sent:  # paket eslab qolinadi, chekni qayta yuborsa bo'ladi
        await message.answer("⚠️ Chekni hozir adminga yetkazib boʻlmadi. Birozdan keyin shu yerga qayta yuboring.")
        return
    await state.clear()
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET pay_pkg = NULL WHERE user_id = $1", message.from_user.id)
    await message.answer("✅ Chekingiz adminga yuborildi! Tez orada tasdiqlanadi.")


@dp.message(AdminStates.waiting_receipt, ~(F.text.in_(MENU_TEXTS) | F.text.startswith("/")))
async def user_receipt_wrong(message: types.Message):
    await message.answer("📸 Toʻlov chekini rasm yoki PDF qilib yuboring.")


async def run_admin_action(call: CallbackQuery, uid: int, tokens: int = 0, withdrawal_id: int | None = None, status: str = "") -> bool:
    """Admin qarorini faqat bir marta bajaradi: tugma qayta bosilsa, token ikkinchi marta qo'shilmaydi."""
    if not db_pool:
        await call.answer("⚠️ Baza ulanmagan.", show_alert=True)
        return False
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            is_new = await conn.fetchval(
                "INSERT INTO admin_actions (chat_id, message_id, action) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING RETURNING message_id",
                call.message.chat.id, call.message.message_id, call.data,
            )
            if is_new:
                if tokens:
                    await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2", tokens, uid)
                if withdrawal_id:
                    await conn.execute("UPDATE coin_withdrawals SET status = $1 WHERE id = $2", status, withdrawal_id)
    if not is_new:
        await call.answer("Bu soʻrov allaqachon koʻrib chiqilgan!", show_alert=True)
        return False
    return True


async def finish_admin_action(call: CallbackQuery, note: str, uid: int, user_text: str, answer: str):
    msg = call.message
    try:
        if getattr(msg, "photo", None) or getattr(msg, "document", None):
            await msg.edit_caption(caption=f"{html_escape(msg.caption or '')}\n\n{note}", parse_mode="HTML")
        else:
            await msg.edit_text(f"{html_escape(msg.text or '')}\n\n{note}", parse_mode="HTML")
    except Exception:
        pass
    try:
        await bot.send_message(uid, user_text, parse_mode="HTML")
    except Exception:
        pass
    await call.answer(answer)


@dp.callback_query(F.data.startswith("ok_pay:"))
async def approve_card_payment(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, uid_str, tokens_str = call.data.split(":")
    uid, tokens = int(uid_str), int(tokens_str)
    if await run_admin_action(call, uid, tokens=tokens):
        await finish_admin_action(
            call, "✅ <b>TASDIQLANDI!</b>", uid,
            f"✅ Toʻlovingiz tasdiqlandi! Hisobingizga <b>+{tokens} Token</b> qoʻshildi!", "Tasdiqlandi!",
        )


@dp.callback_query(F.data.startswith("rej_pay:"))
async def reject_card_payment(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    uid = int(call.data.split(":")[1])
    if await run_admin_action(call, uid):
        await finish_admin_action(
            call, "❌ <b>BEKOR QILINDI!</b>", uid,
            "❌ Yuborgan toʻlov chekingiz tasdiqlanmadi.", "Bekor qilindi",
        )


@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    payload = message.successful_payment.invoice_payload
    if payload.startswith("tokens:"):
        _, uid_str, tokens_str = payload.split(":")
        uid, tokens = int(uid_str), int(tokens_str)
        if db_pool:
            async with db_pool.acquire() as conn:
                await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2", tokens, uid)
        await message.answer(f"⭐ Rahmat! Hisobingizga <b>+{tokens} Token</b> avtomatik qoʻshildi!", parse_mode="HTML")


@dp.message(F.text == "📢 Habar")
async def admin_habar_menu(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✉️ Umumiy habar yozish", callback_data="adm:send_msg")],
            [InlineKeyboardButton(text="🗑 Umumiy habarni o'chirish", callback_data="adm:del_msg")],
        ]
    )
    await message.answer("📢 <b>Habarlar boshqaruvi:</b>", parse_mode="HTML", reply_markup=kb)


@dp.callback_query(F.data == "adm:send_msg")
async def adm_send_prompt(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_broadcast)
    await call.message.answer(
        "✍️ Barcha foydalanuvchilarga yuboriladigan habarni yozing (rasm, video yoki matn boʻlishi mumkin):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✖️ Bekor qilish", callback_data="adm:cancel")]]),
    )
    await call.answer()


@dp.callback_query(F.data == "adm:cancel")
async def adm_cancel(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await call.message.answer("✖️ Bekor qilindi.")
    await call.answer()


@dp.message(AdminStates.waiting_broadcast)
async def adm_send_execute(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    if not db_pool:
        return
    async with db_pool.acquire() as conn:
        b_id = await conn.fetchval("INSERT INTO broadcasts DEFAULT VALUES RETURNING id")
        users = await conn.fetch("SELECT user_id FROM users")
    status_msg = await message.answer(f"📤 Habar {len(users)} ta foydalanuvchiga yuborilmoqda...")
    sent = 0
    records = []
    for u in users:
        uid = u["user_id"]
        try:
            m = await call_telegram(lambda: message.copy_to(uid))
            records.append((b_id, uid, m.message_id))
            sent += 1
            await asyncio.sleep(0.04)
        except Exception:
            pass
    if records:
        async with db_pool.acquire() as conn:
            await conn.executemany(
                "INSERT INTO broadcast_messages (broadcast_id, chat_id, message_id) VALUES ($1, $2, $3)",
                records,
            )
    await status_msg.edit_text(f"✅ Umumiy habar <b>{sent}</b> ta foydalanuvchiga yuborildi!", parse_mode="HTML")
@dp.message(F.text == "/post_ref_top")
async def cmd_post_ref_top(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    if not db_pool:
        await message.answer("Baza ulanmagan.")
        return
    if not MAIN_CHANNEL_ID:
        await message.answer("⚠️ Asosiy kanal sozlanmagan. Render → Environment boʻlimiga MAIN_CHANNEL_ID qoʻshing (masalan: @kanalingiz) va botni oʻsha kanalga admin qiling.")
        return
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT COALESCE(first_name, 'Manager') AS first_name,
                   username,
                   COALESCE(ref_count, 0) AS ref_count
            FROM users
            ORDER BY ref_count DESC, user_id ASC
            LIMIT 5
        """)
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
    lines = ["🏆 <b>TOP-5 REFERAL REYTING</b>\n"]
    for i, r in enumerate(rows, start=1):
        tag = html_escape(f"@{r['username']}" if r["username"] else r["first_name"])
        lines.append(f"{medals[i-1]} {tag} — <b>{r['ref_count']}</b> ref")
    lines.append("\n🎁 Token mukofotlar admin tomonidan beriladi.")
    try:
        await bot.send_message(MAIN_CHANNEL_ID, "\n".join(lines), parse_mode="HTML")
    except Exception as e:
        await message.answer(f"❌ Kanalga yuborilmadi: {e}\nBot kanalda admin ekanini va MAIN_CHANNEL_ID toʻgʻriligini tekshiring.")
        return
    await message.answer("✅ Top-5 post kanalga yuborildi.")
@dp.message(F.text == "/reset_ref_top")
async def cmd_reset_ref_top(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    if not db_pool:
        await message.answer("Baza ulanmagan.")
        return
    async with db_pool.acquire() as conn:
        await conn.execute("UPDATE users SET ref_count = 0")
    await message.answer("✅ Top-5 referal hisoblagichi (ref_count) 0 dan boshlandi.")
@dp.callback_query(F.data == "adm:del_msg")
async def adm_del_execute(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    if not db_pool:
        return
    async with db_pool.acquire() as conn:
        last_b = await conn.fetchval("SELECT MAX(id) FROM broadcasts")
        if not last_b:
            await call.message.answer("❌ Oʻchirish uchun yuborilgan umumiy habar topilmadi.")
            await call.answer()
            return
        msgs = await conn.fetch("SELECT chat_id, message_id FROM broadcast_messages WHERE broadcast_id = $1", last_b)
    status_msg = await call.message.answer(f"🗑 {len(msgs)} ta chatdan habar oʻchirilmoqda...")
    deleted = 0
    for row in msgs:
        try:
            await call_telegram(lambda: bot.delete_message(row["chat_id"], row["message_id"]))
            deleted += 1
            await asyncio.sleep(0.03)
        except Exception:
            pass
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM broadcasts WHERE id = $1", last_b)
    await status_msg.edit_text(f"✅ Oxirgi umumiy habar <b>{deleted}</b> ta chatdan oʻchirildi!", parse_mode="HTML")
    await call.answer()


@dp.message(F.text == "📢 Homiy kanal")
async def admin_sponsor_menu(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    channels = []
    if db_pool:
        async with db_pool.acquire() as conn:
            channels = await conn.fetch("SELECT channel, reward FROM sponsor_channels")
    buttons = [[InlineKeyboardButton(text="➕ Homiy kanal qoʻshish (+250 🪙)", callback_data="sp:add")]]
    for c in channels:
        buttons.append([InlineKeyboardButton(text=f"🗑 Oʻchirish: {c['channel']}", callback_data=f"sp:del:{c['channel']}")])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    txt = "📢 <b>Homiy kanallar (Mini App → Profil → Bonuslar boʻlimida chiqadi):</b>\n\n"
    txt += "\n".join([f"• {c['channel']} — <b>+{c['reward']} Token</b>" for c in channels]) if channels else "Hozircha homiy kanal yoʻq."
    await message.answer(txt, parse_mode="HTML", reply_markup=kb)


@dp.callback_query(F.data == "sp:add")
async def adm_sp_add_prompt(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_sponsor)
    await call.message.answer(
        "📢 Homiy kanal usernameni yuboring (masalan: <code>@homiykanal</code>):\n\n"
        "⚠️ <i>Eslatma: Bot obunani tekshira olishi uchun botni oʻsha kanalga admin qilib qoʻying.</i>",
        parse_mode="HTML",
    )
    await call.answer()


@dp.message(AdminStates.waiting_sponsor)
async def adm_sp_save(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    raw = (message.text or "").strip().replace("https://t.me/", "@")
    if not raw.startswith("@"):
        raw = "@" + raw
    if not re.fullmatch(r"@[A-Za-z][A-Za-z0-9_]{3,31}", raw):
        await message.answer("❌ Ochiq kanal usernameni yuboring, masalan: @homiykanal")
        return
    await state.clear()
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO sponsor_channels (channel, reward) VALUES ($1, 250) ON CONFLICT (channel) DO UPDATE SET reward = 250",
                raw,
            )
    await message.answer(
        f"✅ Homiy kanal qoʻshildi: <b>{raw}</b>\n🎁 Bonus miqdori: <b>250 Token</b> (Mini App → Profil → Bonuslar boʻlimida koʻrinadi).",
        parse_mode="HTML",
        reply_markup=get_reply_kb(message.from_user.id),
    )


@dp.callback_query(F.data.startswith("sp:del:"))
async def adm_sp_delete(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    ch = call.data.replace("sp:del:", "")
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM sponsor_channels WHERE channel = $1", ch)
    await call.message.answer(f"🗑 Homiy kanal oʻchirildi: <b>{ch}</b>", parse_mode="HTML")
    await call.answer()


@dp.message(F.text == "🎟 Promokod")
async def admin_promo_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.waiting_promo_code)
    await message.answer("🎟 Yangi promokod nomini yozing (masalan: <code>MESSI2026</code>):", parse_mode="HTML")


@dp.message(AdminStates.waiting_promo_code)
async def admin_promo_step2(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    code = (message.text or "").strip().upper()
    if not code:
        return
    await state.update_data(code=code)
    await state.set_state(AdminStates.waiting_promo_reward)
    await message.answer(f"🪙 <code>{code}</code> promokodi uchun nechta <b>Token</b> berilsin? (Masalan: <code>500</code>):", parse_mode="HTML")


@dp.message(AdminStates.waiting_promo_reward)
async def admin_promo_step3(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    txt = (message.text or "").strip()
    if not txt.isdigit():
        await message.answer("❌ Iltimos, faqat raqam kiriting (masalan: 500):")
        return
    await state.update_data(reward=int(txt))
    await state.set_state(AdminStates.waiting_promo_uses)
    await message.answer("👥 Bu promokoddan nechta odam foydalana olsin? (Masalan: <code>50</code>):", parse_mode="HTML")


@dp.message(AdminStates.waiting_promo_uses)
async def admin_promo_finish(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    txt = (message.text or "").strip()
    if not txt.isdigit():
        await message.answer("❌ Iltimos, faqat raqam kiriting (masalan: 50):")
        return
    data = await state.get_data()
    await state.clear()
    code = data["code"]
    reward = data["reward"]
    uses = int(txt)
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO promo_codes (code, reward, uses_left)
                VALUES ($1, $2, $3)
                ON CONFLICT (code) DO UPDATE SET reward = $2, uses_left = $3
                """,
                code,
                reward,
                uses,
            )
    await message.answer(
        f"✅ <b>Umumiy promokod yaratildi!</b>\n\n"
        f"🎟 Kod: <code>{code}</code>\n"
        f"🪙 Mukofot: <b>{reward} Token</b>\n"
        f"👥 Limit: <b>{uses} ta foydalanuvchi</b>",
        parse_mode="HTML",
        reply_markup=get_reply_kb(message.from_user.id),
    )


class OpenReq(BaseModel):
    user_id: int = 0
    case_id: str
    count: int = 1


class SellReq(BaseModel):
    user_id: int = 0
    inv_id: int


class DailyReq(BaseModel):
    user_id: int = 0
    zone: int = 7  # penalti nuqtasi, 5x3: 0-4 yuqori, 5-9 o'rta, 10-14 pastki qator


class PromoReq(BaseModel):
    user_id: int = 0
    code: str


class SponsorCheckReq(BaseModel):
    user_id: int = 0
    channel: str


class BattleReq(BaseModel):
    user_id: int = 0
    case_id: str


class InvoiceReq(BaseModel):
    user_id: int = 0
    package_id: str

class ExchangeCoinReq(BaseModel):
    user_id: int = 0
    package_id: str
    efootball_id: str

def pick_card(case_obj: dict) -> dict:
    return random.choices(case_obj["cards"], weights=CASE_WEIGHTS[case_obj["id"]], k=1)[0]


# Kafolat: bitta packdan ochilgan har 30 ta karta ichida shu packning eng qimmat 5 taligidan kamida bittasi tushadi
PITY_EVERY = 30
PITY_TOP = 5
CASE_TOP = {
    cid: sorted(range(len(c["cards"])), key=lambda i: -c["cards"][i]["value"])[:PITY_TOP]
    for cid, c in CASES.items()
}


# ===== PACK OCHISH EHTIMOLLARI (battle bularga qaramaydi, unda CASE_WEIGHTS ishlaydi) =====
PACK_HIGH = 0.01  # narxi pack narxidan qimmat kartalarning hammasiga birga
PACK_NEAR = 0.84  # pack narxiga eng yaqin (undan qimmat bo'lmagan) kartaga
PACK_LOW = 0.15   # qolgan arzon kartalarning hammasiga birga
# Bu packlarda eng yaqin karta 84% tushsa, 10 talik ochib sotgan odam foydada qoladi. Shuning uchun "yaqin" karta undan keyingi arzonrog'i
PACK_NEAR_VALUE = {"c04": 450, "c09": 1400, "c10": 1800}


def pack_odds(case_obj: dict) -> tuple[list[float], list[float], set[str]]:
    """(hamma kartaning ehtimoli, faqat qimmat bo'lmaganlarniki, qimmat kartalar id si) qaytadi."""
    cards, weights, price = case_obj["cards"], CASE_WEIGHTS[case_obj["id"]], case_obj["price"]
    high = [i for i, c in enumerate(cards) if c["value"] > price]
    cheap = [i for i, c in enumerate(cards) if c["value"] <= price]
    near_value = PACK_NEAR_VALUE.get(case_obj["id"]) or max((cards[i]["value"] for i in cheap), default=0)
    near = [i for i in cheap if cards[i]["value"] == near_value]
    low = [i for i in cheap if i not in near]
    odds = [0.0] * len(cards)
    for group, share in ((high, PACK_HIGH), (near, PACK_NEAR), (low, PACK_LOW)):
        total = sum(weights[i] for i in group)
        for i in group:
            odds[i] = share * weights[i] / total
    return odds, [0.0 if i in high else p for i, p in enumerate(odds)] if cheap else odds, {cards[i]["id"] for i in high}


PACK_ODDS = {cid: pack_odds(c) for cid, c in CASES.items()}


def pick_pack_card(case_obj: dict, cheap_only: bool = False) -> dict:
    odds, cheap_odds, _ = PACK_ODDS[case_obj["id"]]
    return random.choices(case_obj["cards"], weights=cheap_odds if cheap_only else odds, k=1)[0]


def draw_cards(case_obj: dict, count: int, cnt: int) -> tuple[list[dict], int]:
    """cnt - oxirgi kuchli kartadan beri shu packdan nechta oddiy karta ochilgani. Kartalar va yangi cnt qaytadi.
    Bir ochishda pack narxidan qimmat karta ko'pi bilan bitta bo'ladi, kafolat bilan kelgani ham shunga kiradi."""
    cards, weights, top = case_obj["cards"], CASE_WEIGHTS[case_obj["id"]], CASE_TOP[case_obj["id"]]
    top_ids = {cards[i]["id"] for i in top}
    high_ids = PACK_ODDS[case_obj["id"]][2]
    pick_top = lambda: cards[random.choices(top, weights=[weights[i] for i in top], k=1)[0]]
    won, had_high = [], False
    for n in range(count):
        if cnt >= PITY_EVERY - 1:
            card = pick_top()
        else:
            card = pick_pack_card(case_obj, had_high)
            # Kafolat shu ochishning o'zida kelishi kerak bo'lsa, yagona qimmat karta top 5 dan bo'ladi: ikkinchisi chiqmaydi
            if card["id"] in high_ids and card["id"] not in top_ids and cnt + count - n >= PITY_EVERY:
                card = pick_top()
        had_high = had_high or card["id"] in high_ids
        cnt = 0 if card["id"] in top_ids else cnt + 1
        won.append(card)
    return won, cnt


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not ADMIN_ID:
        print("DIQQAT: ADMIN_ID sozlanmagan, admin buyruqlari o'chirilgan")
    await init_db()
    await load_live_drops()
    polling_task = asyncio.create_task(dp.start_polling(bot)) if BOT_TOKEN else None
    ref_task = asyncio.create_task(ref_week_loop()) if db_pool and BOT_TOKEN else None
    yield
    if ref_task:
        ref_task.cancel()
    if polling_task:
        polling_task.cancel()
    if db_pool:
        await db_pool.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ===== FOYDALANUVCHINI TEKSHIRISH =====
# Mini App ikki yo'l bilan ochiladi:
# 1) inline tugma yoki menyu: Telegram imzolagan initData keladi;
# 2) pastki klaviatura tugmasi: Telegram initData bermaydi, shuning uchun havolani bot o'zi imzolaydi.
INIT_DATA_TTL = 24 * 3600
LINK_TTL = 90 * 24 * 3600


class AuthError(Exception):
    def __init__(self, renewed: bool = False):
        self.renewed = renewed


@app.exception_handler(AuthError)
async def auth_error_handler(request: Request, exc: AuthError):
    text = (
        "Oʻyin yangilandi! Bot sizga yangi tugma yubordi: ilovani yopib, shu tugmadan kiring."
        if exc.renewed
        else "Kirish tasdiqlanmadi. Botga /start yuborib, oʻyinni qayta oching."
    )
    return JSONResponse(status_code=401, content={"error": text})


def sign_link(uid: int, exp: int) -> str:
    key = hashlib.sha256(f"packrush-link:{BOT_TOKEN}".encode()).digest()
    return hmac.new(key, f"{uid}.{exp}".encode(), hashlib.sha256).hexdigest()


def webapp_link(uid: int) -> str:
    exp = int(time.time()) + LINK_TTL
    return f"{WEBAPP_URL}?uid={uid}&exp={exp}&sig={sign_link(uid, exp)}"


def check_init_data(init_data: str) -> dict | None:
    if not init_data:
        return None
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, init_data)
    except ValueError:
        return None
    if not data.user or time.time() - data.auth_date.timestamp() > INIT_DATA_TTL:
        return None
    return {"id": data.user.id, "first_name": data.user.first_name or "", "username": data.user.username or ""}


def check_link(value: str) -> dict | None:
    parts = value.split(".")
    if len(parts) != 3 or not (parts[0].isascii() and parts[0].isdigit() and parts[1].isascii() and parts[1].isdigit()):
        return None
    uid, exp = int(parts[0]), int(parts[1])
    if exp < time.time() or not hmac.compare_digest(sign_link(uid, exp).encode(), parts[2].encode()):
        return None
    return {"id": uid, "first_name": "", "username": ""}


RENEWED: dict[int, float] = {}


async def renew_old_button(value: str) -> bool:
    """Imzosiz (eski) yoki muddati o'tgan tugma bilan kirilganda egasining chatiga yangi tugma yuboradi.

    Kirishga ruxsat bermaydi. Imzosiz havolada har bir odamga faqat bir marta yuboriladi, begona ID bilan bezovta qilib bo'lmaydi.
    """
    parts = value.split(".")
    if len(parts) != 3 or not (parts[0].isascii() and parts[0].isdigit() and len(parts[0]) < 16):
        return False
    uid, exp, sig = int(parts[0]), parts[1], parts[2]
    if time.time() - RENEWED.get(uid, 0) < 3600:
        return True
    expired = bool(sig) and exp.isascii() and exp.isdigit() and hmac.compare_digest(sign_link(uid, int(exp)).encode(), sig.encode())
    if not db_pool or (sig and not expired):
        return False
    async with db_pool.acquire() as conn:
        found = await conn.fetchval(
            "UPDATE users SET new_kb = TRUE WHERE user_id = $1 RETURNING user_id" if expired
            else "UPDATE users SET new_kb = TRUE WHERE user_id = $1 AND new_kb IS NOT TRUE RETURNING user_id",
            uid,
        )
    if not found:
        return False
    RENEWED[uid] = time.time()
    try:
        await bot.send_message(uid, "🔄 Oʻyin yangilandi! Endi pastdagi yangi tugma orqali kiring 👇", reply_markup=get_reply_kb(uid))
        return True
    except Exception:
        RENEWED.pop(uid, None)
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET new_kb = NULL WHERE user_id = $1", uid)
        return False


async def auth_user(request: Request) -> dict:
    if not BOT_TOKEN:
        raise AuthError()
    link = request.headers.get("X-Auth-Link", "")
    user = check_init_data(request.headers.get("X-Init-Data", "")) or check_link(link)
    if not user:
        raise AuthError(await renew_old_button(link))
    return user


ONLINE_SESSIONS: dict[int, float] = {}
LIVE_LIMIT = 20
LIVE_SCAN = 3000  # bot yonganda lentani tiklash uchun bazadan qaraladigan oxirgi kartalar soni
LIVE_DROPS: list[dict] = []
CARD_PRICE = {p["id"]: c["price"] for c in CASES.values() for p in c["cards"]}  # karta -> packining narxi

# 10 talik ochish: 10 ta karta, 9 tasining narxi
BULK_COUNT = 10
BULK_PAY = 9


async def load_live_drops():
    """Bot qayta ishga tushganda live lentani bazadagi oxirgi ochishlardan tiklaydi."""
    if not db_pool:
        return
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT user_id, player_id, created_at FROM user_players ORDER BY id DESC LIMIT $1", LIVE_SCAN
            )
    except Exception as e:
        print(f"Live lenta yuklanmadi: {e}")
        return
    # Bitta ochishda tushgan kartalar bazaga bir vaqtda yoziladi, shuning uchun vaqti ham bir xil
    opens: dict[tuple, list[dict]] = {}
    for r in rows:
        if r["player_id"] in PLAYER_MAP:
            opens.setdefault((r["user_id"], r["created_at"]), []).append(PLAYER_MAP[r["player_id"]])
    best = [p for p in map(live_card, opens.values()) if p]
    LIVE_DROPS[:] = [{"player": p, "ts": -i} for i, p in enumerate(best[:LIVE_LIMIT])]


def live_card(cards: list[dict]) -> dict | None:
    """Bitta ochishdan lentaga chiqadigan karta: 10 talikda doim eng zo'ri, qolganida faqat pack narxidan qimmati."""
    best = max(cards, key=lambda c: (c["value"], c["ovr"]))
    return best if len(cards) >= BULK_COUNT or best["value"] > CARD_PRICE.get(best["id"], 0) else None


def record_drop(cards: list[dict]):
    best = live_card(cards) if cards else None
    if best:
        LIVE_DROPS.insert(0, {"player": best, "ts": time.time_ns() // 1_000_000})
        del LIVE_DROPS[LIVE_LIMIT:]


def get_online_count() -> int:
    now = time.time()
    expired = [uid for uid, ts in ONLINE_SESSIONS.items() if now - ts > 45]
    for uid in expired:
        del ONLINE_SESSIONS[uid]
    return max(1, len(ONLINE_SESSIONS))

SPONSOR_EVERY = 60  # bitta odamning homiy kanallari shuncha soniyada bir marta tekshiriladi
SPONSOR_CHECKED: dict[int, float] = {}
SPONSOR_TASKS: dict[int, asyncio.Task] = {}


def start_sponsor_check(user_id: int) -> asyncio.Task | None:
    """Homiy tekshiruvini orqa fonda boshlaydi. Yaqinda tekshirilgan bo'lsa None, tekshiruv ketayotgan bo'lsa o'sha qaytadi."""
    if user_id in SPONSOR_TASKS:
        return SPONSOR_TASKS[user_id]
    now = time.time()
    if now - SPONSOR_CHECKED.get(user_id, 0) < SPONSOR_EVERY:
        return None
    if len(SPONSOR_CHECKED) > 5000:
        SPONSOR_CHECKED.clear()
    SPONSOR_CHECKED[user_id] = now
    task = SPONSOR_TASKS[user_id] = asyncio.create_task(verify_user_sponsors(user_id))
    task.add_done_callback(lambda _: SPONSOR_TASKS.pop(user_id, None))
    return task


async def verify_user_sponsors(user_id: int) -> int:
    """Homiy kanaldan chiqqanlardan bonusni bir marta qaytarib oladi.

    sponsor_claims.taken: NULL - bonus foydalanuvchida, son - qaytarib olingan miqdor.
    Kanalga qaytsa, aynan shu miqdor qayta beriladi.
    """
    if not db_pool or not BOT_TOKEN:
        return 0
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT sc.channel, COALESCE(s.reward, 250) AS reward
            FROM sponsor_claims sc
            JOIN sponsor_channels s ON sc.channel = s.channel
            WHERE sc.user_id = $1 AND sc.taken IS NULL
        """, user_id)
    deducted_total = 0
    for r in rows:
        ch = r["channel"]
        try:
            member = await bot.get_chat_member(chat_id=ch, user_id=user_id)
        except Exception:
            continue
        if member.status not in ("left", "kicked"):
            continue
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                tokens = await conn.fetchval("SELECT COALESCE(tokens, 0) FROM users WHERE user_id = $1 FOR UPDATE", user_id)
                taken = min(tokens or 0, r["reward"])
                marked = await conn.fetchval(
                    "UPDATE sponsor_claims SET taken = $1 WHERE user_id = $2 AND channel = $3 AND taken IS NULL RETURNING channel",
                    taken, user_id, ch,
                )
                if not marked:
                    continue
                await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) - $1 WHERE user_id = $2", taken, user_id)
        if taken <= 0:
            continue
        deducted_total += taken
        try:
            await bot.send_message(
                user_id,
                f"⚠️ Siz <b>{ch}</b> homiy kanalidan chiqib ketganingiz sababli hisobingizdan <b>-{taken} Token</b> qaytarib olindi!\n\n"
                f"Kanalga qayta obuna boʻlib, Profil → Bonuslar boʻlimidan tokenni qayta olishingiz mumkin.",
                parse_mode="HTML",
            )
        except Exception:
            pass
    return deducted_total


def ref_week_end(now: float) -> int:
    """Haftaning tugashi: yakshanbadan dushanbaga o'tar kechasi 00:00, Toshkent vaqti (UTC+5)."""
    day = int(now + 5 * 3600) // 86400
    monday = day - (day + 3) % 7 + 7
    return monday * 86400 - 5 * 3600


async def close_ref_week():
    """Hafta tugagan bo'lsa: g'oliblarni saqlaydi, hisobni nollaydi va ro'yxatni adminga yuboradi."""
    now = int(time.time())
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("INSERT INTO bot_meta (key, value) VALUES ('ref_week_end', $1) ON CONFLICT DO NOTHING", str(ref_week_end(now)))
            end = await conn.fetchval("SELECT value FROM bot_meta WHERE key = 'ref_week_end' FOR UPDATE")
            if now >= int(end):
                rows = await conn.fetch(
                    """
                    SELECT user_id, COALESCE(first_name, 'Manager') AS first_name, username, ref_count
                    FROM users
                    WHERE COALESCE(ref_count, 0) > 0 AND user_id != $1
                    ORDER BY ref_count DESC, user_id ASC
                    LIMIT 5
                    """,
                    ADMIN_ID,
                )
                if rows:
                    lines = ["🏆 <b>Haftalik TOP-5 referal yakunlandi!</b>\n"]
                    for i, r in enumerate(rows, start=1):
                        name = html_escape(f"@{r['username']}" if r["username"] else r["first_name"])
                        lines.append(f"{i}. {name} (<code>{r['user_id']}</code>) — <b>{r['ref_count']}</b> ref")
                    lines.append("\nReyting 0 dan boshlandi. Mukofot berish: <code>/token ID +500</code>")
                    await conn.execute(
                        "INSERT INTO bot_meta (key, value) VALUES ('ref_winners', $1) ON CONFLICT (key) DO UPDATE SET value = $1",
                        "\n".join(lines),
                    )
                await conn.execute("UPDATE users SET ref_count = 0 WHERE ref_count <> 0")
                await conn.execute("UPDATE bot_meta SET value = $1 WHERE key = 'ref_week_end'", str(ref_week_end(now)))
        winners = await conn.fetchval("SELECT value FROM bot_meta WHERE key = 'ref_winners'")
    if winners and ADMIN_ID:  # yuborilmasa bazada qoladi va keyingi daqiqada yana uriniladi
        await bot.send_message(ADMIN_ID, winners, parse_mode="HTML")
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM bot_meta WHERE key = 'ref_winners'")


async def ref_week_loop():
    while True:
        try:
            await close_ref_week()
        except Exception as e:
            print(f"Haftalik reyting: {e}")
        await asyncio.sleep(60)


@app.get("/")
async def root():
    return {"status": "ok", "app": "PackRush"}


BOT_USERNAME_CACHE = None

@app.get("/api/state")
async def api_state(first_name: str = "Manager", username: str = "", auth: dict = Depends(auth_user)):
    global BOT_USERNAME_CACHE
    user_id = auth["id"]
    first_name = auth["first_name"] or first_name
    username = auth["username"] or username
    ONLINE_SESSIONS[user_id] = time.time()
    start_sponsor_check(user_id)
    u = await get_or_create_user(user_id, username, first_name)
    if BOT_TOKEN and not BOT_USERNAME_CACHE:
        try:
            me = await asyncio.wait_for(bot.get_me(), timeout=3)
            BOT_USERNAME_CACHE = me.username
        except Exception:
            pass  # keyingi so'rovda yana uriniladi, taxminiy nom ishlatilmaydi
    bot_username = BOT_USERNAME_CACHE or ""
    now = int(time.time())
    last_d = u.get("last_daily") or 0
    streak = u.get("daily_streak") or 0
    if now - last_d > 172800 and last_d > 0:
        streak = 0
    next_day = (streak % 7) + 1
    next_daily_reward = next_day * 50

    inv = []
    sponsors = []
    ref_total = 0
    pity = {}
    free_case = None
    if db_pool:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM user_players WHERE user_id = $1 AND status = 'active' ORDER BY id DESC",
                user_id,
            )
            for r in rows:
                p_info = PLAYER_MAP.get(r["player_id"], {})
                inv.append({
                    "inv_id": r["id"],
                    "id": r["player_id"],
                    "name": r["player_name"],
                    "ovr": r["ovr"],
                    "pos": r["pos"],
                    "rarity": r["rarity"],
                    "value": r["value"],
                    "color": r["color"],
                    "img": p_info.get("img", ""),
                })
            ref_total = await conn.fetchval("SELECT COUNT(*) FROM users WHERE referred_by = $1", user_id) or 0
            if now < FREE_END:
                got = await conn.fetchval(
                    "SELECT player_id FROM free_packs WHERE user_id = $1 AND case_id = $2", user_id, FREE_CASE["id"]
                )
                free_case = {**FREE_CASE, "player": PLAYER_MAP.get(got)}  # player - shu odamga tushgan karta, ochmagan bo'lsa None
            pity = {r["case_id"]: r["cnt"] for r in await conn.fetch("SELECT case_id, cnt FROM pack_pity WHERE user_id = $1", user_id)}
            sp_rows = await conn.fetch("SELECT channel, reward FROM sponsor_channels")
            cl_rows = await conn.fetch("SELECT channel, taken FROM sponsor_claims WHERE user_id = $1", user_id)
            claimed_set = {x["channel"] for x in cl_rows if x["taken"] is None}
            returnable = {x["channel"]: x["taken"] for x in cl_rows if x["taken"] is not None}
            for s in sp_rows:
                sponsors.append({
                    "channel": s["channel"],
                    "reward": returnable.get(s["channel"], s["reward"]),
                    "claimed": s["channel"] in claimed_set,
                })

    return {
        "online": get_online_count(),
        "live_drops": LIVE_DROPS,
        "bulk": {"count": BULK_COUNT, "pay": BULK_PAY},
        "bot_username": bot_username,
        "ref_end": ref_week_end(now),
        "pity_every": PITY_EVERY,
        "sponsors": sponsors,
        "cases": list(CASES.values()),
        "free_case": free_case,
        "players": ALL_PLAYERS,
        "packages": TOKEN_PACKAGES,
        "coin_packages": COIN_PACKAGES,
        "me": {
            "user_id": u["user_id"],
            "tokens": u["tokens"],
            "days_passed": int((now - int(u["created_at"].timestamp())) // 86400) if u.get("created_at") else 0,
            "first_name": u.get("first_name") or first_name,
            "ref_count": u["ref_count"],
            "ref_total": ref_total,
            "daily_streak": streak,
            "next_day": next_day,
            "next_daily_reward": next_daily_reward,
            "can_daily": (now - last_d) >= 86400,
            "daily_in": max(0, 86400 - (now - last_d)),
            "inventory": inv,
            "pity": pity,
        },
    }


async def open_free_pack(user_id: int) -> dict:
    """Yangi yil packi: bepul, har odamga bir marta. Karta FREE_ODDS foizlari bilan tushadi."""
    if time.time() >= FREE_END:
        return {"error": "Yangi yil sovgʻasi tugagan"}
    if not db_pool:
        return {"error": "DB ulanmagan"}
    won = random.choices(FREE_CARDS, weights=FREE_ODDS, k=1)[0]
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            # Birinchi so'rovgina qator qo'sha oladi: ikki marta bosilsa ham karta bitta
            first = await conn.fetchval(
                "INSERT INTO free_packs (user_id, case_id, player_id) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING RETURNING user_id",
                user_id, FREE_CASE["id"], won["id"],
            )
            if not first:
                return {"error": "Siz bu sovgʻani allaqachon olgansiz"}
            await conn.execute(
                """
                INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                user_id, won["id"], won["name"], won["ovr"], won["pos"], won["rarity"], won["value"], won["color"],
            )
    record_drop([won])
    return {"player": won, "players": [won], "pity": 0}


@app.post("/api/open")
async def api_open(req: OpenReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    try:
        if req.case_id == FREE_CASE["id"]:
            await get_or_create_user(req.user_id)
            return await open_free_pack(req.user_id)
        case_obj = CASES.get(req.case_id)
        if not case_obj:
            return {"error": "Keys topilmadi"}
        if req.count not in (1, BULK_COUNT):
            return {"error": "Notoʻgʻri son"}
        cost = case_obj["price"] * (BULK_PAY if req.count == BULK_COUNT else 1)
        # Odatda tekshiruv ilova ochilganda tugagan bo'ladi. Telegram sekin javob bersa, pack uni ko'pi bilan 2 soniya kutadi
        check = start_sponsor_check(req.user_id)
        if check:
            await asyncio.wait([check], timeout=2)
            deducted = check.result() if check.done() and not check.cancelled() and not check.exception() else 0
            if deducted > 0:
                return {"error": f"⚠️ Homiy kanaldan chiqib ketganingiz uchun -{deducted} Token yechildi!"}
        if not db_pool:
            won_cards, pity = draw_cards(case_obj, req.count, 0)
        if db_pool:
            async with db_pool.acquire() as conn:
                async with conn.transaction():
                    updated = await conn.fetchrow(
                        "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2 AND COALESCE(tokens, 0) >= $1 RETURNING tokens",
                        cost,
                        req.user_id,
                    )
                    if not updated:
                        return {"error": "Token yetarli emas!"}
                    # Yuqoridagi UPDATE foydalanuvchi qatorini band qiladi: ikki so'rov hisobni buzolmaydi
                    pity = await conn.fetchval(
                        "SELECT cnt FROM pack_pity WHERE user_id = $1 AND case_id = $2", req.user_id, req.case_id
                    ) or 0
                    won_cards, pity = draw_cards(case_obj, req.count, pity)
                    await conn.execute(
                        "INSERT INTO pack_pity (user_id, case_id, cnt) VALUES ($1, $2, $3) ON CONFLICT (user_id, case_id) DO UPDATE SET cnt = $3",
                        req.user_id, req.case_id, pity,
                    )
                    # Hamma karta bazaga bitta borishda yoziladi
                    await conn.executemany(
                        """
                        INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        """,
                        [(req.user_id, c["id"], c["name"], c["ovr"], c["pos"], c["rarity"], c["value"], c["color"]) for c in won_cards],
                    )
        record_drop(won_cards)
        return {"player": won_cards[0], "players": won_cards, "pity": pity}
    except Exception as e:
        return {"error": f"Server xatosi: {str(e)}"}


@app.post("/api/sell")
async def api_sell(req: SellReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    if not db_pool:
        return {"error": "DB ulanmagan"}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """
                UPDATE user_players
                SET status = 'sold'
                WHERE id = $1 AND user_id = $2 AND status = 'active'
                RETURNING value
                """,
                req.inv_id,
                req.user_id,
            )
            if not row:
                return {"error": "Bu karta allaqachon sotilgan yoki topilmadi"}
            await conn.execute(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2",
                row["value"],
                req.user_id,
            )
    return {"ok": True}


@app.post("/api/sell_all")
async def api_sell_all(auth: dict = Depends(auth_user)):
    """Odamning hamma faol kartalarini bitta amalda sotadi. Ikki marta bosilsa, ikkinchisida sotiladigan karta qolmaydi."""
    if not db_pool:
        return {"error": "DB ulanmagan"}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            rows = await conn.fetch(
                "UPDATE user_players SET status = 'sold' WHERE user_id = $1 AND status = 'active' RETURNING value",
                auth["id"],
            )
            if not rows:
                return {"error": "Sotiladigan karta yoʻq"}
            total = sum(r["value"] or 0 for r in rows)
            await conn.execute(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2",
                total, auth["id"],
            )
    return {"message": f"✅ {len(rows)} ta karta sotildi: +{total} Token"}


PENALTY_SAVE_CHANCE = 0.31


def penalty_keeper(zone: int) -> int:
    """Darvozabon qaysi nuqtaga sakraydi. Ushlash ehtimoli 15 nuqtaning hammasida bir xil."""
    if random.random() < PENALTY_SAVE_CHANCE:
        return zone
    col = zone % 5
    far_cols = (0, 4) if col == 2 else (2, 3, 4) if col < 2 else (0, 1, 2)
    row = 0 if zone == 12 else random.randrange(3)  # pastki markaz: oyog'i to'pni to'sib qolmasin
    return row * 5 + random.choice(far_cols)


@app.post("/api/daily")
async def api_daily(req: DailyReq, auth: dict = Depends(auth_user)):
    """Kunlik bonus penalti orqali: gol - to'liq bonus, darvozabon ushlasa - yarmi. Seriya ikkalasida ham davom etadi."""
    req.user_id = auth["id"]
    if not 0 <= req.zone < 15:
        return {"error": "Notoʻgʻri son"}
    if not db_pool:
        return {"error": "DB ulanmagan"}
    now = int(time.time())
    keeper = penalty_keeper(req.zone)
    goal = keeper != req.zone
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow("SELECT last_daily, daily_streak FROM users WHERE user_id = $1 FOR UPDATE", req.user_id)
            if not row:
                return {"error": "Foydalanuvchi topilmadi"}
            last_d = row["last_daily"] or 0
            if now - last_d < 86400:
                rem_h = max(1, int((86400 - (now - last_d)) // 3600))
                return {"error": f"Keyingi kunlik bonusga {rem_h} soat bor!"}
            old_streak = row["daily_streak"] or 0
            new_streak = 1 if (last_d > 0 and (now - last_d) > 172800) else (old_streak % 7) + 1
            reward = new_streak * 50 if goal else new_streak * 25
            await conn.execute(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1, last_daily = $2, daily_streak = $3 WHERE user_id = $4",
                reward, now, new_streak, req.user_id,
            )
    return {
        "goal": goal, "keeper": keeper, "reward": reward,
        "message": f"🔥 {new_streak}-kunlik seriya! +{reward} Token qoʻshildi!",
    }


@app.post("/api/sponsor_check")
async def api_sponsor_check(req: SponsorCheckReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    if not db_pool:
        return {"error": "DB ulanmagan"}
    ch = req.channel.strip()
    async with db_pool.acquire() as conn:
        sp = await conn.fetchrow("SELECT * FROM sponsor_channels WHERE channel = $1", ch)
        if not sp:
            return {"error": "Kanal topilmadi"}
        claimed = await conn.fetchrow("SELECT 1 FROM sponsor_claims WHERE user_id = $1 AND channel = $2 AND taken IS NULL", req.user_id, ch)
        if claimed:
            return {"error": "Siz bu kanal uchun bonus olgansiz!"}
    try:
        member = await bot.get_chat_member(chat_id=ch, user_id=req.user_id)
        if member.status in ("left", "kicked", "restricted"):
            return {"error": f"Avval {ch} kanaliga obuna boʻling!"}
    except Exception:
        return {"error": f"Avval {ch} kanaliga obuna boʻling (yoki bot kanalda admin emas)."}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            old = await conn.fetchrow("SELECT taken FROM sponsor_claims WHERE user_id = $1 AND channel = $2 FOR UPDATE", req.user_id, ch)
            if old:
                if old["taken"] is None:
                    return {"error": "Siz bu kanal uchun bonus olgansiz!"}
                # Qaytib kelgan foydalanuvchi: faqat qaytarib olingan miqdor beriladi
                reward = old["taken"]
                await conn.execute("UPDATE sponsor_claims SET taken = NULL WHERE user_id = $1 AND channel = $2", req.user_id, ch)
            else:
                reward = sp["reward"] or 250
                ins = await conn.fetchrow(
                    "INSERT INTO sponsor_claims (user_id, channel) VALUES ($1, $2) ON CONFLICT DO NOTHING RETURNING channel",
                    req.user_id, ch,
                )
                if not ins:
                    return {"error": "Siz bu kanal uchun bonus olgansiz!"}
            await conn.execute(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2",
                reward, req.user_id,
            )
    return {"message": f"✅ Obuna tasdiqlandi! +{reward} Token qoʻshildi!"}


@app.post("/api/promo")
async def api_promo(req: PromoReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    if not db_pool:
        return {"error": "DB ulanmagan"}
    code = req.code.strip().upper()
    try:
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                p = await conn.fetchrow(
                    "UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = $1 AND uses_left > 0 RETURNING reward",
                    code,
                )
                if not p:
                    return {"error": "Promokod yaroqsiz yoki tugagan"}
                ins = await conn.fetchrow(
                    "INSERT INTO promo_uses (user_id, code) VALUES ($1, $2) ON CONFLICT DO NOTHING RETURNING code",
                    req.user_id, code,
                )
                if not ins:
                    raise ValueError("already_used")
                await conn.execute(
                    "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2",
                    p["reward"], req.user_id,
                )
        return {"message": f"✅ +{p['reward']} Token qoʻshildi!"}
    except ValueError:
        return {"error": "Siz bu promokoddan foydalangansiz"}
        await conn.execute("INSERT INTO promo_uses (user_id, code) VALUES ($1, $2)", req.user_id, code)
        await conn.execute("UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = $1", code)
        await conn.execute("UPDATE users SET tokens = tokens + $1 WHERE user_id = $2", p["reward"], req.user_id)
    return {"message": f"✅ +{p['reward']} Token qoʻshildi!"}
# Battle'da bot shuncha ehtimol bilan yutadi, qolganida odam yutadi. Durang bo'lmaydi
BATTLE_BOT_WIN = 0.65


def battle_cards(case_obj: dict, won: bool) -> tuple[dict, dict]:
    """Narxi har xil ikkita karta tanlaydi: qimmatrog'i yutgan tomonga tushadi. (odamniki, botniki) qaytadi."""
    for _ in range(200):
        a, b = pick_card(case_obj), pick_card(case_obj)
        if a["value"] != b["value"]:
            break
    high, low = (a, b) if a["value"] > b["value"] else (b, a)
    return (high, low) if won else (low, high)


@app.post("/api/battle")
async def api_battle(req: BattleReq, auth: dict = Depends(auth_user)):
    """Qimmatroq karta kimga tushsa, ikkala kartani ham o'sha oladi."""
    req.user_id = auth["id"]
    case_obj = CASES.get(req.case_id)
    if not case_obj:
        return {"error": "Keys topilmadi"}
    await get_or_create_user(req.user_id)
    won = random.random() >= BATTLE_BOT_WIN
    user_p, bot_p = battle_cards(case_obj, won)
    prizes = [user_p, bot_p] if won else []
    if db_pool:
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                updated = await conn.fetchrow(
                    "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2 AND COALESCE(tokens, 0) >= $1 RETURNING tokens",
                    case_obj["price"], req.user_id,
                )
                if not updated:
                    return {"error": "Token yetarli emas!"}
                for p in prizes:
                    await conn.execute(
                        """
                        INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        """,
                        req.user_id, p["id"], p["name"], p["ovr"], p["pos"], p["rarity"], p["value"], p["color"],
                    )
    record_drop(prizes)
    return {"user_player": user_p, "bot_player": bot_p, "won": won}


@app.post("/api/invoice")
async def api_invoice(req: InvoiceReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    pkg = next((x for x in TOKEN_PACKAGES if x["id"] == req.package_id), None)
    if not pkg:
        return {"error": "Paket topilmadi"}
    if not BOT_TOKEN:
        return {"error": "BOT_TOKEN sozlanmagan"}
    try:
        link = await bot.create_invoice_link(
            title=f"{pkg['tokens']} PackRush Token",
            description=f"PackRush eFootball hisobini {pkg['tokens']} tokenga toʻldirish",
            payload=f"tokens:{req.user_id}:{pkg['tokens']}",
            provider_token="",
            currency="XTR",
            prices=[types.LabeledPrice(label=f"{pkg['tokens']} Token", amount=pkg["stars"])],
        )
    except Exception as e:
        print(f"Stars havolasi ochilmadi: {e}")
        return {"error": "Toʻlov oynasi ochilmadi. Birozdan keyin qayta urinib koʻring."}
    return {"invoice_link": link}
# Profil rasmlari xotirada: {user_id: (qachongacha, rasm yoki None)}. Har ochilishda Telegram'dan qayta so'ralmaydi
AVATARS: dict[int, tuple[float, bytes | None]] = {}
AVATAR_LIMIT = 300


async def load_avatar(user_id: int) -> bytes | None:
    """Odamning Telegram'dagi hozirgi profil rasmi. Rasm yo'q yoki maxfiylik sozlamasi bilan yopilgan bo'lsa None."""
    photos = await bot.get_user_profile_photos(user_id, limit=1, request_timeout=10)
    if not photos.photos:
        return None
    sizes = sorted(photos.photos[0], key=lambda p: p.width)
    size = next((p for p in sizes if p.width >= 200), sizes[-1])
    file = await bot.get_file(size.file_id, request_timeout=10)
    data = await bot.download_file(file.file_path, timeout=10)
    return data.read() if data else None


@app.get("/api/avatar")
async def api_avatar(auth: dict = Depends(auth_user)):
    """Faqat o'z rasmini beradi. Pastki tugmadan kirganda Telegram rasmni ilovaga o'zi bermaydi."""
    now = time.time()
    until, image = AVATARS.get(auth["id"], (0, None))
    if until < now:
        try:
            image = await load_avatar(auth["id"])
            keep = 3600
        except Exception as e:
            print(f"Profil rasmini olishda xato: {type(e).__name__}")
            keep = 60  # eski rasm bo'lsa u turadi, bir daqiqadan keyin qayta uriniladi
        AVATARS.pop(auth["id"], None)
        while len(AVATARS) >= AVATAR_LIMIT:
            AVATARS.pop(next(iter(AVATARS)))
        AVATARS[auth["id"]] = (now + keep, image)
    if not image:
        return Response(status_code=204)
    return Response(content=image, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.get("/api/my_refs")
async def api_my_refs(auth: dict = Depends(auth_user)):
    """Foydalanuvchining o'zi taklif qilgan odamlar (oxirgi 50 ta)."""
    if not db_pool:
        return {"refs": []}
    async with db_pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT first_name, created_at FROM users WHERE referred_by = $1 ORDER BY created_at DESC LIMIT 50",
            auth["id"],
        )
    return {"refs": [
        {
            "first_name": r["first_name"] or "Manager",
            "date": r["created_at"].strftime("%d.%m.%Y") if r["created_at"] else "",
        }
        for r in rows
    ]}


@app.get("/api/ref_top")
async def api_ref_top():
    if not db_pool:
        return {"top": []}
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id,
                   COALESCE(first_name, 'Manager') AS first_name,
                   username,
                   COALESCE(ref_count, 0) AS ref_count
            FROM users
            WHERE COALESCE(ref_count, 0) > 0
              AND user_id != $1
            ORDER BY ref_count DESC, user_id ASC
            LIMIT 5
        """, ADMIN_ID)
    return {
        "top": [
            {
                "user_id": r["user_id"],
                "first_name": r["first_name"],
                "username": r["username"] or "",
                "ref_count": int(r["ref_count"] or 0),
            }
            for r in rows
        ]
    }
@app.post("/api/exchange-coins")
async def api_exchange_coins(req: ExchangeCoinReq, auth: dict = Depends(auth_user)):
    req.user_id = auth["id"]
    pkg = next((x for x in COIN_PACKAGES if x["id"] == req.package_id), None)
    if not pkg:
        return {"error": "Paket topilmadi"}
    ef_id = (req.efootball_id or "").strip()[:40]
    if not ef_id:
        return {"error": "eFootball ID ni kiriting!"}
    if not db_pool:
        return {"error": "DB ulanmagan"}
    if not ADMIN_ID:
        return {"error": "Coin almashtirish vaqtincha ishlamayapti"}
    await get_or_create_user(req.user_id, auth["username"], auth["first_name"])
    req_tokens = pkg["tokens_required"]
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            # FOR UPDATE: bir vaqtda kelgan ikki so'rov cheklovni aylanib o'tolmaydi
            u = await conn.fetchrow(
                """
                SELECT first_name, COALESCE(tokens, 0) AS tokens,
                       COALESCE(FLOOR(EXTRACT(EPOCH FROM (LOCALTIMESTAMP - created_at)) / 86400), 0)::INT AS days
                FROM users WHERE user_id = $1 FOR UPDATE
                """,
                req.user_id,
            )
            if u["days"] < 7:
                return {"error": f"Coin chiqarish uchun botga kirganingizga 7 kun to‘lishi kerak. Yana {7 - u['days']} kun qoldi!"}
            recent = await conn.fetchval(
                """
                SELECT 1 FROM coin_withdrawals
                WHERE user_id = $1 AND created_at > LOCALTIMESTAMP - INTERVAL '7 days'
                  AND COALESCE(status, 'pending') <> 'rejected'
                LIMIT 1
                """,
                req.user_id,
            )
            if recent:
                return {"error": "Haftasiga faqat 1 marta coin chiqarish mumkin!"}
            if u["tokens"] < req_tokens:
                return {"error": f"Token yetarli emas! Kerak: {req_tokens:,} Token."}
            await conn.execute("UPDATE users SET tokens = tokens - $1 WHERE user_id = $2", req_tokens, req.user_id)
            wid = await conn.fetchval(
                """
                INSERT INTO coin_withdrawals (user_id, package_id, coins, tokens_spent, efootball_id)
                VALUES ($1, $2, $3, $4, $5) RETURNING id
                """,
                req.user_id, pkg["id"], pkg["coins"], req_tokens, ef_id,
            )
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Coin tushirildi", callback_data=f"ok_coin:{req.user_id}:{pkg['coins']}:{wid}"),
        InlineKeyboardButton(text="❌ Qaytarish", callback_data=f"rej_coin:{req.user_id}:{req_tokens}:{wid}"),
    ]])
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🪙 <b>Yangi eFootball Coin soʻrovi!</b>\n\n"
            f"👤 User: {html_escape(u['first_name'] or 'Manager')} (<code>{req.user_id}</code>)\n"
            f"🎮 eFootball ID: <code>{html_escape(ef_id)}</code>\n"
            f"💎 Paket: <b>{pkg['title']}</b>\n"
            f"🔥 Yechildi: <b>{req_tokens:,} Token</b>\n"
            f"📅 Botdagi staji: <b>{u['days']} kun</b>",
            parse_mode="HTML",
            reply_markup=kb,
        )
    except Exception as e:
        # Admin xabarni olmadi: so'rov yo'qolib ketmasligi uchun token qaytariladi
        print(f"Coin so'rovi adminga yuborilmadi: {e}")
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute("UPDATE coin_withdrawals SET status = 'rejected' WHERE id = $1", wid)
                await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2", req_tokens, req.user_id)
        return {"error": "Coin almashtirish vaqtincha ishlamayapti"}
    return {"ok": True, "message": f"✅ {pkg['title']} uchun soʻrov yuborildi! Tez orada hisobingizga tushiriladi."}


@dp.callback_query(F.data.startswith("ok_coin:"))
async def approve_coin_exchange(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split(":")
    uid, coins = int(parts[1]), int(parts[2])
    wid = int(parts[3]) if len(parts) > 3 else None
    if await run_admin_action(call, uid, withdrawal_id=wid, status="done"):
        await finish_admin_action(
            call, "✅ <b>COIN TUSHIRILDI!</b>", uid,
            f"🎉 Tabriklaymiz! Hisobingizga <b>{coins} eFootball Coins</b> muvaffaqiyatli oʻtkazildi!", "Tasdiqlandi!",
        )


@dp.callback_query(F.data.startswith("rej_coin:"))
async def reject_coin_exchange(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    parts = call.data.split(":")
    uid, tok = int(parts[1]), int(parts[2])
    wid = int(parts[3]) if len(parts) > 3 else None
    if await run_admin_action(call, uid, tokens=tok, withdrawal_id=wid, status="rejected"):
        await finish_admin_action(
            call, "❌ <b>BEKOR QILINDI (Token qaytarildi)</b>", uid,
            f"❌ eFootball Coin soʻrovingiz bekor qilindi va <b>{tok:,} Token</b> hisobingizga qaytarildi.", "Bekor qilindi",
        )


@app.get("/app", response_class=HTMLResponse)
async def serve_app():
    return build_mini_app_html()


def build_mini_app_html() -> str:
    return """<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>PackRush — eFootball Arena</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600;700&family=Unbounded:wght@600;700&display=swap" rel="stylesheet">
<style>
/* ===== ASOSIY RANGLAR ===== */
@property --glow { syntax: "<color>"; inherits: false; initial-value: #2b3a55; }
:root {
  --bg: #0a0b0e;
  --raise: #14161b;
  --line: rgba(255, 255, 255, 0.09);
  --text: #f4f5f2;
  --muted: #959aa5;
  --token: #ffc940;
  --ok: #4fd68a;
  --bad: #ff6b6b;
  --w: clamp(158px, 49vw, 206px);
  --naqsh: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 736 1308' preserveAspectRatio='xMidYMid slice' fill='none' stroke='%23fff' stroke-linecap='round'%3E%3Cpath stroke-width='8.5' d='M2 50q21-6 38-8q16-2 32-2q15 0 28 2q12 2 27 8q15 6 25 13q11 6 22 15q11 9 21 20q11 11 21 24q10 13 20 30q11 17 18 29q6 12 11 25q5 13 7 23q3 10 7 39q4 30 7 41q2 11 6 21q4 9 8 15q4 6 9 10q5 5 11 8q5 3 13 5q8 2 19 2q12 0 42-6q30-5 48-4q17 0 28 4q10 3 16 7q7 4 13 10q6 6 9 12q4 6 6 15q3 10 3 20q0 9-5 26q-4 17-10 29q-7 12-18 26q-10 15-22 26q-11 12-24 22q-13 10-28 18q-14 9-22 14q-7 6-12 12q-5 6-5 11q-1 4 3 9q4 6 10 9q5 3 32 10q27 6 40 13q13 6 22 14q10 8 18 21q9 13 13 32q5 18 5 32q0 15-4 36q-3 20-16 60q-13 40-13 52q0 12 5 23q4 12 11 21q7 9 20 20q13 12 61 44q47 31 63 44q16 12 29 27q13 14 16 18q2 4 3 12q2 8-13 51q-14 44-18 50q-3 7-11 13q-7 6-33 14q-26 8-40 15q-13 6-23 13q-10 7-40 41M2 557q24 4 42 11q18 8 37 20q20 12 43 31q24 18 31 22q7 4 17 6q10 2 17 0q7-3 12-7q6-5 13-18q8-13 18-46q11-32 14-50q4-18 4-28q0-10-3-24q-3-15-19-60q-16-45-18-64q-2-19-2-48q-1-28-3-43q-2-15-4-23q-2-8-7-20q-6-13-12-22q-6-9-15-19q-9-10-20-18q-11-9-19-12q-8-4-18-5q-9 0-17 4q-8 4-11 9q-4 4-9 13q-5 9-8 22q-3 12-5 56q-1 43-5 60q-3 16-7 23q-4 7-9 11q-5 5-13 7q-8 3-23 3M2 953q21 8 30 10q10 2 18 1q8 0 14-3q7-2 13-8q6-5 11-12q5-7 19-35q13-28 23-42q10-15 20-22q10-8 19-12q8-4 16-6q7-2 18-4q11-1 27 0q16 0 26 2q11 2 21 6q10 3 20 9q10 5 17 12q8 6 11 9q3 4 8 16q6 11 5 17q-1 6-4 13q-3 6-12 14q-8 9-19 16q-11 7-57 33q-46 26-70 37q-24 11-41 21q-17 10-25 19q-9 8-22 30q-14 21-22 30q-8 9-18 16q-9 6-46 22M190 0q9 2 16 9q7 7 33 38q25 32 34 41q9 10 17 15q7 6 16 9q10 3 16 2q6-1 11-4q5-2 11-8q6-5 11-16q5-10 5-18q0-8-4-15q-3-8-12-16q-8-9-27-21q-18-11-34-16M422 0q81 5 91 6q10 2 19 5q8 2 15 6q7 3 13 9q6 5 10 12q4 7 6 18q3 10 3 18q0 9-3 21q-3 12-7 18q-3 7-7 9q-3 3-7 4q-4 1-7 0q-4 0-30-9q-26-9-36-9q-11 0-20 3q-10 2-16 6q-7 3-13 8q-6 5-14 16q-8 11-9 16q-2 5-2 13q0 9 4 16q3 8 10 13q6 6 12 8q6 3 12 4q6 1 16 0q10-1 18-4q8-2 23-11q15-9 30-24q16-14 21-18q6-3 10-3q3 0 34 17q30 16 48 22q19 6 36 8q17 2 25 0q8-1 26-8M660 1303q0-15 2-25q1-11 4-17q3-6 7-8q4-3 11-3q8 0 17 4q10 4 20 13q11 8 14 16M733 234q-36 8-69 12q-33 5-43 8q-10 2-17 5q-6 3-12 7q-6 4-10 9q-5 5-7 11q-3 6-3 16q0 10 8 36q7 26 12 48q4 21 4 36q0 16-8 55q-7 39-8 51q0 12 0 22q1 11 6 24q5 14 12 25q6 11 14 19q7 9 16 15q9 7 16 9q8 2 15 1q7-1 17-4q9-3 32-15q24-12 25-14'/%3E%3Cpath stroke-width='3.6' d='M0 105q9-17 16-23q7-7 15-11q8-5 19-8q11-3 27-3q16-1 24 0q8 2 19 6q10 3 19 8q9 5 21 14q12 8 23 19q11 11 24 28q13 17 20 30q7 13 17 36q10 23 16 65q6 42 9 56q3 15 9 28q6 14 14 24q8 10 14 14q7 5 12 8q5 2 14 3q9 2 20 1q11-1 45-8q34-8 49-8q15 1 21 3q6 2 11 6q5 3 9 12q5 8 6 19q1 10 0 18q-1 8-3 15q-2 7-8 17q-5 10-14 19q-8 10-22 20q-13 10-31 19q-18 10-33 16q-16 7-28 15q-13 9-21 19q-8 10-13 19q-4 9-4 15q-1 6 0 10q1 5 6 12q4 8 8 12q4 4 11 7q6 4 16 6q10 3 43 7q32 5 43 9q11 3 17 7q6 3 12 9q7 6 11 14q5 8 7 17q3 9 4 19q1 10 0 23q-1 12-4 23q-2 11-8 25q-6 13-10 20q-5 8-11 14q-6 7-14 12q-7 5-11 6q-4 1-11 1q-7 0-11-1q-5-1-15-7q-10-5-36-25q-27-19-49-31q-22-12-40-17q-18-5-50-10q-31-4-43-8q-12-3-19-6q-6-4-12-8q-7-5-11-10q-5-5-27-36q-21-32-35-46q-13-14-21-20q-9-6-16-10q-8-4-15-6q-7-3-25-6M0 217q24-82 29-92q4-10 11-18q6-9 15-14q9-6 17-8q9-2 21-1q12 0 25 4q13 4 27 13q14 9 26 21q12 11 23 26q12 15 19 28q8 14 12 26q5 11 8 24q4 14 7 33q3 19 6 45q2 26 6 41q3 15 10 32q8 17 17 31q10 13 21 22q12 10 20 13q8 4 15 5q7 1 17-1q10-1 30-11q21-9 30-11q8-2 17-1q9 0 14 4q5 3 6 8q2 4 1 11q0 7-3 12q-2 5-8 11q-5 6-17 13q-12 7-40 15q-27 9-38 17q-11 7-19 16q-9 8-17 19q-7 11-14 24q-7 13-10 24q-4 11-6 24q-1 12 1 21q1 9 4 15q3 7 7 12q4 6 10 10q5 4 11 7q5 3 14 5q8 2 38 4q30 1 41 2q11 2 18 4q7 2 14 6q8 4 14 10q6 6 9 13q4 6 6 15q2 8 2 18q0 10-1 16q-1 6-4 13q-3 8-7 13q-3 5-8 9q-5 5-12 8q-7 4-13 5q-5 1-14 0q-10-1-20-5q-9-4-46-27q-37-23-52-30q-14-7-25-10q-11-3-35-8q-25-4-37-9q-12-4-19-9q-8-4-16-11q-9-7-34-36q-26-28-43-43q-17-16-31-23q-14-8-49-17M0 402q31 2 41-1q10-3 20-10q10-7 19-19q9-12 13-21q4-9 5-19q2-9-2-48q-4-38-4-46q0-7 2-17q1-10 5-17q3-7 8-11q5-5 11-7q6-2 11-1q5 1 11 5q7 3 13 9q6 6 10 12q4 6 7 15q4 8 6 22q3 14 3 28q0 13-1 30q-2 16-1 33q1 17 4 28q2 11 15 49q14 37 16 54q3 17 2 30q0 12-5 30q-4 19-12 32q-8 13-13 17q-4 4-10 7q-6 3-12 3q-7 0-14-2q-8-2-34-19q-26-18-42-26q-17-9-33-14q-16-5-38-8M0 639q19 5 26 9q8 3 15 8q7 4 17 14q11 10 18 20q7 10 11 17q4 7 13 34q10 27 14 33q4 6 10 10q5 5 16 8q10 3 34 4q23 0 46 2q23 2 40 6q16 3 24 6q9 3 23 10q14 7 25 16q12 8 22 19q11 11 17 21q6 10 6 15q0 5-3 11q-3 7-5 11q-2 4-6 7q-4 4-12 9q-7 6-36 21q-29 15-54 31q-25 15-44 29q-19 14-35 29q-17 14-25 25q-9 11-14 21q-6 10-9 20q-4 10-7 24q-3 14-7 20q-4 6-7 7q-2 2-13 4q-10 3-99 8M0 660q25 9 31 12q6 4 11 10q6 5 12 16q7 11 9 23q3 12 3 19q0 7-1 12q-1 4-4 9q-3 6-7 9q-3 4-15 10q-11 7-38 14M0 768q15-8 20-13q6-5 9-10q3-4 4-9q2-5 1-12q0-8-4-15q-3-7-9-13q-5-6-20-14M0 923q26 0 33-2q7-2 13-6q5-3 13-13q8-9 12-24q5-14 4-24q0-9-2-12q-1-4-5-8q-3-4-18-7q-16-3-49-2M0 974q22 14 29 21q7 6 13 17q7 11 8 16q1 4 1 12q0 7-2 14q-1 8-7 20q-5 11-14 22q-9 10-26 22M0 1009q9 16 10 23q2 6 1 18q0 11-2 17q-2 6-9 17M0 1219q29 11 61 30q32 19 40 22q8 3 19 5q12 3 33 4q21 1 38-1q17-2 31-6q15-3 32-11q17-7 24-14q8-6 11-10q3-5 4-9q1-4 1-12q-1-8-4-15q-3-8-7-13q-3-6-9-13q-6-7-22-22q-16-16-23-26q-7-11-8-25q-2-14 1-25q3-12 9-22q5-10 13-19q8-10 17-17q8-8 20-15q12-8 23-13q11-5 35-12q24-8 29-9q4-1 16-1q12 1 26 5q15 4 26 10q12 5 36 22q25 17 52 41q27 23 34 34q8 10 13 23q5 13 6 21q1 8 1 14q-1 6-6 19q-4 13-10 21q-6 8-38 41q-32 33-40 45q-7 11-20 40M0 1251q12 7 19 14q8 7 14 15q6 8 14 27M1 14q20 4 46 4q26 0 45 3q18 2 32 7q14 5 24 10q9 5 20 13q12 8 21 16q9 7 26 26q17 19 42 53q24 34 29 44q4 11 6 23q3 12 7 21q3 8 5 24q1 16 4 28q2 11 8 22q5 11 13 18q7 7 16 10q9 3 21 3q12 0 36-5q25-4 42-4q17 0 28 3q11 3 20 8q9 5 17 13q8 7 13 14q4 6 8 14q4 8 6 17q2 9 2 22q1 13 0 22q-2 9-7 23q-4 14-27 58q-22 44-24 56q-3 13 0 24q3 10 24 38q21 28 28 46q7 18 8 24q1 7 0 24q0 17-8 64q-7 47-8 62q0 16 2 25q1 9 4 17q2 7 11 19q8 12 16 18q8 6 17 11q10 6 19 9q9 4 21 7q13 3 24 4q11 2 20 2q9 0 16-2q6-1 12-5q6-4 8-11q3-6 2-16q0-11-3-26q-3-15-1-34q1-19 6-38q5-19 37-103M1 285q10-8 13-14q4-6 7-17q3-11 10-50q7-39 12-50q4-12 10-20q5-8 15-15q9-8 18-11q10-3 22-2q11 1 25 9q15 7 30 22q16 15 24 27q8 11 17 29q10 17 15 38q5 21 7 59q3 37 6 53q2 16 8 33q5 16 23 51q18 35 21 47q4 13 4 24q0 10-2 18q-1 7-18 55q-17 48-20 81q-3 33-5 37q-1 4-6 9q-4 5-11 6q-6 2-16 2q-10 0-24-5q-13-5-25-14q-13-9-37-33q-25-24-45-38q-19-14-32-20q-13-7-46-13M1 1190q40 6 51 10q11 4 42 19q32 15 46 18q15 4 36 4q22 0 30-2q9-2 14-5q5-2 9-6q4-3 6-7q2-4 1-13q0-10-5-18q-4-8-21-28q-18-19-22-26q-4-7-5-13q-2-6-3-13q0-8 2-16q1-8 8-21q6-13 15-25q9-12 20-22q10-11 32-26q21-15 39-24q17-9 51-22q34-14 43-16q10-3 18-4q7 0 16 3q8 2 17 7q9 5 31 23q21 18 66 50q44 33 50 39q5 5 12 14q7 10 14 23q8 13 10 20q2 7 2 14q0 7-2 17q-2 11-6 21q-4 11-8 17q-4 6-13 15q-8 9-32 27q-24 18-34 27q-10 9-20 22q-11 13-22 33M61 0q36 2 51 5q15 3 26 7q10 4 26 13q16 9 27 19q12 9 23 21q12 11 53 61q41 49 49 56q8 7 14 9q6 3 10 3q3 0 5-2q3-2 11-18q7-16 14-26q6-11 13-20q7-9 22-25q15-16 19-23q5-6 7-12q3-6 3-10q0-5-1-8q-2-3-7-9q-6-6-15-12q-9-6-55-29M185 1307q73-17 88-23q15-5 29-14q14-8 22-17q8-9 11-18q3-9 3-16q-1-7-3-13q-2-6-11-18q-8-11-34-36q-26-24-32-35q-6-10-8-20q-2-10 0-19q1-9 5-17q3-8 9-16q6-9 12-15q6-6 22-16q15-10 26-14q10-4 20-6q10-2 22-2q13 0 24 3q12 2 20 5q8 3 24 12q16 9 32 22q16 12 32 27q16 15 24 26q7 10 12 21q5 11 5 23q1 12-3 24q-5 12-12 22q-7 10-24 27q-16 17-26 30q-10 13-18 28q-8 16-17 45M290 1307q64-21 72-22q8-2 13-1q5 0 9 2q5 2 7 6q3 4 5 14M545 1307q14-11 25-15q10-4 20-1q10 3 13 5q4 2 11 11M602 0q12 42 16 76q4 35 7 46q3 11 8 20q5 9 14 17q9 8 19 12q10 4 16 5q5 1 17 1q12 0 36-5M638 1q0 21 4 55q4 35 6 42q1 8 6 20q5 13 13 22q8 9 18 13q9 5 23 5q13 1 26-3M679 0q-7 20-7 32q-1 13 2 29q2 16 6 27q3 12 8 18q4 7 12 13q8 6 12 7q4 1 23-1M719 3q-6 8-9 17q-4 8-4 19q0 11 2 17q2 6 6 11q4 5 8 7q4 2 12 2M733 641q-13 9-20 18q-8 8-15 19q-7 12-22 40q-14 28-23 40q-10 13-15 17q-6 4-11 4q-5 1-8-1q-4-1-7-5q-3-4-5-13q-3-10-5-32q-1-22-4-36q-2-14-9-31q-6-17-18-39q-12-22-16-34q-4-13-4-28q0-16 2-26q2-11 12-45q10-34 11-45q2-11 2-24q0-13-2-23q-1-10-5-21q-3-12-15-38q-12-25-16-37q-4-12-2-21q1-9 5-15q3-7 9-12q5-5 14-9q8-5 20-8q11-3 20-4q10-1 48-2q37 0 80-10M734 249q-72 17-87 23q-15 7-20 10q-6 4-10 9q-4 4-7 10q-3 5-4 11q-2 6-2 13q0 7 8 47q7 39 8 55q0 16-3 53q-3 37-2 44q1 8 4 16q3 9 9 17q5 8 10 13q5 6 16 9q10 4 25 5q15 2 28 0q13-1 27-5M734 267q-52 17-65 24q-13 7-18 13q-6 5-9 9q-2 4-6 15q-3 12-2 20q0 8 8 46q8 38 10 64q3 26 7 40q5 14 9 20q4 6 14 12q10 7 22 9q12 3 30 2M734 285q-28 10-42 19q-13 8-18 14q-5 5-7 10q-3 5-4 16q-2 10 6 33q8 24 15 36q6 13 11 19q4 6 8 10q4 4 8 5q3 2 8 2q5 0 16-10M735 205q-19 5-31 7q-12 1-30 0q-18 0-46-4q-29-5-46-4q-16 1-24 4q-8 2-17 7q-9 4-37 22q-27 18-32 20q-6 3-13 4q-7 2-15 1q-8 0-18-4q-10-3-21-10q-12-7-25-16q-14-10-22-13q-8-3-10-1q-2 1-4 4q-2 4-4 16q-2 12-2 19q1 7 4 15q2 8 6 13q3 5 9 9q6 5 13 6q7 2 14 2q8-1 34-8q26-8 34-6q8 1 17 6q9 4 21 13q13 9 22 17q9 9 17 20q9 11 14 22q6 10 10 26q4 15 4 30q0 15-4 30q-3 16-17 52q-14 36-17 55q-3 19-2 27q1 7 4 16q2 8 16 34q14 26 19 42q5 17 6 26q1 8 1 32q0 23-3 59q-2 36 1 51q2 16 7 26q5 9 14 15q9 6 18 6q9 1 17-3q9-3 16-10q7-7 18-24q11-18 21-38q11-19 18-35q8-16 18-42q10-26 27-60M735 1097l0 15M80 458q-2 5-2 11q0 6 6 15q5 9 12 16q7 7 17 13q10 6 15 7q6 2 16 1q9 0 14-4q5-3 9-9q4-7 6-16q2-10 1-20q0-9-2-16q-1-6-8-19q-7-14-15-20q-8-6-12-7q-4-1-7 0q-3 0-14 7q-12 7-20 16q-8 8-11 14q-4 6-5 11zM137 918q-4 15-4 26q0 12 6 19q5 7 11 9q6 2 15 2q9 0 19-3q11-2 26-8q14-6 34-16q19-10 32-19q14-8 20-14q6-6 8-10q3-4 4-8q1-4 0-11q0-7-3-12q-2-5-7-10q-5-6-16-12q-10-6-21-8q-11-3-22-3q-11 0-21 2q-11 2-23 7q-12 5-19 11q-8 5-13 11q-6 6-14 20q-8 13-12 27zM203 898q-3 7-1 11q1 5 4 6q2 2 9 2q7 1 13-1q6-1 11-4q5-2 10-7q6-5 7-9q2-4 1-8q0-4-2-6q-2-3-6-4q-4-2-9-2q-6 0-11 2q-5 1-10 4q-5 2-9 6q-4 3-7 10zM283 1066q-2 5-2 12q0 7 2 12q1 6 8 17q7 11 17 20q10 9 35 28q24 19 41 29q17 10 23 11q6 2 11 2q6 0 14-2q9-2 14-5q5-2 15-10q10-8 17-19q7-10 9-17q2-7 2-16q0-9-2-16q-2-6-9-18q-7-12-18-23q-10-11-19-18q-8-7-19-14q-11-7-23-13q-12-6-20-7q-8-2-13-2q-6 0-23 4q-17 3-26 8q-9 5-16 11q-7 5-12 13q-5 8-6 13zM337 737q-4 6-3 11q0 4 8 13q7 9 19 18q12 9 19 11q6 3 10 4q5 1 14 1q8 0 12-1q4-1 9-5q5-4 8-11q3-6 3-12q1-6-1-13q-3-7-9-13q-6-7-12-10q-7-3-22-5q-16-2-26-1q-9 1-17 4q-8 3-12 9zM337 1071q-2 4-2 9q0 5 2 8q2 4 6 8q4 4 11 8q7 5 14 7q8 2 14 2q5 0 10-2q4-1 7-5q3-3 3-8q1-6-1-11q-2-5-8-11q-6-6-14-10q-7-4-13-5q-7-2-12-1q-5 0-10 4q-5 3-7 7z'/%3E%3C/svg%3E");
  --body: 'Onest', -apple-system, 'Segoe UI', Roboto, sans-serif;
  --head: 'Unbounded', 'Onest', -apple-system, 'Segoe UI', sans-serif;
}
* { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
html { background: var(--bg); }
body {
  font-family: var(--body);
  color: var(--text);
  min-height: 100vh;
  padding-bottom: calc(96px + env(safe-area-inset-bottom));
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
}
body.locked { overflow: hidden; }
button, select, input { font-family: inherit; color: inherit; }
button { cursor: pointer; border: 0; background: none; }
:focus-visible { outline: 2px solid #fff; outline-offset: 2px; }
.amb {
  position: fixed; inset: 0; z-index: -1; pointer-events: none;
  background: radial-gradient(90% 46% at 50% 30%, var(--glow), transparent 72%);
  opacity: 0.5; transition: opacity 0.5s ease, --glow 0.6s ease;
}
.amb.dim { opacity: 0.16; }
.coin { display: inline-block; width: 13px; height: 13px; flex: none; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff1b8, var(--token) 45%, #b97a08); vertical-align: -1px; }
.num { font-variant-numeric: tabular-nums; }

/* ===== YUKLANISH ===== */
#splashScreen { position: fixed; inset: 0; z-index: 999; background: var(--bg); display: grid; place-content: center; justify-items: center; gap: 26px; transition: opacity 0.4s, visibility 0.4s; perspective: 700px; }
#splashScreen.hide { opacity: 0; visibility: hidden; pointer-events: none; }
.sp-card { width: 62px; height: 88px; border-radius: 9px; background: linear-gradient(150deg, #fff, #9aa3b5); animation: spin3d 1.6s cubic-bezier(0.5, 0, 0.5, 1) infinite; }
@keyframes spin3d { to { transform: rotateY(360deg); } }
.sp-t { font: 700 17px var(--head); }

/* ===== YUQORI PANEL ===== */
.topbar { position: sticky; top: 0; z-index: 40; display: flex; align-items: center; justify-content: space-between; gap: 6px; padding: 9px 14px; background: rgba(10, 11, 14, 0.78); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); }
.logo { font: 700 13.5px var(--head); white-space: nowrap; }
.online { display: inline-flex; align-items: center; gap: 5px; margin-left: 6px; font: 500 11.5px var(--body); color: var(--muted); }
.online::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--ok); }
.tools { display: flex; align-items: center; gap: 2px; }
.lang-switch { position: relative; }
.lang-cur, .snd-btn { display: flex; align-items: center; justify-content: center; gap: 3px; height: 34px; min-width: 32px; padding: 0 5px; font-size: 12px; font-weight: 600; color: var(--muted); }
.lang-menu { display: none; position: absolute; top: 100%; left: 50%; transform: translateX(-50%); padding: 4px; border-radius: 12px; background: var(--raise); border: 1px solid var(--line); box-shadow: 0 14px 34px rgba(0, 0, 0, 0.6); }
.lang-switch.open .lang-menu { display: grid; }
.lang-btn { padding: 10px 16px; border-radius: 9px; font-size: 12.5px; font-weight: 600; color: var(--muted); }
.lang-btn.active { background: #fff; color: #0a0b0e; }
.bal { display: flex; align-items: center; gap: 6px; height: 34px; padding: 0 5px 0 11px; border-radius: 99px; background: rgba(255, 255, 255, 0.08); font-size: 13.5px; font-weight: 700; }
.bal i { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: #fff; color: #0a0b0e; font: 600 16px/1 var(--body); }

/* ===== LIVE: so'nggi eng zo'r 20 ta karta, faqat rasmi ===== */
.live { display: flex; gap: 8px; padding: 6px 14px 10px; overflow-x: auto; scrollbar-width: none; min-height: 78px; align-items: center; }
.live::-webkit-scrollbar { display: none; }
.lv { flex: none; }
.lv .pc { width: 44px; }
.lv .pc-tag, .lv .foil { display: none; }
.lv .pc-face { border-radius: 4px; }
.lv .pc-ini { font-size: 13px; }
.live.fresh .lv:first-child { animation: dropIn 0.7s cubic-bezier(0.2, 0.9, 0.3, 1.2); }
@keyframes dropIn { from { opacity: 0; transform: perspective(400px) rotateY(-90deg) translateX(-20px); } }
.live p { font-size: 12.5px; color: var(--muted); }

/* ===== 3D KARTA ===== */
.pc { --c: #8ea2bd; position: relative; aspect-ratio: 240 / 340; perspective: 760px; }
.r-high { --c: #45b8ff; } .r-epic { --c: #ff4f8f; } .r-big { --c: #ffbf2e; }
.pc-in { position: absolute; inset: 0; transform-style: preserve-3d; transform: rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); transition: transform 0.25s ease-out; }
.pc-face, .pc-back { position: absolute; inset: 0; border-radius: 6%; overflow: hidden; backface-visibility: hidden; -webkit-backface-visibility: hidden; }
.pc-face { background: radial-gradient(120% 80% at 70% 10%, color-mix(in srgb, var(--c) 85%, #fff), color-mix(in srgb, var(--c) 38%, #0a0b0e) 75%); box-shadow: 0 8px 18px rgba(0, 0, 0, 0.45); }
.pc-face img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.pc-ini { position: absolute; inset: 0; display: grid; place-items: center; font: 700 26px var(--head); color: rgba(255, 255, 255, 0.34); }
.pc-tag { position: absolute; top: 5%; left: 6%; padding: 3px 5px; border-radius: 6px; background: rgba(8, 9, 12, 0.72); font-size: 11px; line-height: 1.1; font-weight: 700; }
.pc-tag small { font-size: 8.5px; font-weight: 600; opacity: 0.85; margin-left: 2px; }
.pc-back { transform: rotateY(180deg); background: repeating-linear-gradient(135deg, #1b1e25 0 7px, #16191f 7px 14px); border: 1px solid var(--line); display: grid; place-items: center; font: 700 11px var(--head); color: rgba(255, 255, 255, 0.35); }
.pc.down .pc-in { transform: rotateY(180deg); }
.pc.flip .pc-in { transition: transform 0.55s cubic-bezier(0.25, 0.9, 0.3, 1.15); }
.foil { position: absolute; inset: 0; pointer-events: none; background: linear-gradient(112deg, transparent 38%, rgba(255, 255, 255, 0.34) 50%, transparent 62%); background-size: 260% 100%; background-position: var(--mx, 120%) 0; transition: background-position 0.2s; mix-blend-mode: screen; }
.shine .pc-face { box-shadow: 0 0 0 1px var(--c), 0 0 46px color-mix(in srgb, var(--c) 65%, transparent); }

/* ===== 3D PAK: folga paket. O'lchovlar --w ga nisbatan: balandligi 1.36, qalinligi 0.13 ===== */
.pack { --a: #3a7bff; --b: #1a2b6d; --metal: 0.1; position: relative; width: var(--w); aspect-ratio: 10 / 13.6; transform-style: preserve-3d; }
.pack-in { position: absolute; inset: 0; transform-style: preserve-3d; }
/* Hamma qatlam umumiy rangning o'z joyini ko'rsatadi: --y yuqoridan masofa */
.pk-f, .pk-b, .pk-l, .pk-c { position: absolute; background: linear-gradient(168deg, color-mix(in srgb, var(--a) 74%, #fff), var(--a) 34%, color-mix(in srgb, var(--a) 45%, var(--b)) 66%, var(--b) 94%) 0 calc(var(--w) * var(--y) * -1) / 100% calc(var(--w) * 1.36); }
/* Tanasi: payvanddan sal tor, chetlarida yorug' burma, pasti soyada */
.pk-f, .pk-b { --y: 0.088; top: calc(var(--w) * 0.088); bottom: calc(var(--w) * 0.088); left: calc(var(--w) * 0.026); right: calc(var(--w) * 0.026); border-radius: calc(var(--w) * 0.03) / calc(var(--w) * 0.045); overflow: hidden; transform: translateZ(calc(var(--w) * 0.065)); backface-visibility: hidden; -webkit-backface-visibility: hidden; }
.pk-b { transform: rotateY(180deg) translateZ(calc(var(--w) * 0.065)); }
.pk-f::after, .pk-b::after { content: ""; position: absolute; inset: 0; background: radial-gradient(62% 5% at 34% 3.5%, rgba(255, 255, 255, 0.42), transparent), radial-gradient(75% 34% at 58% 14%, rgba(255, 255, 255, 0.24), transparent), radial-gradient(85% 7% at 56% 96.5%, rgba(0, 0, 0, 0.6), transparent), linear-gradient(90deg, rgba(0, 0, 0, 0.3), rgba(0, 0, 0, 0.06) 2.4%, rgba(255, 255, 255, 0.38) 4.6%, rgba(255, 255, 255, 0.08) 7%, transparent 13%, rgba(255, 255, 255, 0.07) 48%, transparent 62%, transparent 90%, rgba(0, 0, 0, 0.16) 93.4%, rgba(255, 255, 255, 0.34) 95.2%, rgba(0, 0, 0, 0.5) 97.6%, rgba(0, 0, 0, 0.24)), linear-gradient(transparent 68%, rgba(0, 0, 0, 0.3) 94%, rgba(0, 0, 0, 0.12)); }
/* Metall: kumushrang aks, aynan 10% kuch bilan */
.pk-f::before, .pk-b::before, .pk-c::before { content: ""; position: absolute; inset: 0 -45%; opacity: var(--metal); background: linear-gradient(106deg, #1a212b, #e6edf5 10%, #4a5462 19%, #10151d 28%, #6f7a88 34%, #fff 38%, #fff 41%, #66717f 45%, #0c1118 57%, #56606d 64%, #fff 68%, #fff 70%, #515b68 75%, #141a23 85%, #dbe3ec 94%, #28303b); }
.sway .pk-f::before, .sway .pk-c::before { animation: metal 5.5s ease-in-out infinite; }
@keyframes metal { 0%, 100% { transform: translateX(-20%); } 50% { transform: translateX(20%); } }
/* Naqsh chiziqlari: aynan 10% ko'rinishda */
/* Yangi yil packining naqshi: archa, bant, konfet, yulduzlar */
.xmas { --naqsh: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 581 1032' preserveAspectRatio='xMidYMid slice' fill='%23fff'%3E%3Cdefs%3E%3Cg id='t'%3E%3Cpath fill-rule='evenodd' d='M0 -44L6 -36L9 -30L7 -30L6 -26L4 -28L11 -24L15 -18L12 -18L11 -14L8 -16L16 -11L22 -5L18 -6L16 -1L11 -4L21 3L29 9L23 8L21 13L14 10L26 17L36 23L29 22L26 27L18 24L31 31L43 37L34 36L31 41L22 38L27 40L24 44L16 41L11 45L5 42L-5 41L-11 44L-16 41L-25 44L-28 40L-22 38L-31 42L-35 36L-43 38L-31 31L-17 24L-25 27L-30 22L-36 24L-27 17L-14 10L-21 12L-24 8L-29 9L-21 3L-11 -4L-15 -1L-18 -5L-22 -4L-15 -11L-7 -17L-11 -14L-13 -19L-16 -18L-10 -24L-4 -29L-6 -26L-7 -31L-8 -29L-7 -36ZM-2 -26a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-7 -14a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM4 -12a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-12 -1a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM0 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM11 2a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-19 13a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-5 13a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM7 15a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM19 16a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-28 28a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-13 28a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM1 29a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM15 29a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM28 31a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM-5 -36a2 2 0 1 0 4 0a2 2 0 1 0-4 0Z'/%3E%3Cpath d='M-4 47H4V57H-4Z'/%3E%3Cpath d='M0.0 -9.0L2.2 -3.1L8.6 -2.8L3.6 1.2L5.3 7.3L0.0 3.8L-5.3 7.3L-3.6 1.2L-8.6 -2.8L-2.2 -3.1Z' transform='translate(0 -49)'/%3E%3C/g%3E%3Cpath id='b' fill-rule='evenodd' d='M-4-26C-14-37-34-38-39-31C-43-25-38-14-34-13C-26-15-12-18-4-20Z M-9-25C-18-31-30-32-33-28C-33-24-27-22-9-23Z M4-26C14-38 34-42 39-35C43-29 39-18 35-17C26-18 12-19 4-20Z M9-26C18-33 30-36 33-32C33-28 27-25 9-24Z M-5-28Q0-31 5-28L6-19Q0-16-6-19Z M-5-17C-10-4-16 16-27 32L-18 30L-13 38C-8 20-3 2 0-16Z M3-17C10-4 22 10 41 20L32 24L33 34C16 22 4 6 0-16Z'/%3E%3Cg id='c' fill='none' stroke='%23fff'%3E%3Cpath stroke-width='9.5' stroke-linecap='round' stroke-opacity='.45' d='M0 40L0-18A13 13 0 0 1 26-18'/%3E%3Cpath stroke-width='9.5' stroke-dasharray='7 7' d='M0 40L0-18A13 13 0 0 1 26-18'/%3E%3C/g%3E%3Cpath id='s' d='M0.0 -12.0L3.0 -4.1L11.4 -3.7L4.8 1.6L7.1 9.7L0.0 5.0L-7.1 9.7L-4.8 1.6L-11.4 -3.7L-3.0 -4.1Z'/%3E%3Cpath id='x' d='M0-20Q1.5-3 17 0Q1.5 3 0 20Q-1.5 3-17 0Q-1.5-3 0-20Z'/%3E%3C/defs%3E%3Cuse href='%23t' transform='translate(108 123)scale(0.98)'/%3E%3Cuse href='%23t' transform='translate(538 257)scale(0.86)'/%3E%3Cuse href='%23t' transform='translate(241 416)scale(1.02)'/%3E%3Cuse href='%23t' transform='translate(117 662)scale(1.02)'/%3E%3Cuse href='%23t' transform='translate(226 909)scale(1.2)'/%3E%3Cuse href='%23b' transform='translate(206 53)rotate(0)scale(0.98)'/%3E%3Cuse href='%23b' transform='translate(483 117)rotate(8)scale(1)'/%3E%3Cuse href='%23b' transform='translate(83 333)rotate(-8)scale(0.98)'/%3E%3Cuse href='%23b' transform='translate(423 381)rotate(0)scale(0.95)'/%3E%3Cuse href='%23b' transform='translate(297 581)rotate(-4)scale(1)'/%3E%3Cuse href='%23b' transform='translate(482 731)rotate(6)scale(1.15)'/%3E%3Cuse href='%23b' transform='translate(481 943)rotate(-8)scale(1.2)'/%3E%3Cuse href='%23c' transform='translate(83 541)rotate(12)scale(1.05 1.05)'/%3E%3Cuse href='%23c' transform='translate(531 536)rotate(-22)scale(-0.92 0.92)'/%3E%3Cuse href='%23c' transform='translate(289 203)rotate(-22)scale(-0.95 0.95)'/%3E%3Cuse href='%23c' transform='translate(265 788)rotate(-18)scale(-1 1)'/%3E%3Cuse href='%23c' transform='translate(61 839)rotate(17)scale(1.02 1.02)'/%3E%3Cuse href='%23s' transform='translate(47 40)scale(1)'/%3E%3Cuse href='%23s' transform='translate(381 185)scale(1)'/%3E%3Cuse href='%23s' transform='translate(327 325)scale(1.12)'/%3E%3Cuse href='%23s' transform='translate(517 415)scale(1.02)'/%3E%3Cuse href='%23s' transform='translate(157 477)scale(1.05)'/%3E%3Cuse href='%23s' transform='translate(359 479)scale(1.15)'/%3E%3Cuse href='%23s' transform='translate(207 617)scale(0.85)'/%3E%3Cuse href='%23s' transform='translate(402 654)scale(1)'/%3E%3Cuse href='%23s' transform='translate(530 637)scale(1.1)'/%3E%3Cuse href='%23s' transform='translate(41 752)scale(0.98)'/%3E%3Cuse href='%23s' transform='translate(359 808)scale(0.98)'/%3E%3Cuse href='%23s' transform='translate(555 833)scale(1.12)'/%3E%3Cuse href='%23s' transform='translate(119 925)scale(0.98)'/%3E%3Cuse href='%23s' transform='translate(95 1020)scale(1.08)'/%3E%3Cuse href='%23s' transform='translate(352 1006)scale(1.2)'/%3E%3Cuse href='%23s' transform='translate(561 987)scale(0.55)'/%3E%3Cuse href='%23s' transform='translate(368 11)scale(1.25)'/%3E%3Cuse href='%23x' transform='translate(552 43)'/%3E%3Cuse href='%23x' transform='translate(353 119)'/%3E%3Cuse href='%23x' transform='translate(34 209)'/%3E%3Cuse href='%23x' transform='translate(203 262)'/%3E%3Cuse href='%23x' transform='translate(412 261)'/%3E%3Cuse href='%23x' transform='translate(44 465)'/%3E%3Cuse href='%23x' transform='translate(429 517)scale(0.72)'/%3E%3Cuse href='%23x' transform='translate(18 698)scale(0.9)'/%3E%3Cuse href='%23x' transform='translate(325 703)'/%3E%3Cuse href='%23x' transform='translate(160 789)'/%3E%3Cuse href='%23x' transform='translate(409 878)scale(1.05)'/%3E%3Cuse href='%23x' transform='translate(51 957)'/%3E%3Cpath stroke='%23fff' stroke-width='8' stroke-linecap='round' d='M132 3h.01M465 24h.01M306 44h.01M414 62h.01M27 110h.01M282 117h.01M558 149h.01M205 154h.01M154 200h.01M460 202h.01M103 252h.01M356 255h.01M28 281h.01M267 289h.01M456 319h.01M186 343h.01M558 349h.01M21 381h.01M328 395h.01M120 414h.01M460 464h.01M558 461h.01M273 505h.01M203 540h.01M19 551h.01M157 578h.01M386 578h.01M471 573h.01M450 622h.01M36 636h.01M251 667h.01M214 714h.01M561 722h.01M100 745h.01M387 747h.01M455 825h.01M16 858h.01M326 872h.01M160 874h.01M558 909h.01M357 935h.01M414 980h.01M152 989h.01M246 1005h.01M21 1007h.01M508 1030h.01'/%3E%3C/svg%3E"); }
.pk-n { position: absolute; inset: 0; opacity: 0.1; background: var(--naqsh) 50% 50% / cover no-repeat; }
/* Qalinligi: tana shaklidagi qatlamlar, chetga borgan sari torayadi */
.pk-l { --y: 0.09; top: calc(var(--w) * (0.09 + var(--x))); bottom: calc(var(--w) * (0.09 + var(--x))); left: calc(var(--w) * (0.018 + var(--x))); right: calc(var(--w) * (0.018 + var(--x))); border-radius: calc(var(--w) * 0.035) / calc(var(--w) * 0.05); transform: translateZ(calc(var(--w) * var(--z))); box-shadow: inset 0 0 0 calc(var(--w) * 0.05) rgba(8, 12, 20, var(--d)); }
/* Payvand: uchlari arra tishli, rombli naqsh bosilgan, tanaga torayib o'tadi */
.pk-c { --y: 0; inset: 0; clip-path: polygon(0% 1.42%, 2.632% 0.02%, 5.263% 1.36%, 7.895% 0.02%, 10.53% 1.33%, 13.16% 0.02%, 15.79% 1.39%, 18.42% 0.02%, 21.05% 1.42%, 23.68% 0.02%, 26.32% 1.36%, 28.95% 0.02%, 31.58% 1.33%, 34.21% 0.02%, 36.84% 1.39%, 39.47% 0.02%, 42.11% 1.42%, 44.74% 0.02%, 47.37% 1.36%, 50% 0.02%, 52.63% 1.33%, 55.26% 0.02%, 57.89% 1.39%, 60.53% 0.02%, 63.16% 1.42%, 65.79% 0.02%, 68.42% 1.36%, 71.05% 0.02%, 73.68% 1.33%, 76.32% 0.02%, 78.95% 1.39%, 81.58% 0.02%, 84.21% 1.42%, 86.84% 0.02%, 89.47% 1.36%, 92.11% 0.02%, 94.74% 1.33%, 97.37% 0.02%, 100% 1.42%, 100% 6.5%, 99.5% 7.4%, 98.6% 8.5%, 97.9% 9.8%, 97.6% 11.5%, 97.6% 88.5%, 97.9% 90.2%, 98.6% 91.5%, 99.5% 92.6%, 100% 93.5%, 100% 98.58%, 97.37% 99.98%, 94.74% 98.64%, 92.11% 99.98%, 89.47% 98.67%, 86.84% 99.98%, 84.21% 98.61%, 81.58% 99.98%, 78.95% 98.58%, 76.32% 99.98%, 73.68% 98.64%, 71.05% 99.98%, 68.42% 98.67%, 65.79% 99.98%, 63.16% 98.61%, 60.53% 99.98%, 57.89% 98.58%, 55.26% 99.98%, 52.63% 98.64%, 50% 99.98%, 47.37% 98.67%, 44.74% 99.98%, 42.11% 98.61%, 39.47% 99.98%, 36.84% 98.58%, 34.21% 99.98%, 31.58% 98.64%, 28.95% 99.98%, 26.32% 98.67%, 23.68% 99.98%, 21.05% 98.61%, 18.42% 99.98%, 15.79% 98.58%, 13.16% 99.98%, 10.53% 98.64%, 7.895% 99.98%, 5.263% 98.67%, 2.632% 99.98%, 0% 98.58%, 0% 93.5%, 0.5% 92.6%, 1.4% 91.5%, 2.1% 90.2%, 2.4% 88.5%, 2.4% 11.5%, 2.1% 9.8%, 1.4% 8.5%, 0.5% 7.4%, 0% 6.5%); }
.pk-c::after { content: ""; position: absolute; inset: 0; background: linear-gradient(transparent 5.5%, rgba(0, 0, 0, 0.5) 5.6% 5.85%, rgba(255, 255, 255, 0.25) 5.95% 6.05%, rgba(0, 0, 0, 0.5) 6.15% 6.4%, rgba(255, 255, 255, 0.22) 6.5% 6.6%, rgba(0, 0, 0, 0.3) 6.8%, rgba(0, 0, 0, 0.3) 93.2%, rgba(255, 255, 255, 0.16) 93.4% 93.5%, rgba(0, 0, 0, 0.55) 93.6% 93.85%, rgba(255, 255, 255, 0.16) 93.95% 94.05%, rgba(0, 0, 0, 0.55) 94.15% 94.4%, rgba(0, 0, 0, 0.2) 94.5%), url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 36 22'%3E%3Cpath fill='%23000' fill-opacity='.42' d='M4 7L12 2L15 5L8 10ZM22 18L30 13L33 16L26 21Z'/%3E%3Cpath fill='%23fff' fill-opacity='.2' d='M4 8L8 11L15 6V8L8 13ZM22 19L26 22L33 17V19L27 22Z'/%3E%3C/svg%3E") 0 0 / calc(var(--w) * 0.036) calc(var(--w) * 0.022), linear-gradient(rgba(255, 255, 255, 0.2) 6%, transparent 7%); }
.pk-art { --e: calc(var(--w) * 0.035); --m: linear-gradient(90deg, transparent, #000 var(--e), #000 calc(100% - var(--e)), transparent), linear-gradient(transparent, #000 var(--e), #000 calc(100% - var(--e)), transparent); position: absolute; z-index: 1; left: 18%; top: 8%; width: 64%; border-radius: calc(var(--w) * 0.06); overflow: hidden; -webkit-mask: var(--m); -webkit-mask-composite: source-in; mask: var(--m); mask-composite: intersect; }
.pk-art .pc-tag { display: none; }
.pk-q { display: grid; place-items: center; background: radial-gradient(circle at 50% 42%, #ffe08a, #d79a26 34%, #14522f 72%, #08281a); }
.pk-q b { font: 700 calc(var(--w) * 0.4) / 1 var(--head); color: #fff; text-shadow: 0 0.04em 0.14em rgba(60, 30, 0, 0.55); } .mini .pk-q { border-radius: 4px; } .mini .pk-q b { font-size: 17px; }
.secret { margin-top: 26px; text-align: center; } .secret p { margin-top: 8px; font-size: 14px; line-height: 1.5; color: var(--muted); }
.pk-t { position: absolute; z-index: 1; left: 7%; right: 7%; bottom: 8%; text-align: center; font: 700 calc(var(--w) * 0.05) / 1 var(--head); opacity: 0.9; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45); }
.pk-f .foil { z-index: 2; }
.sway { animation: sway 5.5s ease-in-out infinite; }
@keyframes sway { 0%, 100% { transform: rotateY(-13deg) rotateX(3deg); } 50% { transform: rotateY(13deg) rotateX(-2deg) translateY(-5px); } }

/* ===== KEYSLAR ===== */
.wrap { max-width: 720px; margin: 0 auto; padding: 2px 14px 14px; }
.sec { display: none; } .sec.active { display: block; animation: secIn 0.3s ease; }
@keyframes secIn { from { opacity: 0; transform: translateY(8px); } }
.sub-tabs { display: flex; justify-content: center; gap: 22px; }
.sub-tab { padding: 9px 2px; font-size: 14.5px; font-weight: 600; color: var(--muted); border-bottom: 2px solid transparent; }
.sub-tab.active { color: #fff; border-color: #fff; }
.rail { position: relative; display: flex; margin: 0 -14px; padding: 24px calc(50% - var(--w) / 2) 30px; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; }
.rail::-webkit-scrollbar { display: none; }
.slot { position: relative; flex: 0 0 var(--w); scroll-snap-align: center; cursor: pointer; }
.slot::after { content: ""; position: absolute; left: 16%; right: 16%; bottom: -22px; height: 14px; border-radius: 50%; background: rgba(0, 0, 0, 0.6); filter: blur(9px); }
.hero { text-align: center; }
.hero h1 { font: 700 19px/1.25 var(--head); text-wrap: balance; }
.hero p { margin: 5px 0 14px; font-size: 13px; color: var(--muted); }
.hint { margin-top: 10px; font-size: 12.5px; color: var(--muted); }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 7px; min-height: 48px; padding: 0 20px; border-radius: 14px; background: #fff; color: #0a0b0e; font-size: 14.5px; font-weight: 700; transition: transform 0.12s; }
.btn:active { transform: scale(0.97); }
.btn:disabled { opacity: 0.45; }
.btn.ghost { background: rgba(255, 255, 255, 0.09); color: #fff; }
.btn.sm { min-height: 38px; padding: 0 13px; border-radius: 11px; font-size: 13px; }
.btn.wide { width: 100%; }
.hero .btn { min-width: 210px; }
h2 { margin: 22px 0 8px; font: 600 14px var(--head); }
.row { display: flex; align-items: center; gap: 13px; width: 100%; padding: 9px 0; text-align: left; }
.row + .row { border-top: 1px solid var(--line); }
.row .g { flex: 1; min-width: 0; }
.row b { display: block; font-size: 14px; font-weight: 600; } .row small { font-size: 12.5px; color: var(--muted); }
.free.done { background: rgba(255, 255, 255, 0.12); color: var(--muted); }
.free { padding: 5px 10px; border-radius: 99px; background: #1f8a4c; color: #fff; font: 700 12px var(--head); }
.row .pr { display: flex; align-items: center; gap: 5px; font-size: 14px; font-weight: 700; }
.mini { position: relative; flex: none; width: 34px; height: 47px; border-radius: 3px; padding: 7px 5px; background: linear-gradient(105deg, rgba(255, 255, 255, 0.1), rgba(20, 26, 36, 0.1) 28%, rgba(255, 255, 255, 0.1) 48%, rgba(20, 26, 36, 0.1) 74%, rgba(255, 255, 255, 0.1)), linear-gradient(150deg, var(--a), var(--b)); transform: perspective(200px) rotateY(-16deg); box-shadow: inset 1px 2px 4px rgba(255, 255, 255, 0.3), inset -2px -3px 5px rgba(0, 0, 0, 0.45), 2px 1px 0 -0.5px var(--b), 3px 1px 1px -0.5px color-mix(in srgb, var(--b) 60%, #000), 6px 6px 10px rgba(0, 0, 0, 0.5); }
.mini::before, .mini::after { content: ""; position: absolute; left: -1px; right: -1px; height: 4px; background: repeating-linear-gradient(90deg, rgba(0, 0, 0, 0.3) 0 1px, transparent 1px 3px), linear-gradient(90deg, color-mix(in srgb, var(--a) 70%, #fff), var(--a)); } .mini::before { top: 0; } .mini::after { bottom: 0; filter: brightness(0.6); }
.mini .pc-face { border-radius: 4px; }
.mini .pc-tag, .mini .foil { display: none; } .mini .pc-ini { font-size: 8px; }

/* ===== KARTALAR TO'RI ===== */
.grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px 11px; padding-top: 8px; }
.cell { min-width: 0; content-visibility: auto; contain-intrinsic-size: auto 210px; }
.cell .nm { margin-top: 8px; font-size: 12px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cell .vl { display: flex; align-items: center; gap: 4px; margin-top: 2px; font-size: 12px; color: var(--muted); }
.sell { display: flex; align-items: center; justify-content: center; gap: 4px; width: 100%; min-height: 34px; margin-top: 6px; border-radius: 10px; background: rgba(255, 255, 255, 0.09); font-size: 11.5px; font-weight: 600; white-space: nowrap; }
.sell .coin { width: 11px; height: 11px; }
#sellAll { padding-top: 8px; } #sellAll .blk { margin: 0; } #sellAll p { margin-top: 0; text-align: center; } #sellAll .coin { vertical-align: -2px; }
.empty { grid-column: 1 / -1; padding: 60px 20px; text-align: center; color: var(--muted); font-size: 14px; }

/* ===== BLOKLAR ===== */
.blk { padding: 18px 0; } .blk + .blk, #sponsorList .blk { border-top: 1px solid var(--line); }
#sponsorList + .blk { border-top: 1px solid var(--line); }
.blk h3 { font: 600 15px/1.3 var(--head); }
.blk p { margin: 6px 0 12px; font-size: 13.5px; line-height: 1.5; color: var(--muted); }
.blk p b { color: #fff; font-weight: 600; }
.inp { width: 100%; min-height: 48px; padding: 0 14px; margin-bottom: 10px; border-radius: 14px; border: 1px solid var(--line); background: var(--raise); font-size: 15px; outline: none; }
.inp:focus { border-color: rgba(255, 255, 255, 0.5); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .two .btn { padding: 0 8px; font-size: 13.5px; }
.join { display: flex; gap: 8px; margin-top: 12px; } .join .inp { margin: 0; flex: 1; min-width: 0; }
.streak { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; margin: 14px 0; }
.st { padding: 9px 0; border-radius: 10px; background: var(--raise); text-align: center; font-size: 10px; color: var(--muted); }
.st b { display: block; margin-top: 3px; font-size: 12px; }
.st.done { color: var(--ok); } .st.curr { background: #fff; color: #0a0b0e; transform: perspective(200px) rotateX(-8deg) translateY(-3px); }
.duel { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 14px; max-width: 330px; margin: 6px auto 16px; text-align: center; }
.duel .vs { font: 700 15px var(--head); color: var(--muted); }
.duel .who { margin-bottom: 8px; font-size: 13px; font-weight: 600; color: var(--muted); }
.duel .nm { margin-top: 9px; min-height: 34px; font-size: 12.5px; font-weight: 600; line-height: 1.35; }
.duel .nm small { display: block; color: var(--muted); font-weight: 500; }
.duel .lost .pc { opacity: 0.38; filter: grayscale(0.8); }
.verdict { text-align: center; min-height: 24px; margin-bottom: 12px; font-size: 15px; font-weight: 700; }
.rank { width: 24px; text-align: center; font: 700 14px var(--head); color: var(--muted); } .row:first-child .rank { color: var(--token); }
.timer { margin-top: 12px; font-size: 13px; color: var(--muted); } .timer b { color: #fff; }

/* ===== PROFIL ===== */
.prof { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 14px; padding: 16px 0 8px; }
.ava { position: relative; display: grid; place-items: center; width: 62px; height: 62px; border-radius: 50%; overflow: hidden; background: linear-gradient(145deg, #3a4152, #171a21); font: 700 24px var(--head); box-shadow: 0 0 0 2px #0a0b0e, 0 0 0 4px var(--rim, #8ea2bd); }
.ava img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.prof .who { min-width: 0; } .prof .who b { display: block; font: 700 18px/1.3 var(--head); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.prof .who small { display: block; margin-top: 3px; font-size: 12.5px; color: var(--muted); }
.prof .best { width: 50px; margin-right: 6px; transform: perspective(300px) rotateY(-20deg) rotateZ(4deg); filter: drop-shadow(6px 8px 10px rgba(0, 0, 0, 0.5)); } .prof .best .pc-tag { display: none; }
.stats { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(3, 1fr); padding: 12px 0; border-block: 1px solid var(--line); text-align: center; }
.stats b { display: flex; align-items: center; justify-content: center; gap: 5px; font-size: 16px; font-weight: 700; } .stats small { font-size: 11.5px; color: var(--muted); }
.dot { position: relative; } .dot::after { content: ""; position: absolute; width: 7px; height: 7px; border-radius: 50%; background: var(--token); }
.sub-tab.dot::after { top: 8px; right: -9px; } .b-tab.dot::after { top: 8px; left: calc(50% + 11px); }

/* ===== KUNLIK PENALTI ===== */
.pen { position: relative; flex: none; width: 100%; aspect-ratio: 1 / 0.85; margin-top: 16px; overflow: hidden; border-radius: 20px; background: #070b12; box-shadow: 0 0 0 1px var(--line), 0 18px 40px rgba(0, 0, 0, 0.5); }
.pen canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
.pen.plain .aims { position: absolute; inset: 28% 6% auto; aspect-ratio: 34 / 13; display: grid; grid-template: repeat(3, 1fr) / repeat(5, 1fr); } .pen.plain .aim { position: static; }
/* Kataklarning o'zi 3D sahnada chiziladi, bu yerda faqat bosiladigan joy. WebGL bo'lmasa (.plain) shu tugmalar o'zi bo'yaladi */
.aim { position: absolute; border: 0; background: none; -webkit-tap-highlight-color: transparent; }
.aim:focus-visible { outline: 2px solid #fff; outline-offset: -5px; border-radius: 9px; }
.pen.plain .aim { margin: 2px; border: 2px solid #22ff11; border-radius: 9px; background: rgba(0, 138, 226, 0.55); }
.pen.plain .aim.pick { background: rgba(10, 160, 24, 0.9); }
.pen.shot:not(.plain) .aims { display: none; }
#resActs .act.main:first-child { background: #fff; color: #0a0b0e; } .pen-out { min-height: 74px; margin-top: 16px; } .pen-out p { font-size: 14px; line-height: 1.5; color: var(--muted); } .pen-out p b { color: #fff; }
.pen-out strong { display: block; font: 700 24px/1.3 var(--head); } .pen-out .win { color: var(--ok); }
.pen-out span.num { display: inline-flex; align-items: center; gap: 6px; margin-top: 4px; font-size: 17px; font-weight: 700; color: var(--token); }

/* ===== OCHISH SAHNASI ===== */
.stage { position: fixed; inset: 0; z-index: 100; display: none; overflow-y: auto; overscroll-behavior: contain; background: radial-gradient(100% 55% at 50% 26%, color-mix(in srgb, var(--glow) 55%, #0a0b0e), #0a0b0e 75%) #0a0b0e; }
.stage.open { display: block; animation: fade 0.25s; }
@keyframes fade { from { opacity: 0; } }
.st-x { position: fixed; top: 10px; right: 10px; z-index: 3; width: 44px; height: 44px; border-radius: 50%; background: rgba(255, 255, 255, 0.1); font-size: 16px; }
.st-body { min-height: 100%; max-width: 460px; margin: 0 auto; padding: 46px 16px 10px; display: flex; flex-direction: column; align-items: center; text-align: center; }
.st-body h1 { margin-top: 30px; font: 700 20px/1.25 var(--head); text-wrap: balance; }
.st-pack { touch-action: pan-y; perspective: 900px; }
.st-pack .pack { transform: rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); transition: transform 0.4s cubic-bezier(0.2, 0.7, 0.3, 1); }
.acts { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; width: 100%; margin-top: 18px; }
.act { min-height: 66px; padding: 8px 6px; border-radius: 16px; background: rgba(255, 255, 255, 0.1); transition: transform 0.12s; }
.acts.one { grid-template-columns: 1fr; }
.act:active { transform: scale(0.97); }
.act.main { background: #fff; color: #0a0b0e; }
.act:disabled { opacity: 0.5; }
.act b { display: block; font-size: 14.5px; font-weight: 700; }
.act span { display: inline-flex; align-items: center; gap: 5px; margin-top: 4px; font-size: 13.5px; font-weight: 600; }
.act s { opacity: 0.5; font-weight: 500; }
.inside { width: 100%; text-align: left; }
#resActs { position: sticky; bottom: 0; margin-top: 8px; padding: 10px 0 12px; background: linear-gradient(transparent, #0a0b0e 26%); } #resActs .act { min-height: 52px; } #resActs .act:first-child { background: #24262c; }
.shake { animation: shake 0.42s linear infinite !important; }
@keyframes shake { 0%, 100% { transform: rotateZ(-2.5deg) rotateY(-7deg); } 25% { transform: rotateZ(2.5deg) rotateY(5deg) scale(1.03); } 50% { transform: rotateZ(-2deg) rotateY(9deg) scale(1.04); } 75% { transform: rotateZ(3deg) rotateY(-5deg) scale(1.02); } }
.burst { animation: burst 0.46s cubic-bezier(0.5, 0, 0.9, 0.4) forwards !important; }
@keyframes burst { 40% { transform: scale(0.88) rotateY(0); opacity: 1; } 100% { transform: scale(1.7) rotateY(150deg); opacity: 0; } }
.res { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; width: 100%; }
.res .lbl { font-size: 13.5px; color: var(--muted); margin-bottom: 16px; } .ten .lbl { margin: -26px 0 12px; }
.big { width: min(62vw, 232px); touch-action: pan-y; } .ten .big { width: 104px; }
.big .pc-tag { font-size: 16px; } .ten .big .pc-tag { font-size: 12px; }
.res .rn { margin-top: 18px; font: 700 18px/1.3 var(--head); } .ten .rn { margin-top: 9px; font-size: 13px; }
.res .rv { display: inline-flex; align-items: center; gap: 6px; margin-top: 5px; font-size: 15px; font-weight: 600; color: var(--muted); }
.ten .rv { font-size: 12.5px; margin-top: 2px; }
.nine { display: grid; grid-template-columns: repeat(3, 66px); justify-content: center; gap: 7px 26px; margin-top: 12px; }
.nine .cell { content-visibility: visible; } .nine .nm { margin-top: 5px; font-size: 10.5px; } .nine .vl { justify-content: center; margin: 0; font-size: 10.5px; } .nine .coin { width: 9px; height: 9px; }
.nine .pc-tag { font-size: 9.5px; } .nine .pc-tag small { font-size: 7.5px; }
.late { opacity: 0; transition: opacity 0.4s; } .late.on { opacity: 1; }
.total { margin-top: 12px; font-size: 14px; color: var(--muted); } .total b { color: #fff; }
#flash { position: fixed; inset: 0; z-index: 120; pointer-events: none; opacity: 0; background: radial-gradient(circle, #fff, var(--fc, #fff) 35%, transparent 78%); }
#flash.go { animation: flash 0.8s ease-out; }
@keyframes flash { 12% { opacity: 0.92; } 100% { opacity: 0; transform: scale(1.25); } }

/* ===== 8 TALIK KAFOLAT ===== */
.top5 .nm::before { content: "★ "; color: var(--token); }

/* ===== YANGI YIL (faqat body.ny bo'lganda ko'rinadi) ===== */
#snow { position: fixed; inset: 0; z-index: -1; width: 100%; height: 100%; pointer-events: none; }
body.locked #snow { z-index: 101; }
#snow, .garland, .hat, .pk-cap, .ny-line { display: none; }
.ny #snow, .ny .garland, .ny .hat, .ny .pk-cap, .ny .ny-line { display: block; }
.logo { position: relative; }
.hat { position: absolute; left: -7px; top: -10px; width: 20px; transform: rotate(-14deg); }
.garland { position: absolute; left: 0; top: 100%; width: 100%; height: 26px; pointer-events: none; overflow: visible; }
.garland g { animation: bulb 2.4s ease-in-out infinite; }
@keyframes bulb { 0%, 100% { opacity: 1; } 50% { opacity: 0.32; } }
.ny .live { padding-top: 22px; min-height: 94px; }
.pk-cap { position: absolute; left: -1.2%; top: -2.647%; width: 102.4%; height: 10%; transform: translateZ(calc(var(--w) * 0.014)); backface-visibility: hidden; -webkit-backface-visibility: hidden; }
.pk-cap.bk { transform: rotateY(180deg) translateZ(calc(var(--w) * 0.014)); }
.ny-line { margin: 10px auto -6px; padding: 2px 10px; font-size: 13px; color: var(--muted); } .ny-line b { color: #fff; }

/* ===== PASTKI MENYU VA XABAR ===== */
/* Shisha (glass) sirtlar */
.bal, .act, .btn.ghost, .st, .inp, .sell, .st-x, .blk, .stats { border: 1px solid rgba(255, 255, 255, 0.11); background: linear-gradient(160deg, rgba(255, 255, 255, 0.15), rgba(255, 255, 255, 0.045) 55%, rgba(255, 255, 255, 0.08)); box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14); }
.act.main, .st.curr { background: #fff; }
.blk, #sponsorList .blk, #sponsorList + .blk, .blk + .blk { margin-top: 10px; padding: 16px; border: 1px solid rgba(255, 255, 255, 0.11); border-radius: 22px; }
.stats { border-radius: 18px; }
.topbar { background: linear-gradient(rgba(16, 18, 24, 0.72), rgba(16, 18, 24, 0.5)); backdrop-filter: blur(20px) saturate(170%); -webkit-backdrop-filter: blur(20px) saturate(170%); }
.st-x { backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); }
.amb.dim { opacity: 0.34; }

/* Bosilgan tugma ostida yorug' shisha kapsula suriladi, ikonka kattalashmaydi */
.bottom-nav { position: fixed; left: 10px; right: 10px; bottom: calc(10px + env(safe-area-inset-bottom)); z-index: 60; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); max-width: 480px; margin: 0 auto; padding: 4px; border-radius: 99px; border: 1px solid rgba(255, 255, 255, 0.16); background: linear-gradient(170deg, rgba(74, 77, 86, 0.6), rgba(28, 30, 36, 0.62)); box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16), 0 12px 32px rgba(0, 0, 0, 0.5); backdrop-filter: blur(22px) saturate(180%); -webkit-backdrop-filter: blur(22px) saturate(180%); }
.bottom-nav::before { content: ""; box-sizing: border-box; position: absolute; top: 4px; bottom: 4px; left: 4px; width: calc((100% - 8px) / 5); border-radius: 99px; border: 1px solid rgba(255, 255, 255, 0.24); background: linear-gradient(170deg, rgba(255, 255, 255, 0.27), rgba(255, 255, 255, 0.12)); box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22); transform: translateX(calc(var(--i, 0) * 100%)); transition: transform 0.38s cubic-bezier(0.3, 1.15, 0.45, 1), opacity 0.2s; }
.bottom-nav.none::before { opacity: 0; }
.b-tab { position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; min-height: 54px; border-radius: 99px; font-size: 11px; font-weight: 600; color: rgba(255, 255, 255, 0.82); white-space: nowrap; }
.b-tab svg { width: 23px; height: 23px; }
.b-tab.active { color: #fff; }
#toast { position: fixed; left: 16px; right: 16px; bottom: calc(92px + env(safe-area-inset-bottom)); z-index: 200; max-width: 420px; margin: 0 auto; padding: 14px 16px; border-radius: 14px; background: #fff; color: #0a0b0e; font-size: 14px; font-weight: 600; text-align: center; box-shadow: 0 16px 40px rgba(0, 0, 0, 0.6); opacity: 0; transform: translateY(16px); pointer-events: none; transition: 0.25s; }
#toast.on { opacity: 1; transform: none; }

@media (min-width: 560px) { .grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } .inside .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 345px) { .logo { font-size: 11.5px; } .topbar { padding: 9px 10px; } .bal { font-size: 12px; } .sell { font-size: 10px; gap: 2px; } .b-tab { font-size: 9.5px; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; } }
</style>
</head>
<body>
<div class="amb" id="amb"></div>
<canvas id="snow" aria-hidden="true"></canvas>
<div id="splashScreen"><div class="sp-card"></div><div class="sp-t">PACK RUSH</div></div>

<div class="topbar">
  <svg class="garland" id="garland" aria-hidden="true"></svg>
  <div class="logo"><svg class="hat" viewBox="0 0 24 20" aria-hidden="true"><path fill="#e5383b" d="M3 15C5 6 12 1 19 5C21.5 6.500 22.500 9 21.500 12C19.500 9 17.500 8 16.500 9L19 15Z"/><rect fill="#fff" x="1.500" y="13.600" width="19" height="4.800" rx="2.400"/><circle fill="#fff" cx="21.300" cy="12.300" r="2.500"/></svg>PACK RUSH<span class="online num" id="onlineNum">1</span></div>
  <div class="tools">
    <div class="lang-switch" id="langSwitch">
      <button type="button" class="lang-cur" aria-label="Til"><span id="langCur">UZ</span><svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg></button>
      <div class="lang-menu">
        <button type="button" class="lang-btn" data-lang="uz" onclick="setLang('uz')">UZ</button>
        <button type="button" class="lang-btn" data-lang="ru" onclick="setLang('ru')">RU</button>
        <button type="button" class="lang-btn" data-lang="en" onclick="setLang('en')">EN</button>
      </div>
    </div>
    <button class="snd-btn" id="sndBtn" onclick="toggleSound()" aria-label="Sound"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg></button>
    <button class="bal num" onclick="goTab('shop')" aria-label="Token"><span class="coin"></span><span id="balVal">0</span><i>+</i></button>
  </div>
</div>

<div class="live" id="live"></div>

<div class="wrap">
  <div class="sub-tabs" id="caseTabs">
    <button type="button" class="sub-tab active" data-s="cases" onclick="goTab('cases')" data-i18n="nav_cases">Keyslar</button>
    <button type="button" class="sub-tab" data-s="battle" onclick="goTab('battle')" data-i18n="nav_battle">Battle</button>
  </div>

  <div id="cases" class="sec active">
    <button type="button" class="ny-line num" id="nyLine" onclick="nyFire()"></button>
    <div class="rail" id="rail"></div>
    <div class="hero" id="hero"></div>
    <h2 data-i18n="all_packs">Barcha keyslar</h2>
    <div id="packList"></div>
  </div>

  <div id="battle" class="sec">
    <div class="blk">
      <div id="battleOut"></div>
      <select id="battleSelect" class="inp" aria-label="Keys"></select>
      <button class="btn wide" id="battleBtn" data-i18n="battle_btn" onclick="startBattle()">Jangni boshlash</button>
      <p style="margin-top:14px;" data-i18n="battle_desc"></p>
    </div>
  </div>

  <div id="profHead" style="display:none;">
    <div class="prof" id="profCard"></div>
    <div class="sub-tabs">
      <button type="button" class="sub-tab" data-s="my" onclick="goTab('my')" data-i18n="nav_team"></button>
      <button type="button" class="sub-tab" data-s="refs" onclick="goTab('refs')" data-i18n="nav_refs"></button>
      <button type="button" class="sub-tab" id="bonusTab" data-s="bonus" onclick="goTab('bonus')" data-i18n="nav_bonus"></button>
    </div>
  </div>

  <div id="bonus" class="sec">
    <div class="blk">
      <h3 data-i18n="streak_title"></h3>
      <div class="streak" id="streakGrid"></div>
      <button class="btn wide" id="dailyBtn" onclick="openPenalty()"></button>
    </div>
    <div id="sponsorList"></div>
    <div class="blk">
      <h3 data-i18n="promo_title"></h3>
      <div class="join">
        <input id="promoInp" class="inp" data-i18n-ph="promo_ph" />
        <button class="btn" data-i18n="promo_btn" onclick="applyPromo()"></button>
      </div>
    </div>
  </div>

  <div id="refs" class="sec">
    <div class="blk">
      <h3 data-i18n="ref_title"></h3>
      <p data-i18n="ref_desc"></p>
      <input id="refLinkInp" class="inp" readonly aria-label="Referal" />
      <div class="two">
        <button class="btn ghost" data-i18n="copy_btn" onclick="copyRef()"></button>
        <button class="btn" data-i18n="share_btn" onclick="shareRef()"></button>
      </div>
    </div>
    <div class="blk">
      <h3><span data-i18n="ref_list"></span> <span class="num" id="refTotal"></span></h3>
      <div id="myRefList" style="margin-top:8px;"></div>
    </div>
  </div>

  <div id="coins" class="sec">
    <div class="blk">
      <h3 data-i18n="coins_title"></h3>
      <p data-i18n="coins_desc"></p>
      <p id="daysStatus" style="color:var(--token);font-weight:600;"></p>
      <input id="efIdInp" class="inp" data-i18n-ph="efid_ph" />
      <div id="coinExGrid"></div>
    </div>
  </div>

  <div id="my" class="sec"><div id="sellAll"></div><div class="grid" id="myGrid"></div></div>
  <div id="all" class="sec"><div class="grid" id="allGrid"></div></div>

  <div id="shop" class="sec">
    <div class="blk">
      <h3 data-i18n="shop_title"></h3>
      <p data-i18n="shop_desc"></p>
      <div id="shopGrid"></div>
    </div>
  </div>

  <div id="top" class="sec">
    <div class="blk">
      <h3 data-i18n="top_title" style="margin-bottom:8px;"></h3>
      <div id="refTopList"></div>
      <div id="refTopTimer" class="timer num"></div>
    </div>
  </div>
</div>

<div class="bottom-nav">
  <button class="b-tab active" data-t="cases" onclick="goTab('cases')">
    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.6 20 6.8 12 11 4 6.8Z"/><path d="M3 9.2 11 13.4V21.4L3 17.2Z"/><path d="M21 9.2 13 13.4V21.4L21 17.2Z"/></svg>
    <span data-i18n="nav_cases">Keyslar</span>
  </button>
  <button class="b-tab" data-t="coins" onclick="goTab('coins')">
    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true"><path fill-rule="evenodd" d="M12 2.5a9.5 9.5 0 1 0 0 19a9.5 9.5 0 1 0 0-19ZM12 7.2 16.8 12 12 16.8 7.2 12Z"/></svg>
    <span data-i18n="nav_coins">Coins</span>
  </button>
  <button class="b-tab" data-t="all" onclick="goTab('all')">
    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7.5" height="10" rx="1.5"/><rect x="13.5" y="3" width="7.5" height="6" rx="1.5"/><rect x="3" y="16" width="7.5" height="5" rx="1.5"/><rect x="13.5" y="12" width="7.5" height="9" rx="1.5"/></svg>
    <span data-i18n="nav_cards">Kartalar</span>
  </button>
  <button class="b-tab" data-t="top" onclick="goTab('top')">
    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h10v7a5 5 0 0 1-10 0Z"/><path fill="none" stroke-width="2" d="M7 5.5H3.8V7A3.4 3.4 0 0 0 7.4 10.4M17 5.5h3.2V7a3.4 3.4 0 0 1-3.6 3.4"/><path d="M11 14.5h2V18h3.2v2.6H7.8V18H11Z"/></svg>
    <span data-i18n="nav_top">Top-5</span>
  </button>
  <button class="b-tab" id="profTab" data-t="profile" onclick="goTab('my')">
    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="7.6" r="4.4"/><path d="M3.8 21a8.2 7 0 0 1 16.4 0Z"/></svg>
    <span data-i18n="nav_profile">Profil</span>
  </button>
</div>
<div class="stage" id="stage">
  <button class="st-x" onclick="closeStage()" aria-label="Close">✕</button>
  <div class="st-body" id="stBody"></div>
</div>
<div id="flash"></div>
<div id="toast" role="status"></div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  try { tg.setHeaderColor("#0a0b0e"); tg.setBackgroundColor("#0a0b0e"); } catch (e) {}
}
const urlParams = new URLSearchParams(window.location.search);
let tgUser = tg?.initDataUnsafe?.user;
if (!tgUser?.id && tg?.initData) {
  try {
    const rawUser = new URLSearchParams(tg.initData).get("user");
    if (rawUser) tgUser = JSON.parse(rawUser);
  } catch (e) {}
}
const rawUid = Number(urlParams.get("uid") || urlParams.get("user_id") || 0);
const user = tgUser?.id
  ? tgUser
  : (rawUid > 0 ? { id: rawUid, first_name: "Manager", username: "" } : null);

/* Profil rasmi: Telegram bersa o'sha, bermasa yoki ochilmasa bot orqali olinadi. Rasm yo'q bo'lsa ism harfi turadi */
let avatar = user?.photo_url || "";
let avatarAsked = false;
async function loadAvatar() {
  if (avatarAsked) return;
  avatarAsked = true;
  try {
    const r = await fetch("/api/avatar", { headers: AUTH });
    if (r.status !== 200) return;
    avatar = URL.createObjectURL(await r.blob());
    render();
  } catch (e) {}
}
function avatarFail(img) {
  img.remove();
  avatar = "";
  loadAvatar();
}

const COIN = `<span class="coin"></span>`;
let STATE = { cases: [], players: [], packages: [], coin_packages: [], sponsors: [], live_drops: [], online: 1, bot_username: "", bulk: { count: 10, pay: 9 }, me: { tokens: 0, ref_count: 0, daily_streak: 0, next_day: 1, next_daily_reward: 50, inventory: [] } };
let activeCase = null;
let busy = false;
let heroIdx = -1;
let soundOn = true;
let audioCtx = null;
let lastBattle = null;

/* ===== TARJIMALAR: barcha yozuvlar shu yerda. {x} o'rniga qiymat qo'yiladi ===== */
const I18N = {
  uz: {
    bulk_btn: "{n} ta ochish", bulk_hint: "{n} ta ochsangiz, {p} tasiga toʻlaysiz",
    all_packs: "Barcha keyslar", inside: "Keys ichida", live_empty: "Hali hech kim karta tushirmadi",
   
    ny_left: "{y}-yilgacha:", ny_happy: "Yangi {y}-yilingiz muborak!", free: "TEKIN", free_btn: "Tekin ochish", free_hint: "Har kimga 1 marta, 31-dekabr 23:59 gacha", free_done: "Ochilgan", free_got: "Sizga {n} tushdi", free_who: "Ichida kim bor?", free_secret: "Bu sir 🤫 Faqat ochgan odam biladi.",
    again: "Yana ochish", close: "Yopish", total: "Jami qiymati",
    nav_cases: "Keyslar", nav_battle: "Battle", nav_bonus: "Bonuslar", nav_team: "Jamoam", nav_profile: "Profil", nav_refs: "Referallarim",
    prof_cards: "Kartalar", prof_value: "Jamoa qiymati", prof_refs: "Referallar", prof_days: "Botda {n} kun",
    ref_list: "Taklif qilganlarim", ref_none: "Hali hech kimni taklif qilmadingiz. Havolangizni doʻstlaringizga yuboring!",
    nav_coins: "Coins", nav_cards: "Kartalar", nav_top: "Top-5",
    token: "Token", som: "so'm", day: "{d}-kun",
    daily_btn: "{d}-kun: penalti tepish (+{r} Token)", pen_wait: "Keyingi penaltigacha {h} soat",
    pen_title: "Kunlik penalti", pen_hint: "Darvozadan nuqta tanlang. Gol: <b>+{r}</b>, darvozabon ushlasa: <b>+{s}</b>",
    pen_goal: "GOL!", pen_save: "Darvozabon ushladi!", pen_spot: "{n}-nuqta",
    streak_title: "7 kunlik seriya (Daily Streak)",
    battle_title: "Keys Battle (1v1)",
    battle_desc: "Bot bilan bir xil keys oching! Kimga qimmatroq karta tushsa, <b>ikkala kartani ham</b> oʻsha oladi. Yutqazsangiz, oʻz kartangiz ham botga ketadi.",
    battle_btn: "Jangni boshlash",
    battle_you: "Siz", battle_bot: "Bot",
    battle_win: "GʻALABA! Ikkala karta ham sizniki!", battle_lose: "Yutqazdingiz! Ikkala karta botga ketdi.",
    sponsor_title: "Homiy kanal: {c}",
    sponsor_desc: "Kanalga obuna boʻling va <b>+{r} Token</b> oling!",
    sponsor_done: "Bonus olingan", sponsor_sub: "1. Obuna boʻlish", sponsor_check: "2. Tekshirish (+{r})",
    ref_title: "Doʻstlarni taklif qilish (+500 Token)",
    ref_desc: "Har bir taklif qilingan doʻst uchun <b>+500 Token</b> oling!",
    copy_btn: "Nusxalash", share_btn: "Ulashish", copied: "Referal havola nusxalandi!",
    share_text: "PackRush — eFootball Arena! Afsonaviy kartalar va keyslar oching:",
    promo_title: "Promokod", promo_ph: "Promokodni kiriting...", promo_btn: "Faollashtirish",
    coins_title: "Token ➔ eFootball Coins",
    coins_desc: "Botga kirganingizga <b>7 kun</b> toʻlgach, tokenlaringizni eFootball Coin'ga almashtirishingiz mumkin.",
    coins_open: "Sizda {n} kunlik staj bor — coin chiqarish ochiq!",
    coins_wait: "Coin chiqarish ochilishiga yana {left} kun qoldi ({n}/7 kun)",
    efid_ph: "eFootball User ID (masalan: 123-456-789)",
    efid_need: "Avval eFootball User ID raqamingizni kiriting!",
    exchange_btn: "Almashtirish",
    shop_title: "Token sotib olish",
    shop_desc: "Telegram Stars orqali avtomatik yoki Uzcard/Humo karta orqali toʻlang.",
    card_btn: "Karta orqali", open_in_tg: "Telegram ichidan oching",
    empty_inv: "Hozircha oʻyinchilar yoʻq. Keys oching!",
    sell_btn: "Sotish", sell_all: "Barchasini sotish", sell_ask: "{n} ta kartangizning hammasi {sum} ga sotiladi. Buni qaytarib boʻlmaydi.", cancel: "Bekor qilish", open_btn: "Ochish", won_label: "Tabriklaymiz! Sizga tushdi:",
    top_title: "🏆 Top-5 Referal Reyting", top_empty: "Hozircha referal qilganlar yoʻq.", top_ref: "ref",
    top_end: "Turnir yakunlandi!", top_left: "Tugashiga:", days_short: "kun",
    loading: "Yuklanmoqda...", load_error: "Yuklashda xato.", error: "Xatolik yuz berdi",
  },
  ru: {
    bulk_btn: "Открыть {n}", bulk_hint: "Откройте {n}, заплатите за {p}",
    all_packs: "Все кейсы", inside: "Внутри кейса", live_empty: "Пока никто не открыл карту",
   
    ny_left: "До {y} года:", ny_happy: "С Новым {y} годом!", free: "БЕСПЛАТНО", free_btn: "Открыть бесплатно", free_hint: "1 раз каждому, до 31 декабря 23:59", free_done: "Открыт", free_got: "Вам выпал: {n}", free_who: "Кто внутри?", free_secret: "Это секрет 🤫 Узнает только тот, кто откроет.",
    again: "Открыть ещё", close: "Закрыть", total: "Общая ценность",
    nav_cases: "Кейсы", nav_battle: "Баттл", nav_bonus: "Бонусы", nav_team: "Команда", nav_profile: "Профиль", nav_refs: "Мои рефералы",
    prof_cards: "Карты", prof_value: "Ценность", prof_refs: "Рефералы", prof_days: "Дней в боте: {n}",
    ref_list: "Приглашённые мной", ref_none: "Вы ещё никого не пригласили. Отправьте ссылку друзьям!",
    nav_coins: "Монеты", nav_cards: "Карты", nav_top: "Топ-5",
    token: "токенов", som: "сум", day: "День {d}",
    daily_btn: "День {d}: пробить пенальти (+{r} токенов)", pen_wait: "До следующего пенальти, ч: {h}",
    pen_title: "Ежедневный пенальти", pen_hint: "Выберите точку в воротах. Гол: <b>+{r}</b>, сейв вратаря: <b>+{s}</b>",
    pen_goal: "ГОЛ!", pen_save: "Вратарь отбил!", pen_spot: "Точка {n}",
    streak_title: "Серия 7 дней",
    battle_title: "Баттл кейсов (1v1)",
    battle_desc: "Откройте один и тот же кейс с ботом! Кому выпадет карта дороже, тот забирает <b>обе карты</b>. При проигрыше ваша карта тоже уходит боту.",
    battle_btn: "Начать бой",
    battle_you: "Вы", battle_bot: "Бот",
    battle_win: "ПОБЕДА! Обе карты ваши!", battle_lose: "Вы проиграли! Обе карты забрал бот.",
    sponsor_title: "Канал спонсора: {c}",
    sponsor_desc: "Подпишитесь на канал и получите <b>+{r} токенов</b>!",
    sponsor_done: "Бонус получен", sponsor_sub: "1. Подписаться", sponsor_check: "2. Проверить (+{r})",
    ref_title: "Пригласить друзей (+500 токенов)",
    ref_desc: "За каждого приглашённого друга получите <b>+500 токенов</b>!",
    copy_btn: "Копировать", share_btn: "Поделиться", copied: "Реферальная ссылка скопирована!",
    share_text: "PackRush — eFootball Arena! Открывай легендарные карты и кейсы:",
    promo_title: "Промокод", promo_ph: "Введите промокод...", promo_btn: "Активировать",
    coins_title: "Токены ➔ eFootball Coins",
    coins_desc: "Через <b>7 дней</b> после входа в бота вы сможете обменять токены на eFootball Coins.",
    coins_open: "Дней в боте: {n}. Вывод монет открыт!",
    coins_wait: "До открытия вывода монет осталось дней: {left} ({n}/7)",
    efid_ph: "eFootball User ID (например: 123-456-789)",
    efid_need: "Сначала введите свой eFootball User ID!",
    exchange_btn: "Обменять",
    shop_title: "Купить токены",
    shop_desc: "Оплатите автоматически через Telegram Stars или картой Uzcard/Humo.",
    card_btn: "Картой", open_in_tg: "Откройте внутри Telegram",
    empty_inv: "Пока нет игроков. Откройте кейс!",
    sell_btn: "Продать", sell_all: "Продать все", sell_ask: "Все ваши карты ({n}) будут проданы за {sum}. Отменить это нельзя.", cancel: "Отмена", open_btn: "Открыть", won_label: "Поздравляем! Вам выпал:",
    top_title: "🏆 Топ-5 рефералов", top_empty: "Пока никто не пригласил друзей.", top_ref: "реф.",
    top_end: "Турнир завершён!", top_left: "До конца:", days_short: "дн.",
    loading: "Загрузка...", load_error: "Ошибка загрузки.", error: "Произошла ошибка",
  },
  en: {
    bulk_btn: "Open {n}", bulk_hint: "Open {n}, pay for {p}",
    all_packs: "All cases", inside: "Inside the case", live_empty: "No cards opened yet",
   
    ny_left: "Until {y}:", ny_happy: "Happy New Year {y}!", free: "FREE", free_btn: "Open for free", free_hint: "Once per player, until Dec 31, 23:59", free_done: "Opened", free_got: "You got {n}", free_who: "Who is inside?", free_secret: "It is a secret 🤫 Only those who open it will know.",
    again: "Open again", close: "Close", total: "Total value",
    nav_cases: "Cases", nav_battle: "Battle", nav_bonus: "Bonuses", nav_team: "My Team", nav_profile: "Profile", nav_refs: "My referrals",
    prof_cards: "Cards", prof_value: "Team value", prof_refs: "Referrals", prof_days: "Days in the bot: {n}",
    ref_list: "People I invited", ref_none: "You have not invited anyone yet. Send your link to friends!",
    nav_coins: "Coins", nav_cards: "Cards", nav_top: "Top-5",
    token: "Tokens", som: "UZS", day: "Day {d}",
    daily_btn: "Day {d}: take the penalty (+{r} Tokens)", pen_wait: "Hours until the next penalty: {h}",
    pen_title: "Daily penalty", pen_hint: "Pick a spot in the goal. Goal: <b>+{r}</b>, saved: <b>+{s}</b>",
    pen_goal: "GOAL!", pen_save: "Saved by the keeper!", pen_spot: "Spot {n}",
    streak_title: "7-Day Streak",
    battle_title: "Case Battle (1v1)",
    battle_desc: "Open the same case as the bot! Whoever gets the more expensive card takes <b>both cards</b>. If you lose, your card goes to the bot too.",
    battle_btn: "Start Battle",
    battle_you: "You", battle_bot: "Bot",
    battle_win: "VICTORY! Both cards are yours!", battle_lose: "You lost! The bot took both cards.",
    sponsor_title: "Sponsor channel: {c}",
    sponsor_desc: "Subscribe to the channel and get <b>+{r} Tokens</b>!",
    sponsor_done: "Bonus claimed", sponsor_sub: "1. Subscribe", sponsor_check: "2. Check (+{r})",
    ref_title: "Invite Friends (+500 Tokens)",
    ref_desc: "Get <b>+500 Tokens</b> for each invited friend!",
    copy_btn: "Copy", share_btn: "Share", copied: "Referral link copied!",
    share_text: "PackRush — eFootball Arena! Open legendary cards and cases:",
    promo_title: "Promo Code", promo_ph: "Enter promo code...", promo_btn: "Apply",
    coins_title: "Tokens ➔ eFootball Coins",
    coins_desc: "<b>7 days</b> after joining the bot, you can exchange your tokens for eFootball Coins.",
    coins_open: "Days in the bot: {n}. Coin withdrawal is open!",
    coins_wait: "Days until coin withdrawal opens: {left} ({n}/7)",
    efid_ph: "eFootball User ID (e.g. 123-456-789)",
    efid_need: "Enter your eFootball User ID first!",
    exchange_btn: "Exchange",
    shop_title: "Buy Tokens",
    shop_desc: "Pay automatically with Telegram Stars or by Uzcard/Humo card.",
    card_btn: "By card", open_in_tg: "Open this inside Telegram",
    empty_inv: "No players yet. Open a case!",
    sell_btn: "Sell", sell_all: "Sell all", sell_ask: "All your cards ({n}) will be sold for {sum}. This cannot be undone.", cancel: "Cancel", open_btn: "Open", won_label: "Congratulations! You got:",
    top_title: "🏆 Top-5 Referral Ranking", top_empty: "No referrals yet.", top_ref: "refs",
    top_end: "Tournament finished!", top_left: "Ends in:", days_short: "d",
    loading: "Loading...", load_error: "Failed to load.", error: "Something went wrong",
  },
};

/* Server xabarlari: [o'zbekcha matn, ruscha, inglizcha]. * — o'zgaruvchan qism, tarjimada {0}, {1} */
const SERVER_MSG = [
  ["✅ * ta karta sotildi: +* Token", "✅ Продано карт: {0}. +{1} токенов", "✅ Cards sold: {0}. +{1} Tokens"],
  ["Sotiladigan karta yoʻq", "Нет карт для продажи", "There are no cards to sell"],
  ["Oʻyin yangilandi! Bot sizga yangi tugma yubordi: ilovani yopib, shu tugmadan kiring.", "Игра обновлена! Бот отправил вам новую кнопку: закройте приложение и войдите через неё.", "The game was updated! The bot sent you a new button: close the app and enter with it."],
  ["Toʻlov oynasi ochilmadi. Birozdan keyin qayta urinib koʻring.", "Не удалось открыть оплату. Попробуйте чуть позже.", "Could not open the payment. Please try again a little later."],
  ["Kirish tasdiqlanmadi. Botga /start yuborib, oʻyinni qayta oching.", "Вход не подтверждён. Отправьте боту /start и откройте игру заново.", "Sign-in could not be verified. Send /start to the bot and reopen the game."],
  ["Coin almashtirish vaqtincha ishlamayapti", "Обмен на монеты временно недоступен", "Coin exchange is temporarily unavailable"],
  ["Notoʻgʻri son", "Неверное количество", "Invalid count"],
  ["Keys topilmadi", "Кейс не найден", "Case not found"],
  ["Yangi yil sovgʻasi tugagan", "Новогодний подарок закончился", "The New Year gift is over"],
  ["Siz bu sovgʻani allaqachon olgansiz", "Вы уже получили этот подарок", "You have already claimed this gift"],
  ["⚠️ Homiy kanaldan chiqib ketganingiz uchun -* Token yechildi!", "⚠️ Вы вышли из канала спонсора, списано {0} токенов!", "⚠️ You left the sponsor channel, {0} Tokens were deducted!"],
  ["Token yetarli emas!", "Недостаточно токенов!", "Not enough Tokens!"],
  ["Token yetarli emas! Kerak: * Token.", "Недостаточно токенов! Нужно: {0}.", "Not enough Tokens! Required: {0}."],
  ["Server xatosi: *", "Ошибка сервера: {0}", "Server error: {0}"],
  ["DB ulanmagan", "База данных не подключена", "Database is not connected"],
  ["Bu karta allaqachon sotilgan yoki topilmadi", "Эта карта уже продана или не найдена", "This card is already sold or was not found"],
  ["Foydalanuvchi topilmadi", "Пользователь не найден", "User not found"],
  ["Keyingi kunlik bonusga * soat bor!", "До следующего бонуса осталось часов: {0}", "Hours until the next daily bonus: {0}"],
  ["🔥 *-kunlik seriya! +* Token qoʻshildi!", "🔥 Серия, день {0}! Начислено +{1} токенов!", "🔥 Day {0} streak! +{1} Tokens added!"],
  ["Kanal topilmadi", "Канал не найден", "Channel not found"],
  ["Siz bu kanal uchun bonus olgansiz!", "Вы уже получили бонус за этот канал!", "You have already claimed the bonus for this channel!"],
  ["Avval * kanaliga obuna boʻling!", "Сначала подпишитесь на канал {0}!", "Subscribe to {0} first!"],
  ["Avval * kanaliga obuna boʻling (yoki bot kanalda admin emas).", "Сначала подпишитесь на канал {0} (или бот не админ канала).", "Subscribe to {0} first (or the bot is not an admin there)."],
  ["✅ Obuna tasdiqlandi! +* Token qoʻshildi!", "✅ Подписка подтверждена! Начислено +{0} токенов!", "✅ Subscription confirmed! +{0} Tokens added!"],
  ["Promokod yaroqsiz yoki tugagan", "Промокод недействителен или закончился", "The promo code is invalid or used up"],
  ["Siz bu promokoddan foydalangansiz", "Вы уже использовали этот промокод", "You have already used this promo code"],
  ["✅ +* Token qoʻshildi!", "✅ Начислено +{0} токенов!", "✅ +{0} Tokens added!"],
  ["Paket topilmadi", "Пакет не найден", "Package not found"],
  ["BOT_TOKEN sozlanmagan", "BOT_TOKEN не настроен", "BOT_TOKEN is not configured"],
  ["eFootball ID ni kiriting!", "Введите eFootball ID!", "Enter your eFootball ID!"],
  ["✅ * uchun soʻrov yuborildi! Tez orada hisobingizga tushiriladi.", "✅ Заявка на {0} отправлена! Скоро монеты поступят на ваш счёт.", "✅ Request for {0} sent! The coins will be credited soon."],
  ["Noto‘g‘ri paket tanlandi", "Выбран неверный пакет", "Invalid package selected"],
  ["Baza ulanmagan", "База данных не подключена", "Database is not connected"],
  ["Coin chiqarish uchun botga kirganingizga 7 kun to‘lishi kerak. Yana * kun qoldi!", "Вывод монет доступен через 7 дней после входа в бота. Осталось дней: {0}", "Coins can be withdrawn 7 days after joining the bot. Days left: {0}"],
  ["Haftasiga faqat 1 marta coin chiqarish mumkin!", "Выводить монеты можно только 1 раз в неделю!", "Coins can be withdrawn only once a week!"],
  ["Arizangiz qabul qilindi! 24 soat ichida eFootball hisobingizga tushiriladi.", "Заявка принята! Монеты поступят на ваш счёт eFootball в течение 24 часов.", "Request accepted! The coins will reach your eFootball account within 24 hours."],
];

function getCurrentLang() {
  const saved = localStorage.getItem("packrush_lang");
  return ["uz", "ru", "en"].includes(saved) ? saved : "uz";
}
let LANG = getCurrentLang();

function fillVars(text, vars) {
  return Object.keys(vars).reduce((s, k) => s.split("{" + k + "}").join(vars[k]), text);
}
function tr(key, vars = {}) {
  return fillVars(I18N[LANG][key] ?? I18N.uz[key] ?? key, vars);
}
function matchTemplate(tpl, s) {
  const parts = tpl.split("*");
  if (!s.startsWith(parts[0])) return null;
  let pos = parts[0].length;
  const vals = [];
  for (let i = 1; i < parts.length; i++) {
    const at = i === parts.length - 1 ? s.length - parts[i].length : s.indexOf(parts[i], pos);
    if (at < pos || !s.startsWith(parts[i], at)) return null;
    vals.push(s.slice(pos, at));
    pos = at + parts[i].length;
  }
  return pos === s.length ? vals : null;
}
function trServer(msg) {
  if (LANG === "uz" || !msg) return msg;
  for (const [uz, ru, en] of SERVER_MSG) {
    const vals = matchTemplate(uz, msg);
    if (vals) return fillVars(LANG === "ru" ? ru : en, { ...vals });
  }
  return msg;
}

/* ===== YORDAMCHILAR ===== */
const $ = (id) => document.getElementById(id);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const fmt = (n) => Number(n || 0).toLocaleString("en-US");
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
}
/* Faqat o'zgargan bo'lsa yangilaydi: har 8 soniyada ekran sakramaydi */
function setHTML(id, html) {
  const el = $(id);
  if (el._h === html) return false;
  el._h = html;
  el.innerHTML = html;
  return true;
}
let toastTimer = 0;
function toast(msg) {
  if (!msg) return;
  $("toast").textContent = msg;
  $("toast").classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").classList.remove("on"), 3200);
}
/* Server foydalanuvchini shu imzolar orqali taniydi, user_id ga ishonmaydi */
const AUTH = {
  "X-Init-Data": tg?.initData || "",
  "X-Auth-Link": ["uid", "exp", "sig"].map((k) => urlParams.get(k) || "").join("."),
};
async function api(url, body = null) {
  const opts = body ? { method: "POST", headers: { ...AUTH, "Content-Type": "application/json" }, body: JSON.stringify(body) } : { method: "GET", headers: AUTH };
  const r = await fetch(url, opts);
  return r.json();
}
function playTone(freq, dur = 0.06, type = "sine", vol = 0.08) {
  if (!soundOn) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = type;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(vol, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + dur);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + dur);
  } catch (e) {}
}
function playWinSound() {
  [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => playTone(f, 0.18, "triangle", 0.12), i * 95));
}
function toggleSound() {
  soundOn = !soundOn;
  $("sndBtn").style.opacity = soundOn ? "1" : "0.4";
  if (soundOn) playTone(600, 0.07);
}
function haptic(kind) {
  try { tg?.HapticFeedback?.impactOccurred(kind); } catch (e) {}
}

/* ===== 3D KARTA VA PAK ===== */
const RAR_COLOR = { "r-big": "#ffbf2e", "r-epic": "#ff4f8f", "r-high": "#45b8ff", "r-base": "#8ea2bd" };
function rarClass(r) {
  const k = (r || "").toLowerCase();
  if (k.includes("big")) return "r-big";
  if (k.includes("epic")) return "r-epic";
  if (k.includes("highlight")) return "r-high";
  return "r-base";
}
const PACK_COLORS = {
  c01: ["#2f8dff", "#0c2a6b"], c02: ["#2456d6", "#8f1238"], c03: ["#e8303a", "#5d0a14"],
  c04: ["#17b892", "#06463f"], c05: ["#6a78ff", "#1d1c63"], c06: ["#f0b429", "#7a3f06"],
  c07: ["#8fa3bf", "#26344a"], c08: ["#ff5a30", "#6b1206"], c09: ["#a04dff", "#33106b"],
  c10: ["#d8b25a", "#4a1237"], ny2027: ["#2fa562", "#0a3a22"],
};
/* Karuseldagi packlar: tekin sovg'a bor bo'lsa, ochilishda o'rtada turadi */
const packs = () => { const l = [...(STATE.cases || [])]; if (STATE.free_case) l.splice(3, 0, STATE.free_case); return l; };
const packColor = (id) => PACK_COLORS[id] || ["#5d7090", "#1d2636"];
const shortName = (n) => String(n || "").split("(")[0].trim();
function cardHTML(p, cls = "") {
  const ini = shortName(p.name).split(" ").map((w) => w[0]).join("").slice(0, 2);
  return `<div class="pc ${rarClass(p.rarity)} ${cls}" data-tilt><div class="pc-in">
    <div class="pc-face"><span class="pc-ini">${esc(ini)}</span>${p.img ? `<img src="${esc(p.img)}" alt="" loading="lazy" onerror="this.remove()">` : ""}<span class="pc-tag num">${p.ovr}<small>${esc(p.pos)}</small></span><span class="foil"></span></div>
    <div class="pc-back">PR</div></div></div>`;
}
/* Pack qalinligi yumaloq qatlamlardan: [chuqurlik, torayish, soya]. Ochilish oynasidagi katta packda qatlam ko'proq */
const PACK_LAYERS = [[-0.04, 0.004, 0.5], [-0.018, 0, 0.5], [0.018, 0, 0.42], [0.04, 0.004, 0.28], [0.055, 0.007, 0.14]];
const PACK_LAYERS_BIG = [[-0.058, 0.007, 0.3], [-0.047, 0.004, 0.4], [-0.035, 0.002, 0.48], [-0.022, 0, 0.52], [-0.01, 0, 0.54], [0.01, 0, 0.48], [0.022, 0, 0.4], [0.035, 0.002, 0.3], [0.047, 0.004, 0.2], [0.058, 0.007, 0.1]];
/* Pack ustidagi qor. Har bir pack o'z seed'idan (pack id) alohida qor oladi: seed bir xil bo'lsa qor ham doim bir xil.
   Birlik: pack eni 1000. Yuqorisi pack tishlarini takrorlaydi, pasti payvand (0..88) ichida tugaydi. "bk" - orqa tomoni */
function seedRandom(seed) {
  let h = 2166136261;
  for (const ch of seed) h = Math.imul(h ^ ch.codePointAt(0), 16777619);
  return () => {
    h = (h + 0x6D2B79F5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const SNOW_CAPS = {};
function snowPath(seed) {
  if (SNOW_CAPS[seed]) return SNOW_CAPS[seed];
  const rnd = seedRandom("qor-" + seed);
  const R = (a, b) => a + rnd() * (b - a);
  const TEETH = 19;
  const heaps = Array.from({ length: 2 + Math.floor(R(0, 3)) }, () => [R(40, 960), R(70, 190), R(6, 13)]);
  const heap = (x) => Math.min(13, heaps.reduce((s, [c, wd, hg]) => s + hg * Math.exp(-(((x - c) / wd) ** 2)), 0));
  const p = [[-7, 34], [-9, 6]];
  for (let i = 0; i <= TEETH * 2; i++) {
    const x = (i * 500) / TEETH;
    p.push([x, (i % 2 ? -16 : 9) - heap(x) + R(-1.5, 1.5)]);
  }
  p.push([1009, 6], [1007, 34], [1005, R(46, 66)], [R(976, 990), R(48, 92)], [R(948, 962), R(36, 48)]);
  const often = R(0.3, 0.9), thick = R(0.7, 1.5), big = R(0.75, 1.7);  // shu packning qori: tomchi soni, qalinligi, yirikligi
  let x = 945;
  while (x > 130) {
    x -= R(28, 80);
    p.push([x, R(25, 40) * thick]);
    if (rnd() < often && x > 150) {
      const half = R(16, 27) * big;
      const long = R(56, 98);
      p.push([x - half * 0.7, R(36, 48)], [x - half * 1.6, long], [x - half * 2.4, long * R(0.7, 0.95)], [x - half * 3.3, R(34, 46)]);
      x -= half * 3.3;
    }
  }
  p.push([R(46, 60), R(34, 48)], [R(12, 26), R(48, 92)], [-5, R(44, 64)]);
  p.forEach((a) => { a[1] = Math.min(a[1], 86); });
  const f = (a, b) => `${Math.round(a)} ${Math.round(b)}`;
  const mid = (a, b) => f((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
  return (SNOW_CAPS[seed] = "M" + mid(p[p.length - 1], p[0]) + p.map((a, i) => `Q${f(a[0], a[1])} ${mid(a, p[(i + 1) % p.length])}`).join("") + "Z");
}
function snowCap(seed, side) {
  const d = snowPath(seed + side);
  return `<svg class="pk-cap ${side}" viewBox="-12 -36 1024 136" preserveAspectRatio="none" aria-hidden="true"><path fill="#0a1020" fill-opacity="0.3" transform="translate(0 7)" d="${d}"/><path fill="url(#snowG)" d="${d}"/></svg>`;
}
/* Pack ustidagi rasm: eng zo'r karta. Tekin packda sirli "?", ochilgach esa odamga tushgan karta */
const packArt = (c) => c.free && !c.player ? '<div class="pc pk-q"><b>?</b></div>' : cardHTML(c.player || c.cards[c.cards.length - 1]);
function packHTML(c, motion = "") {
  const [a, b] = packColor(c.id);
  const folds = '<i class="pk-n"></i>';
  return `<div class="pack ${c.free ? "xmas" : ""}" style="--a:${a};--b:${b}"><div class="pack-in ${motion}">
    ${motion ? `<i class="pk-b">${folds}</i>` : ""}<i class="pk-c"></i>${(motion ? PACK_LAYERS_BIG : PACK_LAYERS).map(([z, x, d]) => `<i class="pk-l" style="--z:${z};--x:${x};--d:${d}"></i>`).join("")}
    <div class="pk-f">${folds}<div class="pk-art">${packArt(c)}</div><div class="pk-t">PACK RUSH</div><span class="foil"></span></div>
    ${snowCap(c.id, "")}${motion ? snowCap(c.id, "bk") : ""}
  </div></div>`;
}
const cellHTML = (p, extra, cls = "") => `<div class="cell ${cls}">${cardHTML(p)}<div class="nm">${esc(shortName(p.name))}</div>${extra || `<div class="vl num">${COIN}${fmt(p.value)}</div>`}</div>`;

/* Barmoq yoki sichqoncha bilan qiyshaytirish */
let tilted = null;
document.addEventListener("pointermove", (e) => {
  const el = e.target.closest?.("[data-tilt]");
  if (tilted && tilted !== el) {
    ["--rx", "--ry", "--mx"].forEach((v) => tilted.style.removeProperty(v));
    tilted = null;
  }
  if (!el) return;
  tilted = el;
  const r = el.getBoundingClientRect();
  const x = (e.clientX - r.left) / r.width - 0.5;
  const y = (e.clientY - r.top) / r.height - 0.5;
  el.style.setProperty("--ry", x * 34 + "deg");
  el.style.setProperty("--rx", y * -24 + "deg");
  el.style.setProperty("--mx", 50 - x * 130 + "%");
});

/* Fon rangi faqat fon qatlamlariga beriladi: butun sahifa qayta hisoblanmaydi */
function setGlow(color) {
  ["amb", "stage"].forEach((id) => $(id).style.setProperty("--glow", color));
}

/* ===== 3D KARUSEL ===== */
function layoutRail() {
  const rail = $("rail");
  if (!rail.clientWidth) return;
  /* Avval hamma o'lcham o'qiladi, keyin yoziladi */
  const view = rail.clientWidth;
  const mid = rail.scrollLeft + view / 2;
  const step = rail.firstElementChild?.offsetWidth;
  const start = rail.firstElementChild?.offsetLeft;
  let best = 0;
  let bestDist = 1e9;
  [...rail.children].forEach((slot, i) => {
    const d = (start + step * (i + 0.5) - mid) / step;
    const c = Math.max(-2, Math.min(2, d));
    const dist = Math.abs(d);
    slot.firstElementChild.style.transform = `perspective(900px) translateX(${c * -16}%) translateZ(${Math.abs(c) * -130}px) rotateY(${c * -40}deg)`;
    slot.style.zIndex = 20 - Math.round(dist * 2);
    /* Ekrandan butunlay chiqib ketgan pack chizilmaydi: surish silliq bo'ladi */
    slot.style.visibility = (dist - 0.16 * Math.abs(c) - 0.6) * step > view / 2 ? "hidden" : "";
    slot.querySelector(".pack-in").classList.toggle("sway", dist < 0.3);
    if (dist < bestDist) { bestDist = dist; best = i; }
  });
  if (best !== heroIdx) setHero(best);
}
function setHero(i) {
  heroIdx = i;
  const c = packs()[i];
  if (!c) return;
  setGlow(packColor(c.id)[0]);
  renderHero();
}
function renderHero() {
  const c = packs()[heroIdx];
  if (!c) return;
  const bulk = STATE.bulk || { count: 10, pay: 9 };
  setHTML("hero", `<h1>${esc(c.title)}</h1><p>${esc(c.sub)}</p>
    <button class="btn num" ${c.player ? "disabled" : ""} onclick="openCase('${c.id}')">${c.player ? `✓ ${tr("free_done")}` : c.free ? `🎁 ${tr("free_btn")}` : `${tr("open_btn")} ${COIN} ${fmt(c.price)}`}</button>
    <div class="hint">${c.player ? tr("free_got", { n: esc(shortName(c.player.name)) }) : c.free ? tr("free_hint") : tr("bulk_hint", { n: bulk.count, p: bulk.pay })}</div>`);
}
function tapPack(i) {
  if (i === heroIdx) return openCase(packs()[i].id);
  const rail = $("rail");
  const slot = rail.children[i];
  rail.scrollTo({ left: slot.offsetLeft + slot.offsetWidth / 2 - rail.clientWidth / 2, behavior: "smooth" });
}
let railTick = false;
$("rail").addEventListener("scroll", () => {
  if (railTick) return;
  railTick = true;
  requestAnimationFrame(() => { railTick = false; layoutRail(); });
}, { passive: true });
window.addEventListener("resize", layoutRail);

/* ===== HOLATNI YANGILASH ===== */
const hideSplash = () => $("splashScreen").classList.add("hide");
setTimeout(hideSplash, 2500);
async function syncState() {
  if (!user || !user.id) return hideSplash();
  try {
    const fname = encodeURIComponent(user.first_name || "Manager");
    const uname = encodeURIComponent(user.username || "");
    const data = await api(`/api/state?user_id=${user.id}&first_name=${fname}&username=${uname}`);
    if (data?.error) {
      if (!STATE.cases.length) setHTML("hero", `<p style="padding:60px 10px 18px;">${esc(trServer(data.error))}</p><button class="btn" onclick="tg?.close()">${tr("close")}</button>`);
      else toast(trServer(data.error));
      return;
    }
    if (data?.me) STATE = { ...data, bot_username: data.bot_username || STATE.bot_username };
    render();
  } catch (e) {
    console.error("Sync error:", e);
  } finally {
    hideSplash();
  }
}
function render() {
  const me = STATE.me || {};
  const cases = STATE.cases || [];
  $("balVal").textContent = fmt(me.tokens);
  $("onlineNum").textContent = STATE.online || 1;
  $("refLinkInp").value = STATE.bot_username ? `https://t.me/${STATE.bot_username}?start=${user.id}` : tr("loading");
  const nextDay = me.next_day || 1;
  const nextRew = me.next_daily_reward || 50;
  $("dailyBtn").disabled = !me.can_daily;
  $("dailyBtn").textContent = me.can_daily ? tr("daily_btn", { d: nextDay, r: nextRew }) : tr("pen_wait", { h: Math.max(1, Math.ceil((me.daily_in || 0) / 3600)) });

  const drops = (STATE.live_drops || []).slice(0, 20);
  const hadDrops = !!$("live")._h;
  const changed = setHTML("live", drops.length
    ? drops.map((d) => `<div class="lv" data-k="${d.ts}" role="img" aria-label="${esc(d.player.name)}">${cardHTML(d.player)}</div>`).join("")
    : `<p>${tr("live_empty")}</p>`);
  if (changed) {
    $("live").classList.remove("fresh");
    if (hadDrops) { void $("live").offsetWidth; $("live").classList.add("fresh"); $("live").scrollTo({ left: 0, behavior: "smooth" }); }
  }

  const first = !$("rail")._h;
  if (setHTML("rail", packs().map((c, i) => `<div class="slot" role="button" tabindex="0" aria-label="${esc(c.title)}" onclick="tapPack(${i})" onkeydown="if(event.key==='Enter')tapPack(${i})">${packHTML(c)}</div>`).join("")) && cases.length) {
    if (first) {
      const slot = $("rail").children[Math.min(3, cases.length - 1)];
      $("rail").scrollLeft = slot.offsetLeft + slot.offsetWidth / 2 - $("rail").clientWidth / 2;
    }
    heroIdx = -1;
    layoutRail();
  }
  renderHero();
  setHTML("packList", (STATE.free_case ? [STATE.free_case, ...cases] : cases).map((c) => {
    const [a, b] = packColor(c.id);
    return `<button class="row" onclick="openCase('${c.id}')"><span class="mini" style="--a:${a};--b:${b}">${packArt(c)}</span><span class="g"><b>${esc(c.title)}</b><small>${esc(c.sub)}</small></span><span class="pr num">${c.free ? `<i class="free ${c.player ? "done" : ""}">${tr(c.player ? "free_done" : "free")}</i>` : COIN + fmt(c.price)}</span></button>`;
  }).join(""));

  const picked = $("battleSelect").value;
  if (setHTML("battleSelect", cases.map((c) => `<option value="${c.id}">${esc(c.title)} — ${fmt(c.price)} ${tr("token")}</option>`).join("")) && picked) $("battleSelect").value = picked;

  let st = "";
  /* 7 kun tugab, yangi bonus ochilgach, hisob yana 1-kundan ko'rsatiladi */
  const passed = me.can_daily && nextDay === 1 ? 0 : me.daily_streak || 0;
  for (let d = 1; d <= 7; d++) {
    const cls = d <= passed ? "done" : (d === nextDay ? "curr" : "");
    st += `<div class="st num ${cls}">${tr("day", { d })}<b>+${d * 50}</b></div>`;
  }
  setHTML("streakGrid", st);

  setHTML("sponsorList", (STATE.sponsors || []).map((s) => `
    <div class="blk"><h3>${tr("sponsor_title", { c: esc(s.channel) })}</h3><p>${tr("sponsor_desc", { r: s.reward })}</p>
    ${s.claimed ? `<button class="btn ghost wide" disabled>${tr("sponsor_done")}</button>` : `<div class="two">
      <button class="btn" data-ch="${esc(s.channel)}" onclick="openSponsor(this.dataset.ch)">${tr("sponsor_sub")}</button>
      <button class="btn ghost" data-ch="${esc(s.channel)}" onclick="checkSponsor(this.dataset.ch)">${tr("sponsor_check", { r: s.reward })}</button></div>`}
    </div>`).join(""));

  const inv = me.inventory || [];
  renderSellAll();
  setHTML("myGrid", inv.length
    ? inv.map((p) => cellHTML(p, `<button class="sell num" onclick="sellCard(${p.inv_id})">${tr("sell_btn")} ${COIN}${fmt(p.value)}</button>`)).join("")
    : `<p class="empty">${tr("empty_inv")}</p>`);
  setHTML("allGrid", (STATE.players || []).map((p) => cellHTML(p)).join(""));

  const days = me.days_passed || 0;
  /* Ism yonidagi karta: hozir qo'ldagi kartalarning eng zo'ri */
  const best = inv.reduce((a, p) => (!a || p.value > a.value || (p.value === a.value && p.ovr > a.ovr) ? p : a), null);
  const name = me.first_name || user.first_name || "Manager";
  const letter = esc(([...name][0] || "M").toUpperCase());
  setHTML("profCard", `<div class="ava"${best ? ` style="--rim:${RAR_COLOR[rarClass(best.rarity)]}"` : ""}>${letter}${avatar ? `<img src="${esc(avatar)}" alt="" onerror="avatarFail(this)">` : ""}</div>
    <div class="who"><b>${esc(name)}</b><small class="num">ID ${user.id}</small><small>${tr("prof_days", { n: days })}</small></div>
    ${best ? `<div class="best">${cardHTML(best)}</div>` : "<i></i>"}
    <div class="stats num"><div><b>${inv.length}</b><small>${tr("prof_cards")}</small></div><div><b>${COIN}${fmt(inv.reduce((n, p) => n + p.value, 0))}</b><small>${tr("prof_value")}</small></div><div><b>${me.ref_total || 0}</b><small>${tr("prof_refs")}</small></div></div>`);
  if (!avatar) loadAvatar();
  $("refTotal").textContent = me.ref_total || 0;
  $("profTab").classList.toggle("dot", !!me.can_daily);
  $("bonusTab").classList.toggle("dot", !!me.can_daily);

  $("daysStatus").textContent = days >= 7 ? tr("coins_open", { n: days }) : tr("coins_wait", { left: 7 - days, n: days });
  setHTML("coinExGrid", (STATE.coin_packages || []).map((cp) => `
    <div class="row"><span class="g"><b>${fmt(cp.coins)} Coins</b><small class="num">${COIN} ${fmt(cp.tokens_required)}</small></span>
    <button class="btn sm" onclick="exchangeCoin('${cp.id}')">${tr("exchange_btn")}</button></div>`).join(""));
  setHTML("shopGrid", (STATE.packages || []).map((pkg) => `
    <div class="row"><span class="g"><b class="num">${COIN} ${fmt(pkg.tokens)}</b><small>${esc(pkg.tag)}</small></span>
    <button class="btn sm num" onclick="buyStars('${pkg.id}')">⭐ ${pkg.stars}</button>
    <button class="btn sm ghost num" aria-label="${tr("card_btn")}" onclick="buyCard('${pkg.id}')">${esc(pkg.price_uzs.replace("so'm", tr("som")))}</button></div>`).join(""));
}

const PROFILE_TABS = ["my", "refs", "bonus"];
function goTab(t) {
  askSellAll(false);
  const inProfile = PROFILE_TABS.includes(t);
  playTone(520, 0.05, "sine", 0.05);
  document.querySelectorAll(".b-tab").forEach((b) => b.classList.toggle("active", b.dataset.t === (t === "battle" ? "cases" : inProfile ? "profile" : t)));
  const tabs = [...document.querySelectorAll(".b-tab")];
  const at = tabs.findIndex((b) => b.classList.contains("active")), bar = document.querySelector(".bottom-nav");
  bar.classList.toggle("none", at < 0);
  if (at >= 0) bar.style.setProperty("--i", at);
  $("profHead").style.display = inProfile ? "" : "none";
  $("caseTabs").style.display = ["cases", "battle"].includes(t) ? "" : "none";
  document.querySelectorAll(".sub-tab").forEach((b) => b.classList.toggle("active", b.dataset.s === t));
  document.querySelectorAll(".sec").forEach((s) => s.classList.toggle("active", s.id === t));
  $("amb").classList.toggle("dim", t !== "cases");
  window.scrollTo(0, 0);
  if (t === "cases") layoutRail();
  if (t === "top") loadRefTop();
  if (t === "refs") loadMyRefs();
}

/* ===== PAK OCHISH ===== */
function openCase(cid) {
  activeCase = packs().find((x) => x.id === cid);
  if (!activeCase || busy) return;
  playTone(620, 0.06, "triangle", 0.07);
  const c = activeCase;
  const bulk = STATE.bulk || { count: 10, pay: 9 };
  const top = new Set([...c.cards].sort((a, b) => b.value - a.value).slice(0, 5).map((p) => p.id));
  setGlow(packColor(c.id)[0]);
  document.body.classList.add("locked");
  $("stBody").innerHTML = `
    <div class="st-pack" data-tilt>${packHTML(c, "sway")}</div>
    <h1>${esc(c.title)}</h1>
    <div class="acts ${c.free ? "one" : ""}">${c.free ? `<button class="act main" ${c.player ? "disabled" : ""} onclick="openPack(1)"><b>${c.player ? `✓ ${tr("free_done")}` : `🎁 ${tr("free_btn")}`}</b><span>${c.player ? tr("free_got", { n: esc(shortName(c.player.name)) }) : tr("free_hint")}</span></button>` : `
      <button class="act" onclick="openPack(1)"><b>${tr("open_btn")}</b><span class="num">${COIN}${fmt(c.price)}</span></button>
      <button class="act main" onclick="openPack(${bulk.count})"><b>${tr("bulk_btn", { n: bulk.count })}</b><span class="num">${COIN}${fmt(c.price * bulk.pay)} <s>${fmt(c.price * bulk.count)}</s></span></button>`}
    </div>
    ${c.free ? (c.player ? "" : `<div class="secret"><h2>${tr("free_who")}</h2><p>${tr("free_secret")}</p></div>`) : `<div class="inside"><h2>${tr("inside")}</h2><div class="grid">${[...c.cards].reverse().map((p) => cellHTML(p, "", top.has(p.id) ? "top5" : "")).join("")}</div></div>`}`;
  $("stage").classList.add("open");
  $("stage").scrollTop = 0;
}
function closeStage() {
  if (busy) return;
  $("stage").classList.remove("open");
  document.body.classList.remove("locked");
  const c = packs()[heroIdx];
  if (c) setGlow(packColor(c.id)[0]);
}
async function openPack(count) {
  if (!activeCase || busy || activeCase.player) return;
  busy = true;
  document.querySelectorAll(".act").forEach((b) => { b.disabled = true; });
  $("stage").scrollTo({ top: 0, behavior: "smooth" });
  const box = document.querySelector("#stBody .pack-in");
  box.className = "pack-in shake";
  const rumble = setInterval(() => { playTone(90 + Math.random() * 60, 0.05, "square", 0.03); haptic("light"); }, 130);
  try {
    const [res] = await Promise.all([api("/api/open", { user_id: user.id, case_id: activeCase.id, count }), wait(450)]);
    if (res.error) throw new Error(trServer(res.error));
    clearInterval(rumble);
    const cards = [...(res.players || [res.player])].sort((a, b) => a.value - b.value);
    const best = cards[cards.length - 1];
    /* Tushgan kartalar rasmi pack yorilayotganda yuklana boshlaydi, eng zo'ri birinchi */
    [...new Set([...cards].reverse().map((p) => p.img))].forEach((u) => { if (u) new Image().src = u; });
    box.className = "pack-in burst";
    await wait(320);
    flash(count === 1 ? "#ffffff" : packColor(activeCase.id)[0]);
    await reveal(cards, best);
    syncState();
  } catch (e) {
    clearInterval(rumble);
    toast(e.message || tr("error"));
    if (box.isConnected) box.className = "pack-in sway";
    document.querySelectorAll(".act").forEach((b) => { b.disabled = false; });
  }
  busy = false;
}
function flash(color) {
  const f = $("flash");
  f.style.setProperty("--fc", color);
  f.classList.remove("go");
  void f.offsetWidth;
  f.classList.add("go");
}
async function reveal(cards, best) {
  const many = cards.length > 1;
  const rest = cards.slice(0, -1);
  const total = cards.reduce((s, p) => s + p.value, 0);
  $("stBody").innerHTML = `<div class="res ${many ? "ten" : ""}">
    <div class="lbl">${tr("won_label")}</div>
    <div class="big" id="bestCard">${cardHTML(best, "down flip")}</div>
    <div class="late" id="bestTxt"><div class="rn">${esc(best.name)}</div><div class="rv num">${COIN}${fmt(best.value)}</div></div>
    ${many ? `<div class="nine">${rest.map((p) => `<div class="cell">${cardHTML(p, "down flip")}<div class="late"><div class="nm">${esc(shortName(p.name))}</div><div class="vl num">${COIN}${fmt(p.value)}</div></div></div>`).join("")}</div>
    <div class="total late num" id="totalTxt">${tr("total")}: <b>${fmt(total)}</b></div>` : ""}
  </div>
  <div class="acts late ${activeCase.free ? "one" : ""}" id="resActs"><button class="act ${activeCase.free ? "main" : ""}" onclick="closeStage()"><b>${tr("close")}</b></button>${activeCase.free ? "" : `<button class="act main" onclick="openCase(activeCase.id)"><b>${tr("again")}</b></button>`}</div>`;
  $("stage").scrollTop = 0;
  await wait(200);
  for (const cell of document.querySelectorAll("#stBody .nine .cell")) {
    cell.querySelector(".pc").classList.remove("down");
    cell.querySelector(".late").classList.add("on");
    playTone(420 + Math.random() * 160, 0.05, "triangle", 0.06);
    haptic("light");
    await wait(70);
  }
  if (many) await wait(160);
  const pc = document.querySelector("#bestCard .pc");
  pc.classList.remove("down");
  pc.classList.add("shine");
  $("bestTxt").classList.add("on");
  playWinSound();
  haptic("heavy");
  if (rarClass(best.rarity) !== "r-high") flash(RAR_COLOR[rarClass(best.rarity)]);
  await wait(260);
  if (many) $("totalTxt").classList.add("on");
  $("resActs").classList.add("on");
}

/* ===== KUNLIK PENALTI: 3D stadion (WebGL). Natijani server hal qiladi, bu yerda faqat animatsiya =====
   O'lchovlar: x - yon, y - balandlik, z - chuqurlik. To'p z=0 da, darvoza z=11 da. */
const GOAL = { w: 4.2 * 34 / 13, h: 4.2, z: 11 };  /* og'zi aynan 34:13 */
const CAM_BACK = 7.5;  /* kamera to'pdan shuncha orqada */
const BALL_R = 0.32;
const HIT_AT = 0.6;
const spotPos = (i) => ({ x: ((i % 5) - 2) * GOAL.w / 5, y: GOAL.h * (2.5 - Math.floor(i / 5)) / 3 });
const netDepth = (y) => 1.9 - 0.95 * y / GOAL.h;
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const smooth = (v) => { const t = clamp01(v); return t * t * (3 - 2 * t); };
const V3 = {
  add: (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  norm: (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  mix: (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k],
};
const matOf = (X, Y, Z, O, s = 1) => [X[0] * s, X[1] * s, X[2] * s, 0, Y[0] * s, Y[1] * s, Y[2] * s, 0, Z[0] * s, Z[1] * s, Z[2] * s, 0, O[0], O[1], O[2], 1];
const matMul = (a, b) => { const o = []; for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o.push(a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]); return o; };
const ID4 = matOf([1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0]);

/* Halqalar orasini silliq egri chiziq bilan to'ldiradi (rang chegaralari saqlanadi) */
function refine(R) {
  const at = (i, k) => R[i][k] || 0, slope = (i, k) => { const d = R[i + 1][0] - R[i][0]; return d > 0.004 ? (at(i + 1, k) - at(i, k)) / d : null; };
  const tan = (i, k) => {
    const a = i > 0 ? slope(i - 1, k) : null, b = i < R.length - 1 ? slope(i, k) : null;
    if (a === null || b === null) return a === null ? b || 0 : a;
    return a * b <= 0 ? 0 : 2 * a * b / (a + b);
  };
  const out = [];
  R.forEach((r, i) => {
    out.push(r);
    const n = R[i + 1], d = n ? n[0] - r[0] : 0;
    if (!n || n[3] !== r[3] || d < 0.02) return;
    for (let j = 1; j < 4; j++) {
      const t = j / 4, h1 = 2 * t ** 3 - 3 * t * t + 1, h2 = t ** 3 - 2 * t * t + t, h3 = 3 * t * t - 2 * t ** 3, h4 = t ** 3 - t * t;
      const v = (k) => h1 * at(i, k) + h2 * d * tan(i, k) + h3 * at(i + 1, k) + h4 * d * tan(i + 1, k);
      out.push([r[0] + d * t, v(1), v(2), r[3], v(4), v(5)]);
    }
  });
  return out;
}
/* material raqami: 1 - teri, 2 - mato, 3 - charm va plastik */
const matId = (c) => (c === SKIN ? 1 : c === KIT || c === DARK ? 2 : c === HAIR ? 4 : 3);

/* --- Shakl yasagich: halqalardan silliq tana qismlari --- */
function shape() {
  const v = [], ix = [];
  const S = {
    /* halqa: [y, rx, rz, rang, siljish x, siljish z] */
    loft(rings, seg = 26, at = [0, 0, 0], raw = false) {
      const base = v.length;
      if (!raw) rings = refine(rings);
      for (const [y, rx, rz, c, ox = 0, oz = 0] of rings) for (let i = 0; i < seg; i++) {
        const a = i / seg * Math.PI * 2;
        v.push({ p: [at[0] + ox + Math.cos(a) * rx, at[1] + y, at[2] + oz + Math.sin(a) * rz], n: [0, 0, 0], c, t: [matId(c), 0] });
      }
      for (let r = 0; r < rings.length - 1; r++) for (let i = 0; i < seg; i++) {
        const a = base + r * seg + i, b = base + r * seg + (i + 1) % seg;
        ix.push(a, a + seg, b, b, a + seg, b + seg);
      }
      return S;
    },
    ball(at, r, c, n = 10, seg = 14) {
      const rings = [];
      for (let i = 0; i <= n; i++) { const a = -Math.PI / 2 + Math.PI * i / n; rings.push([Math.sin(a) * r[1], Math.cos(a) * r[0] + 1e-4, Math.cos(a) * r[2] + 1e-4, c]); }
      return S.loft(rings, seg, at, true);
    },
    quad(a, b, c, d, col = [1, 1, 1], uv = [0, 0, 1, 1]) {
      const n = V3.norm(V3.cross(V3.sub(b, a), V3.sub(d, a))), i = v.length;
      [[a, 0, 1], [b, 2, 1], [c, 2, 3], [d, 0, 3]].forEach(([p, u, w]) => v.push({ p, n, c: col, t: [uv[u], uv[w]], flat: 1 }));
      ix.push(i, i + 1, i + 2, i, i + 2, i + 3);
      return S;
    },
    globe(r, rows, cols) {
      for (let i = 0; i <= rows; i++) for (let j = 0; j <= cols; j++) {
        const a = Math.PI * (i / rows - 0.5), b = 2 * Math.PI * j / cols, n = [Math.cos(a) * Math.cos(b), Math.sin(a), Math.cos(a) * Math.sin(b)];
        v.push({ p: n.map((q) => q * r), n, c: [1, 1, 1], t: [j / cols, i / rows], flat: 1 });
      }
      for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) { const a = i * (cols + 1) + j; ix.push(a, a + cols + 1, a + 1, a + 1, a + cols + 1, a + cols + 2); }
      return S;
    },
    done() {
      for (let i = 0; i < ix.length; i += 3) {
        const [a, b, c] = [v[ix[i]], v[ix[i + 1]], v[ix[i + 2]]];
        if (a.flat) continue;
        const n = V3.cross(V3.sub(b.p, a.p), V3.sub(c.p, a.p));
        for (const q of [a, b, c]) q.n = V3.add(q.n, n);
      }
      return { data: new Float32Array(v.flatMap((q) => [...q.p, ...V3.norm(q.n), ...q.c, ...q.t])), index: new Uint16Array(ix) };
    },
  };
  return S;
}

/* --- Darvozabon tanasi: 1.8 metrlik odam nisbatlari --- */
const SKIN = [0.83, 0.6, 0.46], KIT = [0.72, 0.9, 0.1], DARK = [0.07, 0.08, 0.1], HAIR = [0.1, 0.065, 0.045], WHITE = [0.95, 0.95, 0.95];
const BODY = { hip: 0.095, sho: 0.185, shoY: 0.49, thigh: 0.44, shin: 0.42, arm: 0.3, fore: 0.26 };
function bodyParts() {
  const face = shape().loft([
    [-0.118, 0.004, 0.004, SKIN, 0, -0.03], [-0.114, 0.03, 0.026, SKIN, 0, -0.034], [-0.095, 0.049, 0.05, SKIN, 0, -0.022], [-0.06, 0.063, 0.074, SKIN, 0, -0.008],
    [-0.015, 0.071, 0.087, SKIN], [0.03, 0.074, 0.091, SKIN], [0.07, 0.069, 0.086, SKIN], [0.1, 0.05, 0.064, SKIN], [0.116, 0.022, 0.03, SKIN], [0.12, 0.002, 0.002, SKIN]], 20)
    .ball([0, -0.018, -0.091], [0.012, 0.022, 0.016], SKIN, 6, 8).ball([-0.074, -0.005, 0.004], [0.01, 0.026, 0.017], SKIN, 6, 8).ball([0.074, -0.005, 0.004], [0.01, 0.026, 0.017], SKIN, 6, 8)
    .ball([0, -0.062, -0.077], [0.023, 0.006, 0.008], [0.6, 0.3, 0.27], 6, 8);
  for (const s of [-1, 1]) face.ball([s * 0.029, 0.014, -0.08], [0.014, 0.008, 0.009], WHITE, 6, 8).ball([s * 0.028, 0.014, -0.0875], [0.006, 0.007, 0.004], [0.08, 0.05, 0.04], 6, 8).ball([s * 0.03, 0.034, -0.083], [0.019, 0.005, 0.008], HAIR, 6, 8);
  face.loft([[0.0, 0.074, 0.06, HAIR, 0, 0.036], [0.04, 0.081, 0.083, HAIR, 0, 0.018], [0.07, 0.079, 0.094, HAIR, 0, 0.005], [0.102, 0.064, 0.08, HAIR, 0, 0.0], [0.13, 0.034, 0.044, HAIR], [0.139, 0.002, 0.002, HAIR]], 20)
    .loft([[-0.2, 0.062, 0.06, SKIN, 0, 0.012], [-0.13, 0.05, 0.052, SKIN, 0, 0.012], [-0.06, 0.05, 0.052, SKIN, 0, 0.014]], 16);
  const torso = shape().loft([
    [-0.06, 0.002, 0.002, KIT], [-0.06, 0.158, 0.112, KIT], [0.02, 0.153, 0.108, KIT], [0.12, 0.146, 0.103, KIT], [0.22, 0.158, 0.112, KIT, 0, -0.004], [0.32, 0.178, 0.123, KIT, 0, -0.006],
    [0.41, 0.188, 0.119, KIT, 0, -0.002], [0.475, 0.178, 0.102, KIT, 0, 0.004], [0.52, 0.126, 0.082, KIT, 0, 0.008], [0.548, 0.07, 0.068, DARK, 0, 0.01], [0.562, 0.056, 0.057, DARK, 0, 0.01], [0.562, 0.002, 0.002, DARK, 0, 0.01]], 24);
  const hips = shape().loft([[-0.12, 0.002, 0.002, DARK], [-0.11, 0.12, 0.1, DARK], [-0.05, 0.158, 0.12, DARK], [0.02, 0.157, 0.113, DARK], [0.03, 0.002, 0.002, DARK]], 20);
  const thigh = shape().loft([[-0.06, 0.01, 0.01, DARK], [-0.04, 0.07, 0.075, DARK], [0.05, 0.096, 0.1, DARK], [0.16, 0.101, 0.105, DARK], [0.235, 0.104, 0.108, DARK], [0.24, 0.076, 0.081, SKIN], [0.33, 0.064, 0.069, SKIN], [0.41, 0.055, 0.061, SKIN], [0.46, 0.05, 0.055, SKIN], [0.49, 0.01, 0.01, SKIN]]);
  const shin = shape().loft([[-0.05, 0.01, 0.01, SKIN], [-0.02, 0.05, 0.055, SKIN], [0.035, 0.053, 0.058, SKIN], [0.04, 0.056, 0.061, KIT], [0.12, 0.062, 0.071, KIT, 0, 0.012], [0.2, 0.056, 0.063, KIT, 0, 0.01], [0.3, 0.043, 0.046, KIT], [0.4, 0.038, 0.041, KIT], [0.44, 0.02, 0.02, KIT]]);
  const boot = [1, 0.42, 0.1];
  /* oyoq kiyimi: y - tumshuq tomonga */
  const foot = shape().loft([[-0.085, 0.01, 0.01, boot, 0, 0.03], [-0.07, 0.034, 0.04, boot, 0, 0.022], [-0.01, 0.04, 0.052, boot, 0, 0.012], [0.05, 0.044, 0.042, boot, 0, 0.026], [0.12, 0.048, 0.032, boot, 0, 0.036], [0.165, 0.036, 0.024, boot, 0, 0.042], [0.185, 0.008, 0.008, boot, 0, 0.044]], 14)
    .loft([[-0.075, 0.034, 0.008, WHITE, 0, 0.064], [0.06, 0.044, 0.008, WHITE, 0, 0.068], [0.17, 0.034, 0.008, WHITE, 0, 0.066]], 12);
  const arm = shape().loft([[-0.055, 0.008, 0.008, KIT], [-0.04, 0.045, 0.046, KIT], [0.01, 0.063, 0.064, KIT], [0.09, 0.06, 0.06, KIT], [0.2, 0.051, 0.052, KIT], [0.3, 0.044, 0.046, KIT], [0.335, 0.01, 0.01, KIT]]);
  const fore = shape().loft([[-0.035, 0.01, 0.01, KIT], [0, 0.044, 0.046, KIT], [0.07, 0.048, 0.049, KIT], [0.17, 0.04, 0.04, KIT], [0.215, 0.036, 0.034, KIT], [0.22, 0.038, 0.036, DARK], [0.27, 0.036, 0.03, DARK], [0.28, 0.01, 0.01, DARK]]);
  const glove = shape().loft([[-0.02, 0.01, 0.01, DARK], [-0.015, 0.041, 0.034, DARK], [0.03, 0.045, 0.032, WHITE], [0.075, 0.055, 0.03, WHITE], [0.115, 0.054, 0.027, WHITE], [0.128, 0.01, 0.01, WHITE]], 14);
  for (let i = 0; i < 4; i++) { const x = -0.041 + i * 0.027, l = [0.085, 0.1, 0.095, 0.072][i]; glove.loft([[0.1, 0.0145, 0.016, WHITE, x], [0.1 + l * 0.8, 0.0135, 0.0145, WHITE, x * 1.28], [0.1 + l, 0.002, 0.002, WHITE, x * 1.32]], 8); }
  glove.ball([0.066, 0.055, 0], [0.018, 0.042, 0.018], WHITE, 6, 8).ball([-0.004, 0.06, -0.026], [0.032, 0.03, 0.008], KIT, 6, 10);
  return { face, torso, hips, thigh, shin, foot, arm, fore, glove };
}

const PEN_VS = `attribute vec3 aP; attribute vec3 aN; attribute vec3 aC; attribute vec2 aT;
uniform mat4 uV; uniform mat4 uM; uniform vec2 uO; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec2 vT; varying vec3 vP;
void main(){ vec4 w = uM * vec4(aP, 1.0); vW = w.xyz; vP = aP; vN = mat3(uM[0].xyz, uM[1].xyz, uM[2].xyz) * aN; vC = aC; vT = aT + uO; gl_Position = uV * w; }`;
/* Soya xaritasi: har projektor ko'zi bilan chuqurlik */
const DEPTH_FS = `precision highp float; void main(){ vec4 e = fract(vec4(1.0, 255.0, 65025.0, 16581375.0) * min(gl_FragCoord.z, 0.99999)); gl_FragColor = e - e.yzww * vec4(1.0 / 255.0, 1.0 / 255.0, 1.0 / 255.0, 0.0); }`;
/* uB: 0 - oddiy, 1 - odam tanasi (material vT.x da), 2 - maydon, 3 - maysa tolasi. uL: 1 - o'zi yorug', 2 - nur dog'i */
const PEN_FS = `precision highp float;
uniform sampler2D uS; uniform sampler2D uD1; uniform sampler2D uD2; uniform mat4 uS1; uniform mat4 uS2;
uniform vec3 uE; uniform vec4 uK; uniform float uL; uniform float uB; uniform vec2 uG; uniform float uQ; uniform vec2 uR;
varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec2 vT; varying vec3 vP;
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float hash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x){ vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y), mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float tap(sampler2D m, vec2 p, float z){ return step(z, dot(texture2D(m, p), vec4(1.0, 1.0 / 255.0, 1.0 / 65025.0, 1.0 / 16581375.0))); }
float shadow(sampler2D m, vec4 q){
  vec3 p = q.xyz * 0.5 + 0.5; if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0) return 1.0;
  float a = ign(gl_FragCoord.xy) * 6.2832; float c = cos(a) * 0.0026; float s = sin(a) * 0.0026; mat2 r = mat2(c, s, -s, c); float z = p.z - 0.0016;
  return (tap(m, p.xy + r * vec2(0.18, 0.1), z) + tap(m, p.xy + r * vec2(-0.42, 0.28), z) + tap(m, p.xy + r * vec2(0.3, -0.52), z) + tap(m, p.xy + r * vec2(-0.25, -0.6), z)
    + tap(m, p.xy + r * vec2(0.78, 0.22), z) + tap(m, p.xy + r * vec2(0.1, 0.85), z) + tap(m, p.xy + r * vec2(-0.88, -0.12), z) + tap(m, p.xy + r * vec2(-0.6, 0.75), z)) * 0.125; }
vec3 light(vec3 alb, vec3 n, vec3 v, vec3 l, vec3 col, float rough, float f0, float wrap){
  vec3 h = normalize(l + v); float nl = dot(n, l); float nh = max(dot(n, h), 0.0); float vh = max(dot(v, h), 0.05);
  float a = rough * rough; float d = nh * nh * (a * a - 1.0) + 1.0; float spec = a * a / (3.1416 * d * d) * (f0 + (1.0 - f0) * pow(1.0 - vh, 5.0)) * 0.25 / (vh * vh);
  vec3 dif = alb * mix(vec3(max(nl, 0.0)), max((vec3(nl) + vec3(0.42, 0.16, 0.1)) / vec3(1.42, 1.16, 1.1), 0.0), wrap);
  return (dif * 0.3183 + spec * max(nl, 0.0)) * col; }
void main(){
  vec4 t = texture2D(uS, vT, uQ); vec3 alb = pow(vC * t.rgb, vec3(2.2)); float alpha = uK.a * t.a;
  if (uB > 0.5) alb = pow(vC, vec3(2.2));
  if (uL > 1.5) { gl_FragColor = vec4(t.rgb * uK.rgb, alpha); return; }
  float dist = distance(vW, uE); vec3 c;
  if (uL > 0.5) c = alb;
  else {
    vec3 v = normalize(uE - vW); vec3 n = normalize(vN); if (dot(n, v) < 0.0 && uB < 1.5) n = -n;
    float rough = uG.x; float f0 = uG.y; float wrap = 0.0; float ao = 1.0; float sheen = 0.0;
    if (uB > 0.5 && uB < 1.5) {
      ao = mix(0.5, 1.0, smoothstep(0.0, 1.3, vW.y));
      if (vT.x < 1.5) { rough = 0.46; f0 = 0.03; wrap = 1.0; alb *= 0.9 + 0.2 * noise(vP * 90.0); }
      else if (vT.x < 2.5) {
        vec3 q = vP * vec3(17.0, 9.0, 17.0) + vec3(0.0, vP.x * 14.0, 0.0); float e = 0.35; float k = noise(q);
        n = normalize(n - 0.55 * (vec3(noise(q + vec3(e, 0, 0)), noise(q + vec3(0, e, 0)), noise(q + vec3(0, 0, e))) - k) * vec3(1.0, 1.0, 1.0));
        rough = 0.74; f0 = 0.035; sheen = 0.16; ao *= 0.78 + 0.34 * k;
      }
      else if (vT.x < 3.5) { rough = 0.42; f0 = 0.045; }
      else { rough = 0.5; f0 = 0.045; alb *= 0.55 + 0.9 * noise(vP * vec3(210.0, 40.0, 210.0)); }
    }
    if (uB > 1.5) {
      float big = noise(vec3(vW.xz * 0.9, 1.0)) * 0.6 + noise(vec3(vW.xz * 3.7, 4.0)) * 0.4; alb = (uB > 2.5 ? alb * mix(0.8, 1.22, vT.x) : pow(t.rgb, vec3(2.2)) * (0.72 + 0.4 * noise(vec3(vW.xz * 26.0, 2.0)))) * (0.36 + 0.22 * big); rough = 0.9; f0 = 0.006; n.y = abs(n.y);
    }
    vec3 l1 = normalize(vec3(-0.6, 0.75, -0.55)); vec3 l2 = normalize(vec3(0.7, 0.7, -0.35)); vec3 l3 = normalize(vec3(0.15, 0.55, 0.85));
    vec4 sp = vec4(vW + normalize(vN) * sign(dot(vN, v)) * 0.035, 1.0);
    float s1 = shadow(uD1, uS1 * sp); float s2 = shadow(uD2, uS2 * sp);
    c = light(alb, n, v, l1, vec3(3.3, 3.2, 2.95), rough, f0, wrap) * s1 + light(alb, n, v, l2, vec3(2.2, 2.3, 2.45), rough, f0, wrap) * s2 + light(alb, n, v, l3, vec3(1.9, 2.0, 2.2), rough, f0, wrap);
    c += alb * mix(vec3(0.05, 0.085, 0.045), vec3(0.13, 0.16, 0.22), n.y * 0.5 + 0.5) * ao * (0.55 + 0.45 * min(s1, s2));
    float rim = pow(1.0 - max(dot(n, v), 0.0), 4.0); c += rim * (sheen * alb + f0 * 1.6 * vec3(0.5, 0.6, 0.8)) * ao;
    c *= 1.0 - 0.6 * smoothstep(3.0, 15.0, length((vW.xz - vec2(0.0, 7.0)) * vec2(0.83, 0.8)));
  }
  c = mix(c * uK.rgb, vec3(0.0016, 0.0028, 0.0058), smoothstep(24.0, 62.0, dist) * (uL > 0.5 ? 0.35 : 1.0));
  vec2 q = gl_FragCoord.xy / uR - 0.5; c *= 1.0 - 0.75 * dot(q, q);
  c = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14);
  gl_FragColor = vec4(pow(clamp(c, 0.0, 1.0), vec3(0.4545)) + (ign(gl_FragCoord.xy) - 0.5) / 160.0, alpha); }`;

function penScene(cv) {
  const gl = cv.getContext("webgl", { antialias: true, alpha: false, powerPreference: "high-performance" });
  if (!gl) return null;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cam = { x: 0, y: 2.2, z: -CAM_BACK };
  let w = 0, h = 0, f = 0, hy = 0, shot = null, run = 0, quality = Math.min(2.5, Math.max(2, window.devicePixelRatio || 1)), depthPass = null;

  const NAMES = ["aP", "aN", "aC", "aT"];
  function build(vs, fs) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error("WebGL shader:", gl.getShaderInfoLog(s)); return null; }
      gl.attachShader(p, s);
    }
    NAMES.forEach((k, i) => gl.bindAttribLocation(p, i, k));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { console.error("WebGL link:", gl.getProgramInfoLog(p)); return null; }
    return p;
  }
  const prog = build(PEN_VS, PEN_FS), dprog = build(PEN_VS, DEPTH_FS);
  if (!prog || !dprog) return null;
  NAMES.forEach((k, i) => gl.enableVertexAttribArray(i));
  const un = {}, dn = { uV: gl.getUniformLocation(dprog, "uV"), uM: gl.getUniformLocation(dprog, "uM") };
  for (const k of ["uV", "uM", "uO", "uS", "uD1", "uD2", "uS1", "uS2", "uE", "uK", "uL", "uB", "uG", "uQ", "uR"]) un[k] = gl.getUniformLocation(prog, k);
  const attribs = () => [[3, 0], [3, 12], [3, 24], [2, 36]].forEach(([n, off], i) => gl.vertexAttribPointer(i, n, gl.FLOAT, false, 44, off));

  /* Ikki projektor uchun soya xaritasi, darvoza oldiga aniq moslangan */
  const SM = 1024;
  const suns = [[-0.6, 0.75, -0.55], [0.7, 0.7, -0.35]].map((dir) => {
    const D = V3.norm(dir).map((v) => -v), X = V3.norm(V3.cross([0, 1, 0], D)), Y = V3.cross(D, X), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (const x of [-GOAL.w / 2 - 0.9, GOAL.w / 2 + 0.9]) for (const y of [0, 4.6]) for (const z of [-0.8, 13]) [X, Y, D].forEach((a, i) => { const d = V3.dot(a, [x, y, z]); lo[i] = Math.min(lo[i], d); hi[i] = Math.max(hi[i], d); });
    lo[2] -= 1;
    const k = [0, 1, 2].map((i) => 2 / (hi[i] - lo[i])), o = [0, 1, 2].map((i) => -(hi[i] + lo[i]) / (hi[i] - lo[i]));
    const M = [X[0] * k[0], Y[0] * k[1], D[0] * k[2], 0, X[1] * k[0], Y[1] * k[1], D[1] * k[2], 0, X[2] * k[0], Y[2] * k[1], D[2] * k[2], 0, ...o, 1];
    const map = gl.createTexture(), fb = gl.createFramebuffer(), rb = gl.createRenderbuffer();
    gl.bindTexture(gl.TEXTURE_2D, map); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, SM, SM, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
    gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, SM, SM);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, map, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { M, map, fb };
  });

  const mesh = (s) => {
    const g = s.done ? s.done() : s, vb = gl.createBuffer(), ib = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, g.data, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.index, gl.STATIC_DRAW);
    return { vb, ib, n: g.index.length };
  };
  const aniso = gl.getExtension("EXT_texture_filter_anisotropic");
  function texture(tw, th, paint) {
    const c = document.createElement("canvas"); c.width = tw; c.height = th; paint(c.getContext("2d"), tw, th);
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4);
    return t;
  }
  let seed = 5;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  /* Katak: burchagi yumaloq, yorqin yashil hoshiya, ichi shaffof. Chetlari toza chiqishi uchun shaffoflik rangga oldindan ko'paytiriladi */
  const CELL = { w: GOAL.w / 5 - 0.05, h: GOAL.h / 3 - 0.05 };
  const cell = (top, bottom) => {
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    const t = texture(512, 256, (c) => {
      /* chizish birligi - santimetr: hoshiya va burchaklar cho'zilib ketmaydi */
      const X = CELL.w * 100, Y = CELL.h * 100, d = 5; c.scale(512 / X, 256 / Y);
      const box = (r) => { c.beginPath(); c.moveTo(d + r, d); c.arcTo(X - d, d, X - d, Y - d, r); c.arcTo(X - d, Y - d, d, Y - d, r); c.arcTo(d, Y - d, d, d, r); c.arcTo(d, d, X - d, d, r); c.closePath(); };
      const g = c.createLinearGradient(0, 0, 0, Y); g.addColorStop(0, top); g.addColorStop(1, bottom);
      box(17); c.fillStyle = g; c.fill();
      box(17); c.lineWidth = 7.5; c.strokeStyle = "#22ff11"; c.stroke();
    });
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    return t;
  };
  let pick = -1;
  const tex = {
    cell: cell("rgba(0,146,238,0.6)", "rgba(0,120,205,0.6)"),
    cellOn: cell("rgba(14,176,30,0.92)", "rgba(6,138,20,0.92)"),
    white: texture(2, 2, (c) => { c.fillStyle = "#fff"; c.fillRect(0, 0, 2, 2); }),
    grass: texture(256, 256, (c) => {
      c.fillStyle = "#4f7f35"; c.fillRect(0, 0, 256, 128); c.fillStyle = "#3b682a"; c.fillRect(0, 128, 256, 128);
      for (let i = 0; i < 9000; i++) { c.fillStyle = `rgba(${rnd() > 0.5 ? "170,205,110" : "10,28,5"},${0.05 + rnd() * 0.13})`; c.fillRect(rnd() * 256, rnd() * 256, 1, 2 + rnd() * 3); }
    }),
    crowd: texture(1024, 256, (c) => {
      c.fillStyle = "#0a0e17"; c.fillRect(0, 0, 1024, 256);
      const tones = ["#39465f", "#5a2530", "#2b3a5c", "#6b6f78", "#7d3038", "#27303f", "#8a8d92", "#4b3a28", "#2f5a48"], skins = ["#9a705a", "#7d5644", "#b08468", "#5e4032"];
      for (let r = 0; r < 12; r++) { c.fillStyle = "#121826"; c.fillRect(0, r * 21.3 + 18, 1024, 4); for (let i = 0; i < 52; i++) {
        if (rnd() < 0.05) continue;
        const x = i * 19.7 + rnd() * 5, y = r * 21.3 + 3 + rnd() * 3;
        c.fillStyle = tones[Math.floor(rnd() * tones.length)]; c.beginPath(); c.ellipse(x + 8, y + 15, 7.5, 9, 0, 0, 7); c.fill();
        c.fillStyle = skins[Math.floor(rnd() * 4)]; c.beginPath(); c.arc(x + 8, y + 4, 3.7, 0, 7); c.fill();
        c.fillStyle = "rgba(10,8,8,0.75)"; c.beginPath(); c.arc(x + 8, y + 2.6, 3.6, Math.PI, 0); c.fill();
      } }
    }),
    board: texture(1024, 64, (c) => {
      c.fillStyle = "#0b1f3f"; c.fillRect(0, 0, 1024, 64); c.fillStyle = "#c9d4e4"; c.font = "800 38px Unbounded, Arial, sans-serif"; c.textBaseline = "middle"; c.textAlign = "center";
      c.fillText("PACK RUSH", 256, 34); c.fillStyle = "#d9b04a"; c.fillText("eFootball Arena", 768, 34);
    }),
    one: texture(64, 64, (c) => { c.clearRect(0, 0, 64, 64); c.fillStyle = "#12151a"; c.font = "800 60px Arial, sans-serif"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("1", 32, 35); }),
    glow: texture(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.2, "rgba(235,243,255,0.5)"); g.addColorStop(1, "rgba(200,220,255,0)"); c.fillStyle = g; c.fillRect(0, 0, 64, 64); }),
    ball: texture(512, 256, (c, tw, th) => {
      const p = (1 + Math.sqrt(5)) / 2, pent = [], hex = [];
      for (const a of [-1, 1]) for (const b of [-p, p]) pent.push(V3.norm([0, a, b]), V3.norm([a, b, 0]), V3.norm([b, 0, a]));
      for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++) for (let k = j + 1; k < 12; k++) if (V3.dot(pent[i], pent[j]) > 0.4 && V3.dot(pent[j], pent[k]) > 0.4 && V3.dot(pent[i], pent[k]) > 0.4) hex.push(V3.norm(V3.add(V3.add(pent[i], pent[j]), pent[k])));
      const img = c.createImageData(tw, th);
      for (let y = 0; y < th; y++) for (let x = 0; x < tw; x++) {
        const a = Math.PI * (0.5 - (y + 0.5) / th), b = 2 * Math.PI * (x + 0.5) / tw, n = [Math.cos(a) * Math.cos(b), Math.sin(a), Math.cos(a) * Math.sin(b)];
        let b1 = -2, b2 = -2, black = false;
        for (let i = 0; i < 32; i++) { const c0 = i < 12 ? pent[i] : hex[i - 12], s = n[0] * c0[0] + n[1] * c0[1] + n[2] * c0[2] - (i < 12 ? 0.013 : 0); if (s > b1) { b2 = b1; b1 = s; black = i < 12; } else if (s > b2) b2 = s; }
        const k = smooth((b1 - b2 - 0.003) / 0.011), g = 70 + ((black ? 26 : 240) - 70) * k - (1 - smooth((b1 - b2) / 0.05)) * (black ? 0 : 26), o = (y * tw + x) * 4;
        img.data[o] = g; img.data[o + 1] = g; img.data[o + 2] = g + 4; img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    }),
  };

  /* --- Qo'zg'almas qismlar --- */
  const plane = (y, x0, x1, z0, z1, c) => [[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1], c];
  const field = mesh(shape().quad(...plane(0, -40, 40, -9, 18, [1, 1, 1]), [-10, 0, 10, 6]));
  const blades = mesh((() => {
    const n = 17000, data = new Float32Array(n * 33), index = new Uint16Array(n * 3);
    const onLine = (x, z) => Math.abs(z - 11) < 0.07 || Math.abs(z - 5.205) < 0.06 || (Math.abs(Math.abs(x) - 7.545) < 0.06 && z > 5.2) || x * x + z * z < 0.027;
    for (let i = 0; i < n; i++) {
      const z = -1.4 + 12.6 * rnd() ** 1.15, x = (rnd() * 2 - 1) * ((z + CAM_BACK) * 0.353 + 1), a = rnd() * 6.28, bw = 0.008 + rnd() * 0.007, tall = 0.026 + rnd() * 0.034;
      const g = onLine(x, z) ? [0.86, 0.88, 0.84] : ((z + 9) / 4.5) % 1 >= 0.5 ? [0.33 + rnd() * 0.05, 0.52 + rnd() * 0.05, 0.22] : [0.23 + rnd() * 0.04, 0.4 + rnd() * 0.04, 0.16];
      const nr = V3.norm([Math.sin(a) * 0.2, 1, Math.cos(a) * 0.2 - 0.05]), dx = Math.cos(a) * bw, dz = Math.sin(a) * bw * 0.6;
      [[x - dx, 0, z - dz, 0], [x + dx, 0, z + dz, 0], [x + (rnd() - 0.5) * 0.06, tall, z + (rnd() - 0.5) * 0.05, 1]].forEach(([px, py, pz, k], j) => data.set([px, py, pz, ...nr, ...g, k, 0], i * 33 + j * 11));
      index.set([i * 3, i * 3 + 1, i * 3 + 2], i * 3);
    }
    return { data, index };
  })());
  const marks = shape(), chalk = [0.86, 0.9, 0.86], W = GOAL.w / 2;
  for (const [x0, x1, z0, z1] of [[-30, 30, 10.94, 11.06], [-7.6, -7.49, 5.2, 11], [7.49, 7.6, 5.2, 11], [-7.6, 7.6, 5.15, 5.26]]) marks.quad(...plane(0.012, x0, x1, z0, z1, chalk));
  const spotDot = shape().loft([[0.012, 0.001, 0.001, chalk], [0.013, 0.17, 0.17, chalk]], 20);
  const lines = mesh(marks), spot = mesh(spotDot);
  /* tribuna: markaz va ikkita burilgan qanot */
  const tier = (s, y0, z0, y1, z1) => {
    const pts = (z) => [[-26, z - 11], [-6.5, z], [6.5, z], [26, z - 11]], a = pts(z0), b = pts(z1), u = [0, 0.9, 1.5, 2.4];
    for (let i = 0; i < 3; i++) s.quad([a[i][0], y0, a[i][1]], [a[i + 1][0], y0, a[i + 1][1]], [b[i + 1][0], y1, b[i + 1][1]], [b[i][0], y1, b[i][1]], [1, 1, 1], [u[i], 0, u[i + 1], 1]);
    return s;
  };
  const crowd = mesh(tier(tier(shape(), 0.9, 17.5, 4.3, 24), 5.2, 24.4, 8, 29.5));
  const wall = (s, z, y0, y1, c) => { const p = [[-26, z - 11], [-6.5, z], [6.5, z], [26, z - 11]]; for (let i = 0; i < 3; i++) s.quad([p[i][0], y0, p[i][1]], [p[i + 1][0], y0, p[i + 1][1]], [p[i + 1][0], y1, p[i + 1][1]], [p[i][0], y1, p[i][1]], c); return s; };
  const concrete = shape(); wall(concrete, 17.45, 0, 0.95, [0.1, 0.12, 0.16]); wall(concrete, 24.2, 4.2, 5.25, [0.13, 0.16, 0.22]); wall(concrete, 29.6, 7.9, 10, [0.05, 0.06, 0.09]);
  wall(concrete, 23.2, 9.05, 9.5, [0.2, 0.23, 0.3]);
  concrete.quad([-26, 9.5, 12.2], [26, 9.5, 12.2], [26, 10, 30], [-26, 10, 30], [0.05, 0.06, 0.08]);
  const stand = mesh(concrete);
  const boards = mesh(shape().quad([-16, 0, 15.6], [16, 0, 15.6], [16, 0.85, 15.75], [-16, 0.85, 15.75], [1, 1, 1], [0, 0, 3, 1]));
  const posts = shape(), tube = (r) => [[0, r, r, [1, 1, 1]], [1, r, r, [1, 1, 1]]];
  const post = mesh(posts.loft(tube(1), 24));
  const card = mesh(shape().quad([-0.5, -0.5, 0], [0.5, -0.5, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0]));
  const orb = mesh(shape().globe(1, 24, 36));
  const parts = {}; for (const [k, s] of Object.entries(bodyParts())) parts[k] = mesh(s);
  const lamps = []; for (const cx of [-7.6, 0, 7.6]) for (let i = -2; i <= 2; i++) for (const y of [8.45, 8.8]) lamps.push([cx + i * 0.42, y, 23.1]);
  const phones = Array.from({ length: 46 }, () => { const up = rnd() > 0.6, k = rnd(); return { p: [(rnd() - 0.5) * 17, up ? 5.4 + k * 2.5 : 1.3 + k * 2.9, up ? 24.6 + k * 4.4 : 17.9 + k * 5.6], s: rnd() * 9, v: 0.5 + rnd() }; });

  /* --- Chizish --- */
  function put(m, M, o = {}) {
    gl.bindBuffer(gl.ARRAY_BUFFER, m.vb); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, m.ib); attribs();
    if (depthPass) gl.uniformMatrix4fv(dn.uM, false, M);
    else {
      gl.uniformMatrix4fv(un.uM, false, M); gl.uniform4fv(un.uK, o.tint || [1, 1, 1, 1]); gl.uniform1f(un.uL, o.light || 0); gl.uniform1f(un.uB, o.kind || 0);
      gl.uniform2fv(un.uG, o.surf || [0.7, 0.035]); gl.uniform2fv(un.uO, o.shift || [0, 0]); gl.uniform1f(un.uQ, o.blur || 0);
      gl.bindTexture(gl.TEXTURE_2D, o.tex || tex.white);
    }
    gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_SHORT, 0);
  }
  const rod = (a, b, r) => { const Y = V3.sub(b, a), y = V3.norm(Y), X = V3.norm(V3.cross(y, Math.abs(y[0]) > 0.9 ? [0, 1, 0] : [1, 0, 0])), Z = V3.cross(X, y); return [X[0] * r, X[1] * r, X[2] * r, 0, ...Y, 0, Z[0] * r, Z[1] * r, Z[2] * r, 0, ...a, 1]; };
  const glowAt = (p, s, al) => put(card, matOf([1, 0, 0], [0, 1, 0], [0, 0, 1], p, s), { tex: tex.glow, light: 2, tint: [al, al, al * 1.04, 1] });

  const netBuf = gl.createBuffer();
  let netCount = 0, netStill = false;
  function drawNet(since) {
    const amp = shot && shot.goal && since >= 0 ? 0.7 * Math.exp(-since * 3) * Math.cos(since * 8) : 0, d = [], still = Math.abs(amp) < 0.002;
    const q = (x, y) => [x, y, GOAL.z + netDepth(y) + (amp ? amp * Math.exp(-((x - shot.to.x) ** 2 + (y - shot.to.y) ** 2) / 1.3) : 0)];
    /* ip - kameraga qaragan yupqa tasma: yaqinda ham, uzoqda ham silliq */
    const seg = (a, b) => {
      const ex = b[0] - a[0], ey = b[1] - a[1], l = Math.hypot(ex, ey), u = l > 0.01 ? [-ey / l * 0.0105, ex / l * 0.0105, 0] : [0.0105, 0, 0], y = Math.abs(a[1] - b[1]) < 0.01 && l < 0.01 ? [0, 0.0105, 0] : u;
      const p = [V3.add(a, y), V3.add(a, y, -1), V3.add(b, y), V3.add(b, y, -1)];
      for (const i of [0, 1, 2, 2, 1, 3]) d.push(p[i][0], p[i][1], p[i][2], 0, 0, -1, 1, 1, 1, 0.5, 0.5);
    };
    if (!(still && netStill)) {
    const nx = 42, ny = 16;
    for (let i = 0; i <= nx; i++) for (let j = 0; j < ny; j++) seg(q(-W + GOAL.w * i / nx, GOAL.h * j / ny), q(-W + GOAL.w * i / nx, GOAL.h * (j + 1) / ny));
    for (let j = 0; j <= ny; j++) for (let i = 0; i < nx; i++) seg(q(-W + GOAL.w * i / nx, GOAL.h * j / ny), q(-W + GOAL.w * (i + 1) / nx, GOAL.h * j / ny));
    for (let i = 0; i <= nx; i++) { const x = -W + GOAL.w * i / nx; seg([x, GOAL.h, GOAL.z], q(x, GOAL.h)); }
    for (const x of [-W, W]) {
      for (let j = 0; j <= ny; j++) { const y = GOAL.h * j / ny; seg([x, y, GOAL.z], q(x, y)); }
      for (let k = 1; k < 7; k++) seg([x, 0, GOAL.z + netDepth(0) * k / 7], [x, GOAL.h, GOAL.z + netDepth(GOAL.h) * k / 7]);
    }
      gl.bindBuffer(gl.ARRAY_BUFFER, netBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW);
      netCount = d.length / 11; netStill = still;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, netBuf); attribs();
    gl.uniformMatrix4fv(un.uM, false, ID4); gl.uniform4fv(un.uK, [0.55, 0.58, 0.62, 0.62]); gl.uniform1f(un.uL, 1); gl.uniform1f(un.uB, 0); gl.uniform1f(un.uQ, 0); gl.uniform2fv(un.uO, [0, 0]);
    gl.bindTexture(gl.TEXTURE_2D, tex.white); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, netCount); gl.depthMask(true);
  }

  /* --- Darvozabon holati: bo'g'imlar --- */
  const K = 1.68;
  function bend(a, b, l1, l2, pole) {
    let D = V3.sub(b, a), len = Math.hypot(...D);
    const max = (l1 + l2) * 0.995; if (len > max) { b = V3.add(a, D, max / len); D = V3.sub(b, a); len = max; }
    const n = V3.norm(D), k = (l1 * l1 - l2 * l2 + len * len) / (2 * len), up = V3.norm(V3.add(pole, n, -V3.dot(pole, n)));
    return [V3.add(V3.add(a, n, k), up, Math.sqrt(Math.max(0, l1 * l1 - k * k))), b];
  }
  const boneMat = (a, b, back) => { const Y = V3.norm(V3.sub(b, a)), Z = V3.norm(V3.add(back, Y, -V3.dot(back, Y))); return matOf(V3.cross(Y, Z), Y, Z, a, K); };
  function keeperPose(now, t) {
    const z = GOAL.z - 0.45, id = calm ? 0 : now / 1000, spotNo = shot ? shot.keeper : 7, to = spotPos(spotNo);
    const row = Math.floor(spotNo / 5), off = Math.abs(spotNo % 5 - 2), side = Math.sign(to.x) || 0;
    const q = shot ? 1 - (1 - clamp01((t - 0.05) / 0.52) ** 1.3) ** 2.3 : 0, load = shot ? Math.sin(Math.PI * clamp01(t / 0.2)) * 0.14 : 0, land = shot ? smooth((t - 0.64) / 0.42) : 0;
    const tilt = [[0, 28, 48], [0, 48, 64], [0, 78, 84]][row][off] * Math.PI / 180, sway = Math.sin(id * 2) * (1 - q);
    const reach = 1.7, dive = [side * Math.max(0, Math.abs(to.x) - reach * Math.sin(tilt)), Math.max(off ? 0.4 : row === 2 ? 0.78 : 1.36, to.y - reach * Math.cos(tilt)), z];
    const rest = [sway * 0.16, 1.37 + Math.abs(Math.sin(id * 4)) * 0.04 * (1 - q), z];
    rest[1] -= load;
    let pel = V3.mix(rest, dive, q), th = side * tilt * q + sway * 0.03;
    let hands = [to.x, Math.max(0.3, to.y), z - 0.34], back = 0;
    if (off) { pel = V3.mix(pel, [dive[0] + side * 0.35, 0.3, z], land); th += (side * 1.5 - th) * land; hands = V3.mix(hands, [dive[0] + side * 2.05, 0.24, z - 0.3], land); }
    else { back = land; pel = V3.mix(pel, rest, land); }
    const lean = (0.3 + (row === 2 && !off ? 0.35 * q * (1 - land) : 0)) * (1 - (off ? q * 0.75 : 0)), F0 = [0, 0, -1];
    const U0 = [Math.sin(th), Math.cos(th), 0], R = [Math.cos(th), -Math.sin(th), 0];
    const U = V3.norm(V3.add(V3.add([0, 0, 0], U0, Math.cos(lean)), F0, Math.sin(lean))), B = V3.cross(R, U);
    const L = (x, y, d) => V3.add(V3.add(V3.add(pel, R, x * K), U, y * K), B, d * K), out = [];
    out.push([parts.hips, matOf(R, V3.norm(V3.mix(U, U0, 0.6)), V3.cross(R, V3.norm(V3.mix(U, U0, 0.6))), pel, K)], [parts.torso, matOf(R, U, B, pel, K)]);
    const ht = th * 0.72, hR = [Math.cos(ht), -Math.sin(ht), 0], hU = V3.norm([Math.sin(ht), Math.cos(ht), -0.06]);
    out.push([parts.face, matOf(hR, hU, V3.cross(hR, hU), V3.add(L(0, 0.555, 0.008), hU, 0.175 * K), K * 1.08)]);
    for (const s of [-1, 1]) {
      const sho = L(s * BODY.sho, 0.445, 0), idle = [pel[0] + s * 1.02, 1.62 + Math.sin(id * 4 + s) * 0.05, z - 0.55];
      const aim = V3.add(hands, V3.add([0, 0, 0], R, s * 0.17)), hold = V3.mix(idle, aim, clamp01(q * 1.15) * (1 - back));
      hold[1] = Math.max(0.2, hold[1]);
      const [elb, wri] = bend(sho, hold, BODY.arm * K, BODY.fore * K, V3.add([0, 0, 0.25], V3.add([0, 0, 0], V3.mix(U, R, 0), -0.8), 1).map((v, i) => v + R[i] * s * 0.75));
      out.push([parts.arm, boneMat(sho, elb, B)], [parts.fore, boneMat(elb, wri, B)]);
      const dir = V3.norm(V3.add(V3.norm(V3.sub(wri, elb)), [0, 0.5, 0], 1 - q)), X = V3.norm(V3.cross(dir, [0, 0, 1])), Z = V3.cross(X, dir);
      out.push([parts.glove, matOf(s > 0 ? X.map((v) => -v) : X, dir, Z, wri, K * 1.12)]);
      const hip = L(s * BODY.hip, -0.04, 0), fly = off ? clamp01(q * 1.2) ** 1.4 : 0, trail = s === side;
      const stand = [s * 0.44 + (off ? 0 : pel[0] * 0.3), 0.13 + (off ? 0 : Math.max(0, pel[1] - 1.4) * 1.05), z - 0.06];
      let air = V3.add(V3.add(pel, U0, -(trail ? 1.02 : 1.4)), R, s * (trail ? 0.1 : 0.16)); if (trail) air = V3.add(air, F0, 0.28);
      air[1] = Math.max(s === side ? 0.13 : 0.2, air[1]);
      const [kn, an] = bend(hip, V3.mix(stand, air, fly), BODY.thigh * K, BODY.shin * K, V3.add([s * 0.45, 0, -1], R, trail ? side * 0.6 * fly : 0));
      out.push([parts.thigh, boneMat(hip, kn, [0, 0, 1])], [parts.shin, boneMat(kn, an, [0, 0, 1])]);
      const toe = V3.norm(V3.mix([s * 0.32, 0, -1], V3.norm(V3.sub(an, kn)), fly * 0.72)), sole = V3.norm(V3.sub(an, kn)), fz = V3.norm(V3.add(sole, toe, -V3.dot(sole, toe)));
      out.push([parts.foot, matOf(V3.cross(toe, fz), toe, fz, V3.add(an, toe, 0.02), K)]);
    }
    out.push([card, matOf(R.map((v) => v * 0.21), U.map((v) => v * 0.21), B, L(0, 0.29, -0.134), K), { tex: tex.one }]);
    return out;
  }

  /* --- To'p yo'li --- */
  function bounce(y0, t) {
    const g = 13, t1 = Math.sqrt(2 * (y0 - BALL_R) / g);
    if (t < t1) return y0 - g * t * t / 2;
    let v = g * t1 * 0.52, r = t - t1;
    for (let i = 0; i < 3; i++) { const d = 2 * v / g; if (r < d) return BALL_R + v * r - g * r * r / 2; r -= d; v *= 0.5; }
    return BALL_R;
  }
  function ballAt(t) {
    if (!shot || t <= 0) return [0, BALL_R, 0];
    const { to, goal } = shot, u = Math.min(1, t / HIT_AT), end = goal ? GOAL.z : GOAL.z - 1.05, arc = Math.sin(Math.PI * u);
    if (u < 1) return [to.x * u - (Math.sign(to.x) || 1) * 0.4 * arc, BALL_R + (to.y - BALL_R) * u + 0.5 * arc, end * u];
    const s = t - HIT_AT;
    if (goal) return [to.x * (1 - 0.05 * smooth(s)), bounce(to.y, Math.max(0, s - 0.1)), GOAL.z + (netDepth(to.y) - 0.2) * smooth(s / 0.14)];
    const e = 1 - Math.exp(-1.7 * s);
    return [to.x + (Math.sign(to.x) || 1) * 0.8 * e, bounce(to.y, s), end - 5 * e];
  }
  function ballMat(t) {
    const fly = Math.max(0, Math.min(t, HIT_AT)), late = Math.max(0, t - HIT_AT), a = 0.5 + fly * 15 + (1 - Math.exp(-2 * late)) * 4, b = 0.4 + (shot ? shot.to.x : 0) * fly * 1.6;
    const ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
    return matOf([cb, sa * sb, -ca * sb], [0, ca, sa], [sb, -sa * cb, ca * cb], ballAt(t), BALL_R);
  }

  function size() {
    w = cv.clientWidth; h = cv.clientHeight;
    cv.width = Math.round(w * quality); cv.height = Math.round(h * quality);
    /* darvoza ekran enining 84 foizini egallaydi, to'p pastdan 22px yuqorida turadi */
    const far = GOAL.z + CAM_BACK;
    f = 0.84 * w * far / GOAL.w; hy = h - 2.2 * f / CAM_BACK - 22;
    const s = f / far, cw = GOAL.w / 5 * s, ch = GOAL.h / 3 * s;
    document.querySelectorAll(".aim").forEach((b, i) => { b.style.cssText = `left:${w / 2 + (i % 5 - 2.5) * cw}px;top:${hy - (GOAL.h - cam.y) * s + Math.floor(i / 5) * ch}px;width:${cw}px;height:${ch}px`; });
  }
  function draw(now) {
    if (cv.clientWidth !== w || cv.clientHeight !== h) size();
    if (!w) return;
    const t = shot ? (now - shot.t0) / 1000 : -1, since = t - HIT_AT, e = shot && !calm ? smooth(t / 0.8) : 0;
    const shake = shot && since > 0 && !calm ? Math.exp(-since * 7) * Math.sin(since * 60) * 0.05 : 0;
    cam.x = shot ? shot.to.x * 0.24 * e : 0; cam.y = 2.2 + shake; cam.z = -CAM_BACK + 1.7 * e;
    const n = 1, fr = 110, px = 2 * f / w, py = 2 * f / h, sk = 1 - 2 * hy / h, a = (fr + n) / (fr - n), b = -2 * fr * n / (fr - n);
    const view = matMul([px, 0, 0, 0, 0, py, 0, 0, 0, sk, a, 1, 0, 0, b, 0], matOf([1, 0, 0], [0, 1, 0], [0, 0, 1], [-cam.x, -cam.y, -cam.z]));
    const pose = keeperPose(now, t), bm = ballMat(t);
    const frame = [rod([-W, 0, GOAL.z], [-W, GOAL.h + 0.06, GOAL.z], 0.07), rod([W, 0, GOAL.z], [W, GOAL.h + 0.06, GOAL.z], 0.07), rod([-W - 0.07, GOAL.h + 0.06, GOAL.z], [W + 0.07, GOAL.h + 0.06, GOAL.z], 0.07)];
    gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.clearColor(1, 1, 1, 1);
    gl.useProgram(dprog); gl.viewport(0, 0, SM, SM); gl.activeTexture(gl.TEXTURE0);
    for (const sun of suns) {
      depthPass = sun; gl.bindFramebuffer(gl.FRAMEBUFFER, sun.fb); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.uniformMatrix4fv(dn.uV, false, sun.M);
      pose.forEach(([m, M, x]) => { if (!x) put(m, M); }); put(orb, bm); frame.forEach((M) => put(post, M));
    }
    depthPass = null; gl.bindFramebuffer(gl.FRAMEBUFFER, null);

    gl.useProgram(prog); gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0.03, 0.042, 0.068, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    suns.forEach((sun, i) => { gl.activeTexture(gl.TEXTURE1 + i); gl.bindTexture(gl.TEXTURE_2D, sun.map); gl.uniform1i(i ? un.uD2 : un.uD1, i + 1); gl.uniformMatrix4fv(i ? un.uS2 : un.uS1, false, sun.M); });
    gl.activeTexture(gl.TEXTURE0); gl.uniform1i(un.uS, 0);
    gl.uniformMatrix4fv(un.uV, false, view); gl.uniform3f(un.uE, cam.x, cam.y, cam.z); gl.uniform2f(un.uR, cv.width, cv.height);
    put(stand, ID4, { light: 1, tint: [0.5, 0.52, 0.6, 1] });
    put(crowd, ID4, { tex: tex.crowd, light: 1, tint: [0.36, 0.38, 0.46, 1], blur: 0.6 });
    put(boards, ID4, { tex: tex.board, light: 1, tint: [0.5, 0.5, 0.52, 1], shift: [calm ? 0 : (now / 26000) % 1, 0], blur: 0.3 });
    put(field, ID4, { tex: tex.grass, kind: 2 }); put(lines, ID4, { surf: [0.8, 0.03] }); put(spot, ID4, { surf: [0.8, 0.03] });
    if (quality > 1.3) put(blades, ID4, { kind: 3 });
    drawNet(since);
    /* 15 ta katak darvoza og'zida: darvozabon va to'p doim ularning oldida ko'rinadi */
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    for (let i = 0; i < 15; i++) { const p = spotPos(i); put(card, matOf([CELL.w, 0, 0], [0, CELL.h, 0], [0, 0, 1], [p.x, p.y, GOAL.z]), { tex: i === pick ? tex.cellOn : tex.cell, light: 2 }); }
    gl.depthMask(true); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    frame.forEach((M) => put(post, M, { surf: [0.3, 0.05] }));
    pose.forEach(([m, M, x]) => put(m, M, x || { kind: 1 }));
    const skin = { tex: tex.ball, surf: [0.36, 0.045] };
    if (t > 0 && t < HIT_AT && !calm) { gl.depthMask(false); for (let i = 5; i > 0; i--) put(orb, ballMat(Math.max(0, t - i * 0.0065)), { ...skin, tint: [1, 1, 1, 0.2] }); gl.depthMask(true); }
    put(orb, bm, skin);
    /* projektorlar va telefon chaqnashlari */
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE); gl.depthMask(false);
    lamps.forEach((p) => glowAt(p, 0.95, 1));
    for (const x of [-7.6, 0, 7.6]) glowAt([x, 8.6, 22.9], 8, 0.42);
    const cheer = shot && shot.goal && since > 0 ? Math.exp(-since * 0.9) : 0;
    phones.forEach((q) => { const k = calm ? 0.4 : Math.max(0, Math.sin(now / 1000 * q.v * (1 + cheer * 5) + q.s)) ** 14; if (k > 0.03) glowAt(q.p, 0.5 + cheer * 0.5, k * (0.5 + cheer * 0.5)); });
    gl.depthMask(true);
  }
  return {
    cv, draw,
    pick(zone) { pick = zone; },
    shoot(zone, keeper, goal) { shot = { to: spotPos(zone), keeper, goal, t0: performance.now() }; },
    start() {
      shot = null; pick = -1; w = 0;
      const me = ++run;
      let last = 0, sum = 0, n = -8;
      const loop = (now) => {
        if (me !== run || !cv.isConnected || !$("stage").classList.contains("open")) return;
        const dt = now - last; last = now;
        /* kadrlar sekinlashsa, tasvir aniqligi pasayadi: silliq harakat muhimroq */
        if (dt < 250 && ++n > 0) { sum += dt; if (n === 24) { if (sum / n > 23 && quality > 1.25) { quality = Math.max(1.25, quality * 0.78); w = 0; } n = -4; sum = 0; } }
        draw(now); requestAnimationFrame(loop);
      };
      draw(performance.now()); requestAnimationFrame(loop);
    },
    shot: () => shot,
    quality: () => quality,
  };
}
let penView = null;
function openPenalty() {
  const me = STATE.me || {};
  if (busy || !me.can_daily) return;
  const r = me.next_daily_reward || 50;
  playTone(620, 0.06, "triangle", 0.07);
  setGlow("#1c3350");
  document.body.classList.add("locked");
  $("stBody").innerHTML = `<h1 style="margin-top:6px;">${tr("pen_title")}</h1>
    <div class="pen" id="pen"><div class="aims">${Array.from({ length: 15 }, (_, i) => `<button class="aim" aria-label="${tr("pen_spot", { n: i + 1 })}" onclick="kick(${i})"></button>`).join("")}</div></div>
    <div class="pen-out" id="penOut" role="status"><p>${tr("pen_hint", { r, s: r / 2 })}</p></div>
    <div class="acts late" id="resActs" style="grid-template-columns:1fr;visibility:hidden;"><button class="act main" onclick="closeStage()"><b>${tr("close")}</b></button></div>`;
  $("stage").classList.add("open");
  $("stage").scrollTop = 0;
  /* Bitta sahna qayta ishlatiladi: har ochilganda yangi WebGL yaratilmaydi */
  const cv = penView ? penView.cv : document.createElement("canvas");
  cv.id = "penCv";
  cv.setAttribute("aria-hidden", "true");
  $("pen").prepend(cv);
  if (!penView) {
    penView = penScene(cv);
    cv.addEventListener("webglcontextlost", () => { penView = null; });
  }
  if (penView) penView.start();
  else $("pen").classList.add("plain");
}
async function kick(zone) {
  if (busy) return;
  busy = true;
  document.querySelectorAll(".aim").forEach((b, i) => { b.disabled = true; b.classList.toggle("pick", i === zone); });
  if (penView) penView.pick(zone);
  let res;
  try {
    res = await api("/api/daily", { zone });
  } catch (e) {
    res = { error: tr("error") };
  }
  if (res.error) {
    busy = false;
    closeStage();
    toast(trServer(res.error));
    return syncState();
  }
  $("pen").classList.add("shot");
  playTone(130, 0.12, "square", 0.09);
  haptic("medium");
  if (penView) penView.shoot(zone, res.keeper, res.goal);
  await wait(HIT_AT * 1000);
  if (res.goal) {
    flash("#ffffff");
    if (document.body.classList.contains("ny")) nyFire(4);
    playWinSound();
    haptic("heavy");
  } else {
    playTone(200, 0.2, "sawtooth", 0.06);
    haptic("light");
  }
  $("penOut").innerHTML = `<strong class="${res.goal ? "win" : ""}">${tr(res.goal ? "pen_goal" : "pen_save")}</strong><span class="num">${COIN}+${res.reward}</span>`;
  await wait(700);
  $("resActs").style.visibility = "";
  $("resActs").classList.add("on");
  busy = false;
  syncState();
}

/* ===== BATTLE ===== */
function renderBattle(hidden) {
  const b = lastBattle;
  const over = b && !hidden;
  const side = (who, p, lost) => `<div class="${over && lost ? "lost" : ""}"><div class="who">${who}</div>${cardHTML(p || { name: "", rarity: "", ovr: "", pos: "" }, p && !hidden ? "flip" : "down flip")}<div class="nm">${p && !hidden ? `${esc(shortName(p.name))}<small class="num">${fmt(p.value)} ${tr("token")}</small>` : ""}</div></div>`;
  const total = b ? b.user_player.value + b.bot_player.value : 0;
  $("battleOut").innerHTML = `<div class="duel">${side(tr("battle_you"), b?.user_player, b && !b.won)}<div class="vs">VS</div>${side(tr("battle_bot"), b?.bot_player, b?.won)}</div>
    <div class="verdict num" style="color:var(${b?.won ? "--ok" : "--bad"})">${over ? tr(b.won ? "battle_win" : "battle_lose") : ""}${over && b.won ? `<div style="margin-top:4px;color:var(--token)">${COIN} ${fmt(total)}</div>` : ""}</div>`;
}
async function startBattle() {
  if (busy) return;
  busy = true;
  $("battleBtn").disabled = true;
  try {
    const res = await api("/api/battle", { user_id: user.id, case_id: $("battleSelect").value });
    if (res.error) throw new Error(trServer(res.error));
    lastBattle = res;
    renderBattle(true);
    const cards = document.querySelectorAll("#battleOut .pc");
    for (const c of cards) {
      await wait(450);
      c.classList.remove("down");
      playTone(480, 0.07, "triangle", 0.08);
      haptic("medium");
    }
    await wait(700);
    renderBattle();
    if (res.won) playWinSound();
    else playTone(220, 0.2, "sawtooth", 0.06);
    syncState();
  } catch (e) {
    toast(e.message || tr("error"));
  }
  busy = false;
  $("battleBtn").disabled = false;
}

/* ===== QOLGAN AMALLAR ===== */
async function act(url, body) {
  try {
    const res = await api(url, { user_id: user.id, ...body });
    if (!res.error) playWinSound();
    toast(trServer(res.message || res.error));
    await syncState();
    return res;
  } catch (e) {
    toast(tr("error"));
  }
}
const checkSponsor = (channel) => act("/api/sponsor_check", { channel });
const sellCard = (inv_id) => act("/api/sell", { inv_id });
/* Barchasini sotish: birinchi bosishda faqat so'raydi, sotish alohida tugma bilan tasdiqlanadi */
let sellAsk = 0;
function renderSellAll() {
  const inv = STATE.me?.inventory || [], sum = `${COIN} <b>${fmt(inv.reduce((n, p) => n + p.value, 0))}</b>`;
  if (!inv.length) sellAsk = 0;
  setHTML("sellAll", !inv.length ? "" : sellAsk
    ? `<div class="blk"><p class="num">${tr("sell_ask", { n: inv.length, sum })}</p><div class="two"><button class="btn" onclick="sellAll()">${tr("sell_btn")}</button><button class="btn ghost" onclick="askSellAll(false)">${tr("cancel")}</button></div></div>`
    : `<button class="btn ghost wide num" onclick="askSellAll(true)">${tr("sell_all")} ${sum}</button>`);
}
function askSellAll(on) {
  sellAsk = on ? Date.now() : 0;
  renderSellAll();
}
async function sellAll() {
  /* Tez ikki marta bosilganda bexosdan sotilib ketmasin */
  if (!sellAsk || Date.now() - sellAsk < 500) return;
  sellAsk = 0;
  $("sellAll").querySelectorAll("button").forEach((b) => { b.disabled = true; });
  await act("/api/sell_all", {});
  renderSellAll();
}
function applyPromo() {
  const code = $("promoInp").value.trim();
  if (code) act("/api/promo", { code });
}
function exchangeCoin(package_id) {
  const efootball_id = $("efIdInp").value.trim();
  if (efootball_id.length < 6) return toast(tr("efid_need"));
  act("/api/exchange-coins", { package_id, efootball_id });
}
function copyRef() {
  if (!STATE.bot_username) return toast(tr("loading"));
  $("refLinkInp").select();
  navigator.clipboard?.writeText($("refLinkInp").value);
  playTone(650, 0.06);
  toast(tr("copied"));
}
function openLink(url) {
  if (tg) tg.openTelegramLink(url);
  else window.open(url, "_blank");
}
function shareRef() {
  if (!STATE.bot_username) return toast(tr("loading"));
  openLink(`https://t.me/share/url?url=${encodeURIComponent($("refLinkInp").value)}&text=${encodeURIComponent(tr("share_text"))}`);
}
function openSponsor(ch) {
  openLink(`https://t.me/${ch.replace("@", "")}`);
}
async function buyStars(package_id) {
  let res;
  try {
    res = await api("/api/invoice", { user_id: user.id, package_id });
  } catch (e) {
    return toast(tr("error"));
  }
  if (res.invoice_link && tg) tg.openInvoice(res.invoice_link, () => syncState());
  else toast(trServer(res.error) || tr("open_in_tg"));
}
function buyCard(pid) {
  if (!STATE.bot_username) return toast(tr("loading"));
  openLink(`https://t.me/${STATE.bot_username}?start=pay_${pid}`);
  if (tg) tg.close();
}
async function loadRefTop() {
  const note = (t) => setHTML("refTopList", `<p>${t}</p>`);
  if (!$("refTopList")._h) note(tr("loading"));
  try {
    const list = (await api("/api/ref_top")).top || [];
    if (!list.length) return note(tr("top_empty"));
    setHTML("refTopList", list.map((u, i) => `<div class="row"><span class="rank">${i + 1}</span><span class="g"><b>${esc(u.username ? "@" + u.username : u.first_name)}</b></span><span class="pr num">${u.ref_count} ${tr("top_ref")}</span></div>`).join(""));
  } catch (e) {
    note(tr("load_error"));
  }
}
async function loadMyRefs() {
  const note = (t) => setHTML("myRefList", `<p>${t}</p>`);
  if (!$("myRefList")._h) note(tr("loading"));
  try {
    const res = await api("/api/my_refs");
    if (res.error) return note(esc(trServer(res.error)));
    const list = res.refs || [];
    if (!list.length) return note(tr("ref_none"));
    setHTML("myRefList", list.map((u) => `<div class="row"><span class="g"><b>${esc(u.first_name)}</b><small class="num">${esc(u.date)}</small></span><span class="pr num">${COIN}+500</span></div>`).join(""));
  } catch (e) {
    note(tr("load_error"));
  }
}
/* Hafta tugashini server aytadi (yakshanba 24:00, Toshkent), hisob ham o'sha paytda nollanadi */
function updateRefTimer() {
  if (!STATE.ref_end) return;
  const diff = STATE.ref_end * 1000 - Date.now();
  if (diff <= 0) { $("refTopTimer").innerHTML = `<b>${tr("top_end")}</b>`; return; }
  const p = (n) => String(Math.floor(n)).padStart(2, "0");
  $("refTopTimer").innerHTML = `${tr("top_left")} <b>${Math.floor(diff / 86400000)} ${tr("days_short")} ${p((diff % 86400000) / 3600000)}:${p((diff % 3600000) / 60000)}:${p((diff % 60000) / 1000)}</b>`;
}
setInterval(updateRefTimer, 1000);

/* ===== YANGI YIL: 15-dekabrdan 14-yanvargacha o'zi yonadi va o'zi o'chadi (Toshkent vaqti) ===== */
const NY_COLORS = ["#ffc940", "#ff5a4f", "#4fd68a", "#45b8ff"];
let nySparks = [];
let nyLeft = 0;
function nyInfo(ms = Date.now()) {
  const t = new Date(ms + 18000000), m = t.getUTCMonth(), d = t.getUTCDate(), year = t.getUTCFullYear() + (m === 11 ? 1 : 0);
  return { on: (m === 11 && d >= 15) || (m === 0 && d <= 14), year, left: Math.max(0, Math.ceil((Date.UTC(year, 0, 1) - 18000000 - ms) / 1000)) };
}
function nyLine() {
  const { on, year, left } = nyInfo();
  document.body.classList.toggle("ny", on);
  if (!on) return;
  const p = (n) => String(Math.floor(n)).padStart(2, "0"), days = Math.floor(left / 86400);
  setHTML("nyLine", left
    ? `🎄 ${tr("ny_left", { y: year })} <b>${days ? `${days} ${tr("days_short")} ` : ""}${p((left % 86400) / 3600)}:${p((left % 3600) / 60)}:${p(left % 60)}</b>`
    : `🎉 <b>${tr("ny_happy", { y: year })}</b>`);
  if (nyLeft && !left) { nyFire(9); playWinSound(); haptic("heavy"); }
  nyLeft = left;
}
/* Mushakbozlik: yangi yil kirganda, golda va hisoblagich bosilganda */
function nyFire(n = 3) {
  for (let k = 0; k < n; k++) setTimeout(() => {
    const x = innerWidth * (0.15 + Math.random() * 0.7), y = innerHeight * (0.16 + Math.random() * 0.34), c = NY_COLORS[k % 4];
    for (let i = 0; i < 34; i++) { const a = i / 34 * Math.PI * 2, v = 70 + Math.random() * 130; nySparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, t: 0, c }); }
  }, k * 280);
}
function nyGarland() {
  const W = document.documentElement.clientWidth, n = Math.max(4, Math.round(W / 62)), s = W / n;
  let wire = "M0 1", bulbs = "";
  for (let i = 0; i < n; i++) {
    wire += `Q${(i + 0.5) * s} 22 ${(i + 1) * s} 1`;
    [0.2, 0.5, 0.8].forEach((t, k) => {
      const x = (i + t) * s, y = 5 + 42 * t * (1 - t), c = NY_COLORS[(i * 3 + k) % 4];
      bulbs += `<g style="animation-delay:-${((i * 3 + k) * 0.7) % 2.4}s"><circle cx="${x}" cy="${y}" r="7" fill="${c}" opacity="0.24"/><ellipse cx="${x}" cy="${y}" rx="2.4" ry="3.6" fill="${c}"/></g>`;
    });
  }
  $("garland").innerHTML = `<defs><linearGradient id="snowG" x1="0" y1="0" x2="0" y2="1"><stop offset="0.3" stop-color="#fff"/><stop offset="1" stop-color="#bcd6f7"/></linearGradient></defs><path d="${wire}" fill="none" stroke="rgba(255,255,255,0.3)"/>${bulbs}`;
}
function nyStart() {
  nyLine();
  setInterval(nyLine, 1000);
  if (!nyInfo().on) return;
  nyGarland();
  const cv = $("snow"), g = cv.getContext("2d"), dot = document.createElement("canvas");
  dot.width = dot.height = 32;
  const dg = dot.getContext("2d"), grad = dg.createRadialGradient(16, 16, 0, 16, 16, 16);
  grad.addColorStop(0, "#fff"); grad.addColorStop(0.35, "rgba(255,255,255,0.75)"); grad.addColorStop(1, "rgba(255,255,255,0)");
  dg.fillStyle = grad; dg.fillRect(0, 0, 32, 32);
  let W = 0, H = 0, last = 0, flakes = [];
  const size = () => {
    const k = Math.min(devicePixelRatio || 1, 1.5);
    W = innerWidth; H = innerHeight; cv.width = W * k; cv.height = H * k; g.setTransform(k, 0, 0, k, 0, 0);
    /* z - uzoqlik: yaqin qor parchasi katta va tez, uzoqdagisi mayda va sekin */
    flakes = Array.from({ length: Math.min(60, Math.round(W * H / 7500)) }, () => ({ x: Math.random() * W, y: Math.random() * H, z: 0.2 + Math.random() * 0.8, s: Math.random() * 6.3 }));
  };
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const loop = (now) => {
    requestAnimationFrame(loop);
    if (now - last < 30) return;
    const dt = Math.min(60, now - last) / 1000;
    last = now;
    g.clearRect(0, 0, W, H);
    if (!document.body.classList.contains("ny")) return;
    if (!calm) for (const f of flakes) {
      f.y += (12 + 48 * f.z) * dt; f.x += Math.sin(now / 1500 + f.s) * 12 * f.z * dt;
      if (f.y > H + 8) { f.y = -8; f.x = Math.random() * W; }
      const r = 2 + 8 * f.z * f.z;
      g.globalAlpha = 0.25 + 0.5 * f.z; g.drawImage(dot, f.x - r / 2, f.y - r / 2, r, r);
    }
    nySparks = nySparks.filter((p) => (p.t += dt) < 1.3);
    for (const p of nySparks) {
      p.vx *= 0.965; p.vy = p.vy * 0.965 + 70 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      g.globalAlpha = 1 - p.t / 1.3; g.fillStyle = p.c; g.beginPath(); g.arc(p.x, p.y, 1.9, 0, 6.3); g.fill();
    }
    g.globalAlpha = 1;
  };
  size();
  window.addEventListener("resize", () => { size(); nyGarland(); });
  requestAnimationFrame(loop);
}

/* ===== TIL ===== */
document.addEventListener("click", (e) => {
  const sw = $("langSwitch");
  sw.classList.toggle("open", !!e.target.closest(".lang-cur") && !sw.classList.contains("open"));
});
function applyLang(lang) {
  LANG = lang;
  document.documentElement.lang = lang;
  const me = STATE.me || {};
  const vars = { d: me.next_day || 1, r: me.next_daily_reward || 50, n: me.ref_count || 0 };
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.innerHTML = tr(el.dataset.i18n, vars); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = tr(el.dataset.i18nPh); });
  $("langCur").textContent = lang.toUpperCase();
  document.querySelectorAll(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
  if (user && user.id) render();
  if (!busy) renderBattle();
  updateRefTimer();
  nyLine();
  if ($("top").classList.contains("active")) loadRefTop();
  if ($("refs").classList.contains("active")) loadMyRefs();
}
function setLang(lang) {
  if (!["uz", "ru", "en"].includes(lang)) lang = "uz";
  localStorage.setItem("packrush_lang", lang);
  applyLang(lang);
}
applyLang(LANG);
nyStart();
syncState();
setInterval(syncState, 8000);
</script>
</body>
</html>"""

@app.get("/api/coin-packages")
async def get_coin_packages():
    return {"packages": COIN_PACKAGES}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
