import asyncio
import os
import random
import time
from contextlib import asynccontextmanager

import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandObject, CommandStart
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
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from datetime import datetime, timezone
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://packrush.onrender.com/app")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")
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
    ("c07", "Top CB Big Time", "Defense Pack", 900, "🛡️", ["p77", "p76", "p75", "p74", "p73", "p72", "p71", "p70", "p69", "p68"]),
    ("c06", "World Player of the Year", "2026 Pack", 1000, "🏆", ["p66", "p65", "p64", "p63", "p62", "p61", "p60", "p59", "p58", "p57"]),
("c09", "Epic Right Midfielders", "RMF Legends Pack", 1500, "⚡", ["p97", "p96", "p95", "p94", "p93", "p92", "p91", "p90", "p89", "p88"]),
    ("c08", "Epic Strikers (CF)", "CF Legends Pack", 1600, "🔥", ["p87", "p86", "p85", "p84", "p83", "p82", "p81", "p80", "p79", "p78"]),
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
        # ~7-8 ta ochishda o'rtacha 1 ta kuchli/top karta tushishi uchun
        if ratio >= 1.8:      # Eng zo'r afsonalar (Cruyff, Gullit, Figo, Kane)
            return 4
        elif ratio >= 1.4:    # Yuqori reytingli kartalar
            return 9
        elif ratio >= 1.05:   # Pack narxidan biroz baland
            return 18
        elif ratio >= 0.75:   # O'rta kartalar
            return 85
        else:                 # Asosiy "filler" kartalar
            return 260

    # Qolgan barcha packlar uchun
    if ratio >= 1.4:
        return 25
    elif ratio >= 1.0:
        return 55
    elif ratio >= 0.75:
        return 110
    elif ratio >= 0.55:
        return 180
    else:
        return 220
PLAYER_MAP = {p["id"]: p for p in ALL_PLAYERS}
CASES = {}
for cid, title, sub, price, emoji, pids in RAW_CASES:
    cards = []
    for pid in pids:
        p = PLAYER_MAP.get(pid)
        if p:
            card = dict(p)
            card["weight"] = calc_card_weight(card.get("value", 300), price, cid)
            cards.append(card)
    CASES[cid] = {
        "id": cid,
        "title": title,
        "sub": sub,
        "price": price,
        "emoji": emoji,
        "cards": cards,
    }

class AdminStates(StatesGroup):
    waiting_broadcast = State()
    waiting_promo_code = State()
    waiting_promo_reward = State()
    waiting_promo_uses = State()
    waiting_sponsor = State()
    waiting_receipt = State()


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
                    inviter_label = f"@{username}" if username else (first_name or "Doʻstingiz")
                    try:
                        await bot.send_message(
                            valid_ref,
                            f"🎉 <b>Yangi referal!</b>\n\n"
                            f"👤 <b>{inviter_label}</b> sizning havolangiz orqali botga qoʻshildi!\n"
                            f"🪙 Mukofot: <b>+500 Token</b>\n"
                            f"💳 Yangi balans: <b>{ref_row['tokens']:,} Token</b> (Jami takliflar: {ref_row['ref_count']} ta)",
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
    return ADMIN_ID == 0 or user_id == ADMIN_ID


def get_reply_kb(user_id: int):
    rows = [[KeyboardButton(text="⚽ O'yinni ochish (Mini App)", web_app=WebAppInfo(url=f"{WEBAPP_URL}?uid={user_id}"), style="primary")]]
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
        f"✅ <b>{row['first_name']}</b> (<code>{target_id}</code>)\n"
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
    f"⚽ <b>PackRush — eFootball</b> ga xush kelibsiz, {message.from_user.first_name}!\n\n"
    f"🪙 Balansingiz: <b>{u['tokens']} Token</b>\n"
    f"🎁 Keys Battle va afsonaviy kartalar sizni kutmoqda!",
    parse_mode="HTML",
    reply_markup=inline_kb,
)
    await message.answer("👇 Quyidagi tugma orqali o'yinga kiring:", reply_markup=get_reply_kb(message.from_user.id))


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
        u_label = f"@{r['username']}" if r["username"] else (r["first_name"] or "Manager")
        lines.append(f"• {u_label} (<code>{r['user_id']}</code>) — <b>{r['tokens']:,} 🪙</b>")
    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=get_reply_kb(message.from_user.id))

@dp.callback_query(F.data.startswith("paid:"))
async def user_paid_prompt(call: CallbackQuery, state: FSMContext):
    pid = call.data.split(":")[1]
    await state.update_data(pay_pkg=pid)
    await state.set_state(AdminStates.waiting_receipt)
    await call.message.answer("📸 Toʻlov chekini (rasm yoki skrinshot) shu yerga yuboring:")
    await call.answer()


@dp.message(AdminStates.waiting_receipt, F.photo)
async def user_send_receipt(message: types.Message, state: FSMContext):
    data = await state.get_data()
    pid = data.get("pay_pkg", "pkg1")
    pkg = next((x for x in TOKEN_PACKAGES if x["id"] == pid), TOKEN_PACKAGES[0])
    await state.clear()
    await message.answer("✅ Chekingiz adminga yuborildi! Tez orada tasdiqlanadi.")
    if ADMIN_ID:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"ok_pay:{message.from_user.id}:{pkg['tokens']}"),
                    InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"rej_pay:{message.from_user.id}"),
                ]
            ]
        )
        await bot.send_photo(
            ADMIN_ID,
            photo=message.photo[-1].file_id,
            caption=(
                f"💳 <b>Yangi toʻlov cheki!</b>\n"
                f"👤 User: {message.from_user.first_name} (<code>{message.from_user.id}</code>)\n"
                f"🪙 Paket: <b>{pkg['tokens']} Token</b> ({pkg['price_uzs']})"
            ),
            parse_mode="HTML",
            reply_markup=kb,
        )


@dp.callback_query(F.data.startswith("ok_pay:"))
async def approve_card_payment(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, uid_str, tokens_str = call.data.split(":")
    uid, tokens = int(uid_str), int(tokens_str)
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2", tokens, uid)
    await call.message.edit_caption(caption=call.message.caption + "\n\n✅ <b>TASDIQLANDI!</b>", parse_mode="HTML")
    try:
        await bot.send_message(uid, f"✅ Toʻlovingiz tasdiqlandi! Hisobingizga <b>+{tokens} Token</b> qoʻshildi!", parse_mode="HTML")
    except Exception:
        pass
    await call.answer("Tasdiqlandi!")


@dp.callback_query(F.data.startswith("rej_pay:"))
async def reject_card_payment(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    uid = int(call.data.split(":")[1])
    await call.message.edit_caption(caption=call.message.caption + "\n\n❌ <b>BEKOR QILINDI!</b>", parse_mode="HTML")
    try:
        await bot.send_message(uid, "❌ Yuborgan toʻlov chekingiz tasdiqlanmadi.")
    except Exception:
        pass
    await call.answer("Bekor qilindi")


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
    await call.message.answer("✍️ Barcha foydalanuvchilarga yuboriladigan habarni yozing (rasm, video yoki matn boʻlishi mumkin):")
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
            m = await message.copy_to(uid)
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
    if not db_pool or not MAIN_CHANNEL_ID:
        await message.answer("Baza yoki asosiy kanal sozlanmagan.")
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
        tag = f"@{r['username']}" if r["username"] else r["first_name"]
        lines.append(f"{medals[i-1]} {tag} — <b>{r['ref_count']}</b> ref")
    lines.append("\n🎁 Token mukofotlar admin tomonidan beriladi.")
    await bot.send_message(MAIN_CHANNEL_ID, "\n".join(lines), parse_mode="HTML")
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
async def adm_del_execute(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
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
            await bot.delete_message(row["chat_id"], row["message_id"])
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
    txt = "📢 <b>Homiy kanallar (Mini App Bonuslar boʻlimida chiqadi):</b>\n\n"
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
    await state.clear()
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO sponsor_channels (channel, reward) VALUES ($1, 250) ON CONFLICT (channel) DO UPDATE SET reward = 250",
                raw,
            )
    await message.answer(
        f"✅ Homiy kanal qoʻshildi: <b>{raw}</b>\n🎁 Bonus miqdori: <b>250 Token</b> (Mini App → Bonus boʻlimida koʻrinadi).",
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
    user_id: int
    case_id: str


class SellReq(BaseModel):
    user_id: int
    inv_id: int


class DailyReq(BaseModel):
    user_id: int


class PromoReq(BaseModel):
    user_id: int
    code: str


class SponsorCheckReq(BaseModel):
    user_id: int
    channel: str


class BattleReq(BaseModel):
    user_id: int
    case_id: str


class InvoiceReq(BaseModel):
    user_id: int
    package_id: str

class ExchangeCoinReq(BaseModel):
    user_id: int
    package_id: str
    efootball_id: str

def pick_card(case_obj: dict) -> dict:
    cards = case_obj["cards"]
    weights = [c["weight"] for c in cards]
    return random.choices(cards, weights=weights, k=1)[0]


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    polling_task = asyncio.create_task(dp.start_polling(bot)) if BOT_TOKEN else None
    yield
    if polling_task:
        polling_task.cancel()
    if db_pool:
        await db_pool.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

ONLINE_SESSIONS: dict[int, float] = {}
LIVE_DROPS: list[dict] = []


def record_drop(user_name: str, player: dict, case_title: str):
    LIVE_DROPS.insert(0, {
        "user": user_name[:12],
        "case": case_title,
        "player": player,
        "ts": int(time.time()),
    })
    if len(LIVE_DROPS) > 30:
        LIVE_DROPS.pop()


def get_online_count() -> int:
    now = time.time()
    expired = [uid for uid, ts in ONLINE_SESSIONS.items() if now - ts > 45]
    for uid in expired:
        del ONLINE_SESSIONS[uid]
    return max(1, len(ONLINE_SESSIONS))

async def verify_user_sponsors(user_id: int) -> int:
    if not db_pool or not BOT_TOKEN:
        return 0
    deducted_total = 0
    async with db_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT sc.channel, COALESCE(s.reward, 250) AS reward
            FROM sponsor_claims sc
            LEFT JOIN sponsor_channels s ON sc.channel = s.channel
            WHERE sc.user_id = $1
        """, user_id)
        for r in rows:
            ch = r["channel"]
            rew = r["reward"]
            try:
                member = await bot.get_chat_member(chat_id=ch, user_id=user_id)
                is_left = member.status in ("left", "kicked")
            except Exception:
                is_left = False

            if is_left:
              
                await conn.execute("UPDATE users SET tokens = GREATEST(0, COALESCE(tokens, 0) - $1) WHERE user_id = $2", rew, user_id)
                deducted_total += rew
                try:
                    await bot.send_message(
                        user_id,
                        f"⚠️ Siz <b>{ch}</b> homiy kanalidan chiqib ketganingiz sababli hisobingizdan <b>-{rew} Token</b> qaytarib olindi!\n\n"
                        f"Kanalga qayta obuna boʻlib, Bonuslar boʻlimidan tokenni qayta olishingiz mumkin.",
                        parse_mode="HTML"
                    )
                except Exception:
                    pass
    return deducted_total
@app.get("/")
async def root():
    return {"status": "ok", "app": "PackRush"}


@app.get("/api/state")
async def api_state(user_id: int, first_name: str = "Manager", username: str = ""):
    ONLINE_SESSIONS[user_id] = time.time()
    await verify_user_sponsors(user_id)
    u = await get_or_create_user(user_id, username, first_name)
    me = await bot.get_me() if BOT_TOKEN else None
    bot_username = me.username if me else "packrush_bot"

    now = int(time.time())
    last_d = u.get("last_daily") or 0
    streak = u.get("daily_streak") or 0
    if now - last_d > 172800 and last_d > 0:
        streak = 0
    next_day = (streak % 7) + 1
    next_daily_reward = next_day * 50

    inv = []
    sponsors = []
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
            sp_rows = await conn.fetch("SELECT channel, reward FROM sponsor_channels")
            cl_rows = await conn.fetch("SELECT channel FROM sponsor_claims WHERE user_id = $1", user_id)
            claimed_set = {x["channel"] for x in cl_rows}
            for s in sp_rows:
                sponsors.append({
                    "channel": s["channel"],
                    "reward": s["reward"],
                    "claimed": s["channel"] in claimed_set,
                })

    return {
        "online": get_online_count(),
        "live_drops": LIVE_DROPS,
        "bot_username": bot_username,
        "sponsors": sponsors,
        "cases": list(CASES.values()),
        "players": ALL_PLAYERS,
        "packages": TOKEN_PACKAGES,
        "coin_packages": COIN_PACKAGES,
        "me": {
            "user_id": u["user_id"],
            "tokens": u["tokens"],
            "days_passed": int((now - int(u["created_at"].timestamp())) // 86400) if u.get("created_at") else 0,
            "ref_count": u["ref_count"],
            "daily_streak": streak,
            "next_day": next_day,
            "next_daily_reward": next_daily_reward,
            "can_daily": (now - last_d) >= 86400,
            "inventory": inv,
        },
    }


@app.post("/api/open")
async def api_open(req: OpenReq):
    try:
        case_obj = CASES.get(req.case_id)
        if not case_obj:
            return {"error": "Keys topilmadi"}
        deducted = await verify_user_sponsors(req.user_id)
        if deducted > 0:
            return {"error": f"⚠️ Homiy kanaldan chiqib ketganingiz uchun -{deducted} Token yechildi!"}
        won = pick_card(case_obj)
        u = await get_or_create_user(req.user_id)
        if db_pool:
            async with db_pool.acquire() as conn:
                async with conn.transaction():
                    updated = await conn.fetchrow(
                        "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2 AND COALESCE(tokens, 0) >= $1 RETURNING tokens",
                        case_obj["price"],
                        req.user_id,
                    )
                    if not updated:
                        return {"error": "Token yetarli emas!"}
                    await conn.execute(
                        """
                        INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        """,
                        req.user_id, won["id"], won["name"], won["ovr"], won["pos"], won["rarity"], won["value"], won["color"],
                    )
        record_drop(u.get("first_name", "Manager"), won, case_obj["title"])
        return {"player": won}
    except Exception as e:
        return {"error": f"Server xatosi: {str(e)}"}
@app.post("/api/sell")
async def api_sell(req: SellReq):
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


@app.post("/api/daily")
async def api_daily(req: DailyReq):
    if not db_pool:
        return {"error": "DB ulanmagan"}
    now = int(time.time())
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
            reward = new_streak * 50
            await conn.execute(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1, last_daily = $2, daily_streak = $3 WHERE user_id = $4",
                reward, now, new_streak, req.user_id,
            )
    return {"message": f"🔥 {new_streak}-kunlik seriya! +{reward} Token qoʻshildi!"}


@app.post("/api/sponsor_check")
async def api_sponsor_check(req: SponsorCheckReq):
    if not db_pool:
        return {"error": "DB ulanmagan"}
    ch = req.channel.strip()
    async with db_pool.acquire() as conn:
        sp = await conn.fetchrow("SELECT * FROM sponsor_channels WHERE channel = $1", ch)
        if not sp:
            return {"error": "Kanal topilmadi"}
        claimed = await conn.fetchrow("SELECT 1 FROM sponsor_claims WHERE user_id = $1 AND channel = $2", req.user_id, ch)
        if claimed:
            return {"error": "Siz bu kanal uchun bonus olgansiz!"}
    try:
        member = await bot.get_chat_member(chat_id=ch, user_id=req.user_id)
        if member.status in ("left", "kicked", "restricted"):
            return {"error": f"Avval {ch} kanaliga obuna boʻling!"}
    except Exception:
        return {"error": f"Avval {ch} kanaliga obuna boʻling (yoki bot kanalda admin emas)."}
    reward = sp["reward"] or 250
    async with db_pool.acquire() as conn:
        async with conn.transaction():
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
async def api_promo(req: PromoReq):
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
BATTLE_LOSS_STREAK: dict[int, int] = {}

@app.post("/api/battle")
async def api_battle(req: BattleReq):
    case_obj = CASES.get(req.case_id)
    if not case_obj:
        return {"error": "Keys topilmadi"}
    await get_or_create_user(req.user_id)
    user_p = pick_card(case_obj)
    bot_p = pick_card(case_obj)
    streak = BATTLE_LOSS_STREAK.get(req.user_id, 0)
    win_chance = 0.35 if streak >= 7 else 0.18
    won = random.random() < win_chance
    BATTLE_LOSS_STREAK[req.user_id] = 0 if won else streak + 1
    prize_card = bot_p if won else user_p
    if db_pool:
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                updated = await conn.fetchrow(
                    "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2 AND COALESCE(tokens, 0) >= $1 RETURNING tokens",
                    case_obj["price"], req.user_id,
                )
                if not updated:
                    return {"error": "Token yetarli emas!"}
                await conn.execute(
                    """
                    INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """,
                    req.user_id, prize_card["id"], prize_card["name"], prize_card["ovr"],
                    prize_card["pos"], prize_card["rarity"], prize_card["value"], prize_card["color"],
                )
    return {"user_player": user_p, "bot_player": bot_p, "won": won}
@app.post("/api/invoice")
async def api_invoice(req: InvoiceReq):
    pkg = next((x for x in TOKEN_PACKAGES if x["id"] == req.package_id), None)
    if not pkg:
        return {"error": "Paket topilmadi"}
    if not BOT_TOKEN:
        return {"error": "BOT_TOKEN sozlanmagan"}
    link = await bot.create_invoice_link(
        title=f"{pkg['tokens']} PackRush Token",
        description=f"PackRush eFootball hisobini {pkg['tokens']} tokenga toʻldirish",
        payload=f"tokens:{req.user_id}:{pkg['tokens']}",
        provider_token="",
        currency="XTR",
        prices=[types.LabeledPrice(label=f"{pkg['tokens']} Token", amount=pkg["stars"])],
    )
    return {"invoice_link": link}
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
async def api_exchange_coins(req: ExchangeCoinReq):
    pkg = next((x for x in COIN_PACKAGES if x["id"] == req.package_id), None)
    if not pkg:
        return {"error": "Paket topilmadi"}
    ef_id = (req.efootball_id or "").strip()
    if not ef_id:
        return {"error": "eFootball ID ni kiriting!"}
    u = await get_or_create_user(req.user_id)
    req_tokens = pkg["tokens_required"]
    if db_pool:
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                updated = await conn.fetchrow(
                    "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2 AND COALESCE(tokens, 0) >= $1 RETURNING tokens",
                    req_tokens, req.user_id,
                )
                if not updated:
                    return {"error": f"Token yetarli emas! Kerak: {req_tokens:,} Token."}
    if ADMIN_ID and BOT_TOKEN:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Coin tushirildi", callback_data=f"ok_coin:{req.user_id}:{pkg['coins']}"),
            InlineKeyboardButton(text="❌ Qaytarish", callback_data=f"rej_coin:{req.user_id}:{req_tokens}"),
        ]])
        try:
            await bot.send_message(
                ADMIN_ID,
                f"🪙 <b>Yangi eFootball Coin soʻrovi!</b>\n\n"
                f"👤 User: {u.get('first_name', 'Manager')} (<code>{req.user_id}</code>)\n"
                f"🎮 eFootball ID: <code>{ef_id}</code>\n"
                f"💎 Paket: <b>{pkg['title']}</b>\n"
                f"🔥 Yechildi: <b>{req_tokens:,} Token</b>",
                parse_mode="HTML",
                reply_markup=kb,
            )
        except Exception:
            pass
    return {"ok": True, "message": f"✅ {pkg['title']} uchun soʻrov yuborildi! Tez orada hisobingizga tushiriladi."}

    if ADMIN_ID and BOT_TOKEN:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Coin tushirildi", callback_data=f"ok_coin:{req.user_id}:{pkg['coins']}"),
            InlineKeyboardButton(text="❌ Qaytarish", callback_data=f"rej_coin:{req.user_id}:{req_tokens}"),
        ]])
        try:
            await bot.send_message(
                ADMIN_ID,
                f"🪙 <b>Yangi eFootball Coin soʻrovi!</b>\n\n"
                f"👤 User: {u.get('first_name', 'Manager')} (<code>{req.user_id}</code>)\n"
                f"🎮 eFootball ID: <code>{ef_id}</code>\n"
                f"💎 Paket: <b>{pkg['title']}</b>\n"
                f"🔥 Yechildi: <b>{req_tokens:,} Token</b>",
                parse_mode="HTML",
                reply_markup=kb
            )
        except Exception:
            pass

    return {"ok": True, "message": f"✅ {pkg['title']} uchun soʻrov yuborildi! Tez orada hisobingizga tushiriladi."}


@dp.callback_query(F.data.startswith("ok_coin:"))
async def approve_coin_exchange(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, uid_str, coins_str = call.data.split(":")
    uid, coins = int(uid_str), int(coins_str)
    await call.message.edit_text(call.message.text + "\n\n✅ <b>COIN TUSHIRILDI!</b>", parse_mode="HTML")
    try:
        await bot.send_message(uid, f"🎉 Tabriklaymiz! Hisobingizga <b>{coins} eFootball Coins</b> muvaffaqiyatli oʻtkazildi!", parse_mode="HTML")
    except Exception:
        pass
    await call.answer("Tasdiqlandi!")


@dp.callback_query(F.data.startswith("rej_coin:"))
async def reject_coin_exchange(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, uid_str, tok_str = call.data.split(":")
    uid, tok = int(uid_str), int(tok_str)
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2", tok, uid)
    await call.message.edit_text(call.message.text + "\n\n❌ <b>BEKOR QILINDI (Token qaytarildi)</b>", parse_mode="HTML")
    try:
        await bot.send_message(uid, f"❌ eFootball Coin soʻrovingiz bekor qilindi va <b>{tok:,} Token</b> hisobingizga qaytarildi.", parse_mode="HTML")
    except Exception:
        pass
   
@app.get("/app", response_class=HTMLResponse)
async def serve_app():
    return build_mini_app_html()


def build_mini_app_html() -> str:
    return """<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>PackRush — eFootball Arena</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #08090d;
    --surface: #12151f;
    --surface-2: #181c29;
    --border: rgba(255, 255, 255, 0.07);
    --text: #f8fafc;
    --muted: #8690a6;
    --gold: #fbbf24;
    --green: #22c55e;
    --blue: #3b82f6;
    --purple: #8b5cf6;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background-color: var(--bg);
    background-image:
      radial-gradient(circle at 15% 0%, rgba(59, 130, 246, 0.14), transparent 45%),
      radial-gradient(circle at 85% 15%, rgba(139, 92, 246, 0.12), transparent 45%),
      radial-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 22px 22px;
    color: var(--text);
    min-height: 100vh;
    padding-bottom: 92px;
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
  }
/* Splash Screen (SHOT style neon logo) */
  #splashScreen {
    position: fixed;
    inset: 0;
    z-index: 9999;
    background: #000000;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: opacity 0.45s ease, visibility 0.45s ease;
  }
  #splashScreen.hide {
    opacity: 0;
    visibility: hidden;
    pointer-events: none;
  }
  .splash-circle {
    width: 148px;
    height: 148px;
    border-radius: 50%;
    background: radial-gradient(circle at 50% 45%, #0c1224 0%, #05070e 75%, #020308 100%);
    border: 1.5px solid rgba(96, 165, 250, 0.25);
    box-shadow:
      0 0 45px rgba(59, 130, 246, 0.35),
      0 0 90px rgba(139, 92, 246, 0.22),
      inset 0 0 24px rgba(59, 130, 246, 0.18);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    animation: splashPulse 1.8s ease-in-out infinite;
  }
  .splash-title {
    font-size: 21px;
    font-weight: 800;
    letter-spacing: 1.5px;
    line-height: 1.05;
    text-align: center;
    background: linear-gradient(180deg, #60a5fa 0%, #a855f7 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 10px rgba(139, 92, 246, 0.65));
  }
  .splash-sub {
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #64748b;
    margin-top: 5px;
  }
  @keyframes splashPulse {
    0%, 100% { transform: scale(1); box-shadow: 0 0 40px rgba(59,130,246,0.32), 0 0 80px rgba(139,92,246,0.2); }
    50% { transform: scale(1.04); box-shadow: 0 0 60px rgba(59,130,246,0.5), 0 0 110px rgba(139,92,246,0.35); }
  }
  /* 3D Gold Coin SVG helper */
  .coin-ico {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    vertical-align: middle;
    flex-shrink: 0;
  }

  /* Live Drop Ribbon */
  .live-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    background: rgba(11, 13, 19, 0.96);
    border-bottom: 1px solid var(--border);
    overflow: hidden;
  }
  .live-pill {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 5px;
    padding: 12px 7px;
    border-radius: 12px;
    background: linear-gradient(180deg, rgba(34,197,94,0.18), rgba(34,197,94,0.06));
    border: 1px solid rgba(34,197,94,0.32);
    color: #4ade80;
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 0.8px;
    flex-shrink: 0;
    z-index: 5;
  }
  .pulse {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #22c55e;
    animation: pulseAnim 1.5s infinite;
  }
  @keyframes pulseAnim {
    0% { box-shadow: 0 0 0 0 rgba(34,197,94,0.75); }
    70% { box-shadow: 0 0 0 7px rgba(34,197,94,0); }
    100% { box-shadow: 0 0 0 0 rgba(34,197,94,0); }
  }
  .live-marquee { overflow: hidden; width: 100%; position: relative; }
  .live-track { display: flex; gap: 8px; width: max-content; animation: marqueeScroll 150s linear infinite; }
  @keyframes marqueeScroll { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }

  .ef-mini {
    width: 80px;
    height: 98px;
    border-radius: 14px;
    position: relative;
    overflow: hidden;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 6px;
    border: 1px solid rgba(255,255,255,0.2);
    box-shadow: 0 6px 16px rgba(0,0,0,0.55);
  }
  .ef-mini img {
    position: absolute;
    bottom: 16px;
    right: -3px;
    width: 62px;
    height: 68px;
    object-fit: cover;
    border-radius: 10px;
  }
  .ef-mini .ovr { position: relative; z-index: 2; font-size: 13px; font-weight: 800; line-height: 1; text-shadow: 0 2px 6px rgba(0,0,0,0.85); }
  .ef-mini .pos { position: relative; z-index: 2; font-size: 8px; font-weight: 700; opacity: 0.9; }
  .ef-mini .bot-info {
    position: relative;
    z-index: 2;
    background: rgba(8,10,16,0.78);
    backdrop-filter: blur(6px);
    border-radius: 7px;
    padding: 2.5px 4px;
    text-align: center;
  }
  .ef-mini .pname { font-size: 8.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ef-mini .uname { font-size: 7.5px; color: #94a3b8; }

  .rar-bigtime { background: linear-gradient(145deg, #78350f 0%, #eab308 50%, #422006 100%); border-color: rgba(253,224,71,0.6) !important; }
  .rar-epic { background: linear-gradient(145deg, #500724 0%, #db2777 50%, #3b0764 100%); border-color: rgba(244,114,182,0.55) !important; }
  .rar-highlight { background: linear-gradient(145deg, #0c4a6e 0%, #0284c7 50%, #1e1b4b 100%); border-color: rgba(56,189,248,0.55) !important; }
  .rar-trending { background: linear-gradient(145deg, #064e3b 0%, #10b981 50%, #022c22 100%); border-color: rgba(52,211,153,0.55) !important; }
  .rar-base { background: linear-gradient(145deg, #1e293b 0%, #475569 50%, #0f172a 100%); border-color: rgba(148,163,184,0.4) !important; }

  /* Top Header */
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 14px;
    background: rgba(10, 12, 18, 0.85);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    position: sticky;
    top: 0;
    z-index: 40;
    border-bottom: 1px solid var(--border);
  }
 .lang-switch {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  flex-shrink: 0;
}

.lang-btn {
  border: 0;
  background: transparent;
  color: #9fb0c8;
  font-size: 10px;
  font-weight: 700;
  padding: 3px 5px;
  border-radius: 6px;
  cursor: pointer;
  line-height: 1.1;
}

.lang-btn.active {
  background: #2563eb;
  color: #ffffff;
}
  .logo-box { display: flex; align-items: center; gap: 8px; }
  .logo-txt {
    font-size: 17px;
    font-weight: 800;
    letter-spacing: 0.6px;
    background: linear-gradient(90deg, #ffffff 10%, #60a5fa 60%, #a78bfa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .online-box {
    display: flex;
    align-items: center;
    gap: 5px;
    background: rgba(34,197,94,0.1);
    border: 1px solid rgba(34,197,94,0.22);
    padding: 3px 8px;
    border-radius: 99px;
    font-size: 11px;
    font-weight: 700;
    color: #4ade80;
  }
  .snd-btn {
    background: var(--surface);
    border: 1px solid var(--border);
    color: #cbd5e1;
    width: 32px;
    height: 32px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: transform 0.15s ease;
  }
  .snd-btn:active { transform: scale(0.93); }
  .bal-box {
    display: flex;
    align-items: center;
    gap: 8px;
    background: var(--surface);
    border: 1px solid var(--border);
    padding: 4px 5px 4px 11px;
    border-radius: 12px;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.05);
  }
  .bal-num {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 13.5px;
    font-weight: 800;
    color: #fff;
  }
  .add-btn {
    width: 26px;
    height: 26px;
    border-radius: 8px;
    border: none;
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: #03240f;
    font-weight: 800;
    font-size: 17px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    box-shadow: 0 2px 10px rgba(34,197,94,0.35);
    transition: transform 0.15s ease;
  }
  .add-btn:active { transform: scale(0.92); }

  .wrap { max-width: 960px; margin: 0 auto; padding: 12px; }

  /* Promo Banner (SHOT style 3D pop-out) */
  .banner {
    background: linear-gradient(125deg, #171c2c 0%, #121521 55%, #231942 100%);
    border: 1px solid rgba(139, 92, 246, 0.28);
    border-radius: 20px;
    padding: 15px 16px;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    position: relative;
    box-shadow: 0 10px 28px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.06);
  }
  .banner h2 { font-size: 14.5px; font-weight: 800; margin-bottom: 3px; letter-spacing: -0.2px; }
  .banner p { font-size: 11.5px; color: var(--muted); }
  .banner-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    background: linear-gradient(135deg, #fbbf24, #f59e0b);
    color: #0b0c10;
    border: none;
    border-radius: 12px;
    padding: 9px 13px;
    font-size: 12px;
    font-weight: 800;
    cursor: pointer;
    white-space: nowrap;
    box-shadow: 0 4px 16px rgba(245,158,11,0.35);
    transition: transform 0.15s ease;
  }
  .banner-btn:active { transform: scale(0.95); }

  /* Cases Grid */
  .grid-cases { display: grid; grid-template-columns: repeat(2, 1fr); gap: 11px; }
  @media (min-width: 640px) { .grid-cases { grid-template-columns: repeat(4, 1fr); } }

  .c-card {
    background: linear-gradient(180deg, var(--surface-2) 0%, var(--surface) 100%);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 11px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    cursor: pointer;
    box-shadow: 0 8px 22px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05);
    transition: transform 0.16s ease, border-color 0.2s ease;
  }
  .c-card:active { transform: scale(0.96); border-color: rgba(59,130,246,0.45); }
  .c-img-wrap {
    width: 100%;
    height: 116px;
    border-radius: 15px;
    background: radial-gradient(circle at 50% 45%, rgba(59,130,246,0.22), rgba(10,12,18,0.95));
    border: 1px solid rgba(255,255,255,0.04);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    margin-bottom: 9px;
  }
  .c-badge {
    position: absolute;
    bottom: 6px;
    right: 6px;
    background: rgba(10,12,18,0.82);
    backdrop-filter: blur(6px);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 3px 7px;
    font-size: 12px;
    z-index: 4;
  }
  .c-name { font-size: 13px; font-weight: 700; margin-bottom: 2px; letter-spacing: -0.2px; }
  .c-desc { font-size: 11px; color: var(--muted); margin-bottom: 9px; }
  .c-price {
    width: 100%;
    padding: 7px 10px;
    border-radius: 11px;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(251,191,36,0.22);
    color: #fff;
    font-size: 12.5px;
    font-weight: 800;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
  }

  /* Player Cards */
  .grid-players { display: grid; grid-template-columns: repeat(2, 1fr); gap: 11px; }
  @media (min-width: 640px) { .grid-players { grid-template-columns: repeat(4, 1fr); } }
  .ef-card {
    border-radius: 18px;
    padding: 10px;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 208px;
    border: 1.5px solid rgba(255,255,255,0.22);
    box-shadow: 0 10px 26px rgba(0,0,0,0.55);
  }
  .ef-card::before {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(125deg, rgba(255,255,255,0.24) 0%, transparent 45%, rgba(255,255,255,0.06) 100%);
    pointer-events: none;
    z-index: 3;
  }
  .ef-top { position: relative; z-index: 4; display: flex; justify-content: space-between; align-items: flex-start; }
  .ef-ovr { font-size: 26px; font-weight: 800; line-height: 0.95; text-shadow: 0 2px 8px rgba(0,0,0,0.8); }
  .ef-pos { font-size: 11px; font-weight: 800; margin-top: 2px; text-shadow: 0 1px 4px #000; }
  .ef-rar-tag {
    font-size: 8.5px;
    font-weight: 800;
    padding: 3px 7px;
    border-radius: 7px;
    background: rgba(8,10,16,0.68);
    backdrop-filter: blur(4px);
    border: 1px solid rgba(255,255,255,0.18);
    text-transform: uppercase;
  }
  .ef-portrait {
    position: absolute;
    bottom: 46px;
    left: 50%;
    transform: translateX(-50%);
    width: 124px;
    height: 132px;
    object-fit: cover;
    z-index: 2;
    border-radius: 14px;
  }
  .ef-footer {
    position: relative;
    z-index: 4;
    background: rgba(10,12,18,0.84);
    backdrop-filter: blur(8px);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 6px;
    text-align: center;
    margin-top: auto;
  }
  .ef-name { font-size: 11.5px; font-weight: 800; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .btn-sell {
    width: 100%;
    padding: 5px;
    border-radius: 8px;
    border: 1px solid rgba(239,68,68,0.3);
    background: rgba(239,68,68,0.18);
    color: #fecaca;
    font-size: 10.5px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
  }

  /* Panels & Inputs */
  .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 16px;
    margin-bottom: 12px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.04);
  }
  .panel h3 { font-size: 15px; font-weight: 800; display: flex; align-items: center; gap: 6px; }
  .streak-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; margin: 11px 0 13px; }
  .st-day {
    background: #0b0d13;
    border: 1px solid var(--border);
    border-radius: 11px;
    padding: 7px 2px;
    text-align: center;
    font-size: 9.5px;
    font-weight: 700;
    color: var(--muted);
  }
  .st-day.done { background: rgba(34,197,94,0.14); border-color: rgba(34,197,94,0.45); color: #4ade80; }
  .st-day.curr { background: rgba(251,191,36,0.15); border-color: rgba(251,191,36,0.55); color: #fbbf24; }
  .inp {
    width: 100%;
    padding: 11px 13px;
    border-radius: 12px;
    background: #0a0c12;
    border: 1px solid var(--border);
    color: #fff;
    font-family: inherit;
    font-size: 13px;
    margin: 9px 0 11px;
    outline: none;
  }
  .inp:focus { border-color: rgba(59,130,246,0.55); }
  .btn-main {
    width: 100%;
    padding: 11px;
    border-radius: 12px;
    border: none;
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: #fff;
    font-family: inherit;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 16px rgba(37,99,235,0.32);
    transition: transform 0.15s ease;
  }
  .btn-main:active { transform: scale(0.97); }
  .btn-green {
    width: 100%;
    padding: 10px;
    border-radius: 12px;
    border: 1px solid rgba(34,197,94,0.35);
    background: rgba(34,197,94,0.14);
    color: #4ade80;
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 700;
    cursor: pointer;
    transition: transform 0.15s ease;
  }
  .btn-green:active { transform: scale(0.97); }

  /* Floating Bottom Nav (Clean SVG icons) */
  .bottom-nav {
    position: fixed;
    bottom: 10px;
    left: 10px;
    right: 10px;
    z-index: 60;
    max-width: 560px;
    margin: 0 auto;
    background: rgba(16, 19, 29, 0.88);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 20px;
    padding: 6px;
    display: grid;
   grid-template-columns: repeat(7, 1fr);
    gap: 3px;
    box-shadow: 0 14px 36px rgba(0,0,0,0.75);
  }
  .b-tab {
    background: transparent;
    border: none;
    color: var(--muted);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    padding: 7px 2px;
    border-radius: 14px;
    font-family: inherit;
    font-size: 10px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.18s ease;
  }
  .b-tab svg { width: 18px; height: 18px; stroke-width: 2.1; }
  .b-tab.active {
    background: linear-gradient(180deg, rgba(59,130,246,0.24), rgba(59,130,246,0.1));
    color: #fff;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.12);
  }
  .b-tab.active svg { color: #60a5fa; }

  /* Modal */
  .modal {
    display: none;
    position: fixed;
    inset: 0;
    z-index: 100;
    background: rgba(6, 7, 11, 0.9);
    backdrop-filter: blur(12px);
    align-items: center;
    justify-content: center;
    padding: 14px;
  }
  .modal.open { display: flex; }
  .modal-card {
    width: 100%;
    max-width: 500px;
    background: var(--surface);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 24px;
    padding: 16px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.8);
  }
  .r-box {
    position: relative;
    overflow: hidden;
    height: 136px;
    background: #08090e;
    border-radius: 16px;
    border: 1px solid var(--border);
    margin: 12px 0;
  }
  .r-pin {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 50%;
    width: 3px;
    background: var(--gold);
    z-index: 10;
    box-shadow: 0 0 14px var(--gold);
  }
  .r-strip { display: flex; align-items: center; height: 100%; gap: 8px; padding-left: 50%; will-change: transform; }
  .r-cell {
    min-width: 100px;
    height: 114px;
    border-radius: 13px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 5px;
    text-align: center;
    flex-shrink: 0;
    border: 1.5px solid rgba(255,255,255,0.2);
  }
  .r-cell img { width: 54px; height: 54px; border-radius: 10px; object-fit: cover; margin-bottom: 4px; }
  .sec { display: none; }
  .sec.active { display: block; }
  #rarity-flash { position: fixed; inset: 0; pointer-events: none; z-index: 9999; opacity: 0; }
.flash-epic { background: radial-gradient(circle, rgba(255, 215, 0, 0.95) 0%, rgba(255, 140, 0, 0.45) 55%, transparent 100%); animation: screenFlash 0.9s ease-out forwards; }
.flash-bigtime { background: radial-gradient(circle, rgba(217, 70, 239, 0.95) 0%, rgba(124, 58, 237, 0.5) 55%, transparent 100%); animation: screenFlash 1.1s ease-out forwards; }
@keyframes screenFlash { 0% { opacity: 0; transform: scale(0.95); } 15% { opacity: 1; transform: scale(1); } 100% { opacity: 0; transform: scale(1.1); } }
.card-walkout { animation: cardPopIn 0.75s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards; }
@keyframes cardPopIn { 0% { opacity: 0; transform: scale(0.35) translateY(35px) rotateY(90deg); } 55% { opacity: 1; transform: scale(1.08) translateY(-6px) rotateY(0deg); } 100% { opacity: 1; transform: scale(1) translateY(0) rotateY(0deg); } }
.glow-epic { box-shadow: 0 0 28px rgba(255, 200, 0, 0.85), 0 0 55px rgba(255, 140, 0, 0.5); border: 2px solid #ffd700 !important; }
.glow-bigtime { box-shadow: 0 0 32px rgba(217, 70, 239, 0.9), 0 0 65px rgba(124, 58, 237, 0.6); border: 2px solid #e879f9 !important; }
/* 3D / Glass-Neon: Balans, Banner, Keys, Kartalar va Top-5 */
.bal-box {
  position: relative;
  background: linear-gradient(145deg, rgba(30, 41, 59, 0.92), rgba(15, 23, 42, 0.96));
  border: 1px solid rgba(251, 191, 36, 0.28);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.14);
}
.bal-box .coin-ico {
  filter: drop-shadow(0 0 8px rgba(251, 191, 36, 0.55));
  animation: coinFloat 2.8s ease-in-out infinite;
}
@keyframes coinFloat {
  0%, 100% { transform: translateY(0) rotateY(0deg); }
  50% { transform: translateY(-2px) rotateY(22deg); }
}

.banner {
  transform-style: preserve-3d;
  background:
    radial-gradient(circle at 88% 20%, rgba(251, 191, 36, 0.22), transparent 42%),
    linear-gradient(125deg, #19223a 0%, #111624 55%, #2a184b 100%);
  border: 1px solid rgba(167, 139, 250, 0.36);
  box-shadow: 0 16px 34px rgba(0, 0, 0, 0.55), 0 0 28px rgba(59, 130, 246, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.12);
}
.banner-btn {
  box-shadow: 0 8px 20px rgba(245, 158, 11, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.45);
}

.grid-cases, .grid-players {
  perspective: 900px;
}

.c-card {
  transform-style: preserve-3d;
  background: linear-gradient(165deg, rgba(30, 38, 58, 0.96) 0%, rgba(15, 19, 30, 0.98) 100%);
  border: 1px solid rgba(96, 165, 250, 0.18);
  box-shadow: 0 14px 28px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08);
  transition: transform 0.18s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
.c-card:hover {
  transform: translateY(-4px) rotateX(3deg);
  border-color: rgba(96, 165, 250, 0.45);
  box-shadow: 0 20px 36px rgba(0, 0, 0, 0.65), 0 0 22px rgba(59, 130, 246, 0.22);
}
.c-img-wrap {
  box-shadow: inset 0 0 24px rgba(59, 130, 246, 0.18), 0 8px 18px rgba(0, 0, 0, 0.45);
}

.ef-card {
  transform-style: preserve-3d;
  will-change: transform;
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.62), inset 0 1px 0 rgba(255, 255, 255, 0.22);
  transition: transform 0.14s ease-out, box-shadow 0.2s ease;
}
.ef-card::after {
  content: "";
  position: absolute;
  inset: -40%;
  background: linear-gradient(115deg, transparent 35%, rgba(255, 255, 255, 0.22) 50%, transparent 65%);
  transform: translateX(-65%) rotate(12deg);
  animation: foilSweep 4.5s ease-in-out infinite;
  pointer-events: none;
  z-index: 3;
}
@keyframes foilSweep {
  0%, 72% { transform: translateX(-65%) rotate(12deg); opacity: 0; }
  85% { opacity: 1; }
  100% { transform: translateX(75%) rotate(12deg); opacity: 0; }
}

#top .panel {
  background: linear-gradient(170deg, rgba(24, 29, 46, 0.96), rgba(13, 16, 26, 0.98));
  border: 1px solid rgba(251, 191, 36, 0.22);
  box-shadow: 0 18px 38px rgba(0, 0, 0, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.08);
}
#refTopList > div:nth-child(1) {
  border-color: rgba(251, 191, 36, 0.45) !important;
  box-shadow: 0 0 18px rgba(251, 191, 36, 0.16);
}
#refTopList > div:nth-child(2) {
  border-color: rgba(203, 213, 225, 0.35) !important;
}
#refTopList > div:nth-child(3) {
  border-color: rgba(217, 119, 6, 0.35) !important;
}
#refTopTimer {
  background: linear-gradient(180deg, rgba(251, 191, 36, 0.12), rgba(11, 13, 19, 0.92)) !important;
  border-color: rgba(251, 191, 36, 0.3) !important;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

/* 3 + 4 + 6: Panellar/Tugmalar, Topbar/Live Drop va Splash Screen */
.topbar {
  background: linear-gradient(180deg, rgba(16, 21, 34, 0.92), rgba(9, 11, 18, 0.88)) !important;
  border-bottom: 1px solid rgba(96, 165, 250, 0.16) !important;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55) !important;
}
.live-wrap {
  background: linear-gradient(90deg, rgba(10, 14, 24, 0.98), rgba(17, 22, 36, 0.96)) !important;
  box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.05);
}
.ef-mini {
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.ef-mini:hover {
  transform: translateY(-2px) scale(1.03);
  box-shadow: 0 10px 22px rgba(0, 0, 0, 0.72), 0 0 14px rgba(251, 191, 36, 0.22);
}

.panel {
  background: linear-gradient(165deg, rgba(24, 29, 44, 0.96) 0%, rgba(13, 16, 25, 0.98) 100%) !important;
  border: 1px solid rgba(255, 255, 255, 0.09) !important;
  box-shadow: 0 14px 32px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
}
.inp {
  background: rgba(8, 10, 16, 0.92) !important;
  border: 1px solid rgba(96, 165, 250, 0.16) !important;
  box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.55);
}
.btn-main {
  background: linear-gradient(135deg, #3b82f6 0%, #6366f1 100%) !important;
  box-shadow: 0 8px 22px rgba(59, 130, 246, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.32) !important;
}
.btn-green {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.24), rgba(22, 163, 74, 0.14)) !important;
  border-color: rgba(74, 222, 128, 0.45) !important;
  box-shadow: 0 6px 18px rgba(34, 197, 94, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
}

.splash-circle {
  position: relative;
}
.splash-circle::before {
  content: "";
  position: absolute;
  inset: -6px;
  border-radius: 50%;
  background: conic-gradient(from 0deg, transparent, rgba(96, 165, 250, 0.85), rgba(168, 85, 247, 0.85), transparent 72%);
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 2px));
  animation: splashSpin 2.6s linear infinite;
  pointer-events: none;
}
@keyframes splashSpin {
  to { transform: rotate(360deg); }
}
</style>
</head>
<body>
<div id="rarity-flash"></div>
<div id="splashScreen">
  <div class="splash-circle">
    <div class="splash-title">PACK<br>RUSH</div>
    <div class="splash-sub">eFOOTBALL</div>
  </div>
</div>
<div class="live-wrap">
  <div class="live-pill"><span class="pulse"></span>LIVE</div>
  <div class="live-marquee">
    <div class="live-track" id="liveTrack"></div>
  </div>
</div>

<div class="topbar">
  <div class="logo-box">
    <div class="logo-txt">PACK RUSH</div>
    <div class="online-box"><span class="pulse"></span> <span id="onlineNum">1</span></div>
  </div>
  <div style="display:flex;align-items:center;gap:7px;">
  <div class="lang-switch" id="langSwitch">
  <button type="button" class="lang-btn active" data-lang="uz" onclick="setLang('uz')">UZ</button>
  <button type="button" class="lang-btn" data-lang="ru" onclick="setLang('ru')">RU</button>
  <button type="button" class="lang-btn" data-lang="en" onclick="setLang('en')">EN</button>
</div>
    <button class="snd-btn" id="sndBtn" onclick="toggleSound()" aria-label="Sound">
      <svg id="sndSvg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>
    </button>
    <div class="bal-box">
      <span class="bal-num">
        <span class="coin-ico"><svg width="16" height="16" viewBox="0 0 24 24"><defs><radialGradient id="cg1" cx="35%" cy="30%" r="70%"><stop offset="0%" stop-color="#fef08a"/><stop offset="55%" stop-color="#f59e0b"/><stop offset="100%" stop-color="#b45309"/></radialGradient></defs><circle cx="12" cy="12" r="10" fill="url(#cg1)" stroke="#fde047" stroke-width="1.5"/><text x="12" y="16" text-anchor="middle" font-size="11" font-weight="900" fill="#78350f">P</text></svg></span>
        <span id="balVal">0</span>
      </span>
      <button class="add-btn" onclick="goTab('shop')">+</button>
    </div>
  </div>
</div>

<div class="wrap">
  <div id="cases" class="sec active">
    <div class="banner">
      <div>
        <h2>Kunlik bepul bonus!</h2>
        <p id="bannerSub">1-kun mukofoti: +50 Token</p>
      </div>
      <button class="banner-btn" id="bannerDailyBtn" onclick="goTab('bonus')">+50 Token</button>
    </div>
    <div class="grid-cases" id="casesGrid"></div>
  </div>

  <div id="battle" class="sec">
    <div class="panel">
      <h3>Keys Battle (1v1)</h3>
      <p style="font-size:12px;color:var(--muted);margin:5px 0 10px;">
        Bot bilan bir xil keys oching! Kimning o‘yinchisi qimmatroq chiqsa, <b>ikkala o‘yinchini ham</b> o‘zi oladi!
      </p>
      <select id="battleSelect" class="inp"></select>
      <button class="btn-main" onclick="startBattle()">Jangni boshlash</button>
      <div id="battleOut" style="margin-top:12px;"></div>
    </div>
  </div>


  <div id="bonus" class="sec">
    <div class="panel">
      <h3>7 kunlik seriya (Daily Streak)</h3>
      <div class="streak-grid" id="streakGrid"></div>
      <button class="btn-main" id="dailyBtn" onclick="claimDaily()">Kunlik bonusni olish</button>
    </div>

    <div id="sponsorList"></div>

    <div class="panel">
      <h3>Doʻstlarni taklif qilish (+500 Token)</h3>
      <p style="font-size:12px;color:var(--muted);margin-top:4px;">
        Har bir taklif qilingan doʻst uchun <b>+100 Token</b> oling! Takliflar soni: <b id="refCnt">0</b>
      </p>
      <input id="refLinkInp" class="inp" readonly />
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
        <button class="btn-green" onclick="copyRef()">Nusxalash</button>
        <button class="btn-main" onclick="shareRef()">Ulashish</button>
      </div>
    </div>

    <div class="panel">
      <h3>Promokod</h3>
      <input id="promoInp" class="inp" placeholder="Promokodni kiriting..." />
      <button class="btn-main" onclick="applyPromo()">Faollashtirish</button>
    </div>
  </div>

  <div id="coins" class="sec">
    <div class="panel" style="border-color:rgba(251,191,36,0.28);">
      <h3>Token ➔ eFootball Coins</h3>
      <p style="font-size:12px;color:var(--muted);margin-top:4px;">
        Botga kirganingizga <b>7 kun</b> to‘lgach, tokenlaringizni eFootball Coin’ga almashtirishingiz mumkin.
      </p>
      <div id="daysStatus" style="margin-top:8px;font-size:12px;font-weight:700;color:var(--gold);"></div>
      <input id="efIdInp" class="inp" placeholder="eFootball User ID (masalan: 123-456-789)" />
      <div id="coinExGrid" class="grid-cases" style="margin-top:8px;"></div>
    </div>
  </div>

  <div id="my" class="sec">
    <div class="grid-players" id="myGrid"></div>
  </div>

  <div id="all" class="sec">
    <div class="grid-players" id="allGrid"></div>
  </div>

  <div id="shop" class="sec">
    <div class="panel" style="margin-bottom:10px;">
      <h3>Token sotib olish</h3>
      <p style="font-size:12px;color:var(--muted);margin-top:3px;">Telegram Stars orqali avtomatik yoki Uzcard/Humo karta orqali toʻlang.</p>
    </div>
    <div class="grid-cases" id="shopGrid"></div>
  </div>
<div id="top" class="sec">
    <div class="panel">
        <h3>🏆 Top-5 Referal Reyting</h3>
        <div id="refTopList">Yuklanmoqda...</div>
        <div id="refTopTimer" style="margin-top:12px;padding:10px 12px;border-radius:12px;background:#0b0d13;border:1px solid var(--border);text-align:center;font-size:12.5px;color:var(--muted);"></div>
    </div>
</div>
<div class="bottom-nav">
  <button class="b-tab active" data-t="cases" onclick="goTab('cases')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/></svg>
    Keyslar
  </button>
  <button class="b-tab" data-t="battle" onclick="goTab('battle')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" y1="19" x2="19" y2="13"/><line x1="16" y1="16" x2="20" y2="20"/><line x1="19" y1="21" x2="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" y1="14" x2="9" y2="18"/><line x1="7" y1="17" x2="4" y2="20"/><line x1="3" y1="19" x2="5" y2="21"/></svg>
    Battle
  </button>
  <button class="b-tab" data-t="bonus" onclick="goTab('bonus')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5A4.8 8 0 0 1 12 8a4.8 8 0 0 1 4.5-5 2.5 2.5 0 0 1 0 5"/></svg>
    Bonus
  </button>
  <button class="b-tab" data-t="coins" onclick="goTab('coins')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M14.8 9A2 2 0 0 0 13 8h-2a2 2 0 0 0 0 4h2a2 2 0 0 1 0 4h-2a2 2 0 0 1-1.8-1"/><path d="M12 6v2"/><path d="M12 16v2"/></svg>
    Coins
  </button>
  <button class="b-tab" data-t="my" onclick="goTab('my')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
    Jamoam
  </button>
  <button class="b-tab" data-t="all" onclick="goTab('all')">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="9" rx="1.5"/><rect x="3" y="15" width="7" height="6" rx="1.5"/><rect x="14" y="15" width="7" height="6" rx="1.5"/></svg>
    Kartalar
  </button>
  <button class="b-tab" data-t="top" onclick="goTab('top')">
  🏆 Top-5
</button>
</div>

<div class="modal" id="caseModal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h3 id="mTitle" style="font-size:15px;font-weight:800;">Case</h3>
      <button onclick="closeModal()" style="background:none;border:none;color:#94a3b8;font-size:20px;cursor:pointer;">✕</button>
    </div>
    <div class="r-box">
      <div class="r-pin"></div>
      <div class="r-strip" id="rStrip"></div>
    </div>
    <div id="winOut" style="text-align:center;margin-bottom:10px;"></div>
    <button class="btn-main" id="spinBtn" onclick="spinCase()">Ochish</button>
    <div id="mCards" class="grid-players" style="margin-top:12px;max-height:220px;overflow-y:auto;"></div>
  </div>
</div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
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
const COIN_SVG = `<span class="coin-ico"><svg width="14" height="14" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#f59e0b" stroke="#fde047" stroke-width="1.8"/><text x="12" y="16" text-anchor="middle" font-size="11" font-weight="900" fill="#78350f">P</text></svg></span>`;
const EF_COIN_SVG = `<span class="coin-ico"><svg width="18" height="18" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#eab308" stroke="#fef08a" stroke-width="2"/><text x="12" y="16" text-anchor="middle" font-size="11" font-weight="900" fill="#422006">C</text></svg></span>`;

let STATE = { cases: [], players: [], packages: [], sponsors: [], live_drops: [], online: 1, bot_username: "packrush_bot", me: { tokens: 0, ref_count: 0, daily_streak: 0, next_day: 1, next_daily_reward: 50, inventory: [] } };
let activeCase = null;
let isSpinning = false;
let soundOn = true;
let audioCtx = null;
function triggerWalkoutEffect(rarity, cardElement) {
  const flashEl = document.getElementById("rarity-flash");
  const r = (rarity || "").toLowerCase();
  if (!flashEl) return;
  flashEl.className = "";
  void flashEl.offsetWidth;
  if (r.includes("big") || r.includes("show")) {
    flashEl.classList.add("flash-bigtime");
    if (cardElement) cardElement.classList.add("card-walkout", "glow-bigtime");
    if (window.Telegram?.WebApp?.HapticFeedback) {
      Telegram.WebApp.HapticFeedback.notificationOccurred("success");
    }
  } else if (r.includes("epic") || r.includes("legend")) {
    flashEl.classList.add("flash-epic");
    if (cardElement) cardElement.classList.add("card-walkout", "glow-epic");
    if (window.Telegram?.WebApp?.HapticFeedback) {
      Telegram.WebApp.HapticFeedback.impactOccurred("heavy");
    }
  }
}
function imgTag(src, cls = "") {
  if (!src) return "";
  return `<img class="${cls}" src="${src}" onerror="this.style.display='none'" />`;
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
  document.getElementById("sndBtn").style.opacity = soundOn ? "1" : "0.45";
  if (soundOn) playTone(600, 0.07);
}

function rarClass(r) {
  const k = (r || "").toLowerCase().replace(/\s+/g, "");
  if (k.includes("bigtime")) return "rar-bigtime";
  if (k.includes("epic")) return "rar-epic";
  if (k.includes("highlight")) return "rar-highlight";
  if (k.includes("trending")) return "rar-trending";
  return "rar-base";
}

async function api(url, body = null) {
  const opts = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : { method: "GET" };
  const r = await fetch(url, opts);
  return r.json();
}

async function syncState() {if (!user || !user.id || user.id === 123456789) {
    document.body.innerHTML = `<div style="display:flex;height:100vh;align-items:center;justify-content:center;text-align:center;padding:24px;color:#fff;background:#0a0b0e;font-family:sans-serif;">
      <div><h2>⚠️ Telegram orqali kiring</h2><p style="color:#9ca3af;margin-top:8px;">Iltimos, oʻyinni faqat @packrush_bot ichidagi tugma orqali oching.</p></div>
    </div>`;
    return;
  }
  try {
    const data = await api(`/api/state?user_id=${user.id}&first_name=${encodeURIComponent(user.first_name || "Manager")}&username=${encodeURIComponent(user.username || "")}`);
    if (data && !data.error) {
      STATE = data;
    }
    render();
  } catch (e) {
    console.error("Sync error:", e);
  } finally {
    const sp = document.getElementById("splashScreen");
    if (sp) sp.classList.add("hide");
  }
}

function render() {
  const me = STATE.me || {};
  document.getElementById("balVal").textContent = (me.tokens || 0).toLocaleString();
  document.getElementById("onlineNum").textContent = STATE.online || 1;
  document.getElementById("refCnt").textContent = me.ref_count || 0;
  document.getElementById("refLinkInp").value = `https://t.me/${STATE.bot_username}?start=${user.id}`;

  const nextDay = me.next_day || 1;
  const nextRew = me.next_daily_reward || 50;
  document.getElementById("bannerSub").textContent = `${nextDay}-kun mukofoti: +${nextRew} Token`;
  document.getElementById("bannerDailyBtn").innerHTML = `${COIN_SVG} +${nextRew}`;
  document.getElementById("dailyBtn").textContent = `${nextDay}-kun bonusini olish (+${nextRew} Token)`;

  let stHtml = "";
  for (let d = 1; d <= 7; d++) {
    const cls = d <= (me.daily_streak || 0) ? "done" : (d === nextDay ? "curr" : "");
    stHtml += `<div class="st-day ${cls}">${d}-kun<br>+${d * 50}</div>`;
  }
  document.getElementById("streakGrid").innerHTML = stHtml;

  const sps = STATE.sponsors || [];
  document.getElementById("sponsorList").innerHTML = sps.map(s => `
    <div class="panel">
      <h3>Homiy kanal: ${s.channel}</h3>
      <p style="font-size:12px;color:var(--muted);margin:5px 0 10px;">Kanalga obuna boʻling va <b>+${s.reward} Token</b> oling!</p>
      ${s.claimed ? `<button class="btn-green" disabled>Bonus olingan</button>` : `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
        <button class="btn-main" onclick="openSponsor('${s.channel}')">1. Obuna boʻlish</button>
        <button class="btn-green" onclick="checkSponsor('${s.channel}')">2. Tekshirish (+${s.reward})</button>
      </div>`}
    </div>
  `).join("");

  const baseDrops = [
    ...(STATE.live_drops || []),
    ...(STATE.players || []).map(p => ({ user: "eFootball", player: p }))
  ];
  const loopDrops = [...baseDrops, ...baseDrops];
  document.getElementById("liveTrack").innerHTML = loopDrops.map(d => {
    const p = d.player;
    return `
      <div class="ef-mini ${rarClass(p.rarity)}">
        <div><div class="ovr">${p.ovr}</div><div class="pos">${p.pos}</div></div>
        ${imgTag(p.img)}
        <div class="bot-info">
          <div class="pname">${p.name.split('(')[0]}</div>
          <div class="uname">${d.user}</div>
        </div>
      </div>
    `;
  }).join("");

  document.getElementById("casesGrid").innerHTML = (STATE.cases || []).map(c => {
    const top = c.cards[c.cards.length - 1];
    return `
      <div class="c-card" onclick="openCase('${c.id}')">
        <div class="c-img-wrap">
          <div class="ef-mini ${rarClass(top.rarity)}" style="transform:scale(1.07);">
            <div><div class="ovr">${top.ovr}</div><div class="pos">${top.pos}</div></div>
            ${imgTag(top.img)}
            <div class="bot-info"><div class="pname">${top.name.split('(')[0]}</div></div>
          </div>
          <span class="c-badge">${c.emoji}</span>
        </div>
        <div class="c-name">${c.title}</div>
        <div class="c-desc">${c.sub}</div>
        <div class="c-price">${COIN_SVG} ${c.price.toLocaleString()}</div>
      </div>
    `;
  }).join("");

  document.getElementById("battleSelect").innerHTML = (STATE.cases || []).map(c =>
    `<option value="${c.id}">${c.title} — ${c.price} Token</option>`
  ).join("");

  const inv = me.inventory || [];
  document.getElementById("myGrid").innerHTML = inv.length
    ? inv.map(p => cardHTML(p, true)).join("")
    : `<p style="color:var(--muted);grid-column:1/-1;text-align:center;padding:24px;">Hozircha oʻyinchilar yoʻq. Keys oching!</p>`;

  document.getElementById("allGrid").innerHTML = (STATE.players || []).map(p => cardHTML(p, false)).join("");

  const days = me.days_passed || 0;
  document.getElementById("daysStatus").textContent = days >= 7
    ? `Sizda ${days} kunlik staj bor — coin chiqarish ochiq!`
    : `Coin chiqarish ochilishiga yana ${7 - days} kun qoldi (${days}/7 kun)`;

  document.getElementById("coinExGrid").innerHTML = (STATE.coin_packages || []).map(cp => `
    <div class="c-card" style="cursor:default;border-color:rgba(251,191,36,0.22);">
      <div style="margin-bottom:5px;">${EF_COIN_SVG}</div>
      <div class="c-name">${cp.coins} Coins</div>
      <div class="c-desc" style="display:flex;align-items:center;justify-content:center;gap:4px;">${COIN_SVG} ${cp.tokens_required.toLocaleString()}</div>
      <button class="banner-btn" style="width:100%;" onclick="exchangeCoin('${cp.id}')">Almashtirish</button>
    </div>
  `).join("");

 const PACKAGES = [
  { id: "pkg_1k",  tag: "START",   tokens: 1000,  price_uzs: "5 000 so'm",  stars: 30 },
  { id: "pkg_2k",  tag: "POPULAR", tokens: 2000,  price_uzs: "10 000 so'm", stars: 55 },
  { id: "pkg_5k",  tag: "BEST",    tokens: 5000,  price_uzs: "20 000 so'm", stars: 110 },
  { id: "pkg_10k", tag: "VIP",     tokens: 10000, price_uzs: "40 000 so'm", stars: 210 }
];
const pkgs = (STATE.packages && STATE.packages.length) ? STATE.packages : PACKAGES;
document.getElementById("shopGrid").innerHTML = pkgs.map(pkg => `
  <div class="c-card" style="cursor:default;">
    <div style="font-size:10px;font-weight:800;color:var(--gold);margin-bottom:4px;letter-spacing:0.6px;">${pkg.tag}</div>
    <div class="c-name" style="display:flex;align-items:center;gap:5px;">${COIN_SVG} ${pkg.tokens.toLocaleString()}</div>
    <div class="c-desc">${pkg.price_uzs} · ${pkg.stars} Stars</div>
    <div style="display:flex;flex-direction:column;gap:6px;width:100%;">
      <button class="btn-main" style="padding:7px;font-size:11px;" onclick="buyStars('${pkg.id}')">⭐ ${pkg.stars} Stars</button>
      <button class="btn-green" style="padding:7px;font-size:11px;" onclick="buyCard('${pkg.id}')">Karta orqali</button>
    </div>
  </div>
`).join("");
}

function cardHTML(p, sellable) {
  return `
    <div class="ef-card ${rarClass(p.rarity)}">
      <div class="ef-top">
        <div>
          <div class="ef-ovr">${p.ovr}</div>
          <div class="ef-pos">${p.pos}</div>
        </div>
        <span class="ef-rar-tag">${p.rarity}</span>
      </div>
      ${imgTag(p.img, "ef-portrait")}
      <div class="ef-footer">
        <div class="ef-name">${p.name}</div>
        ${sellable
          ? `<button class="btn-sell" onclick="sellCard(${p.inv_id})">Sotish (+${p.value} ${COIN_SVG})</button>`
          : `<div style="font-size:11px;color:var(--gold);font-weight:800;display:flex;align-items:center;justify-content:center;gap:4px;">${COIN_SVG} ${p.value}</div>`}
      </div>
    </div>
  `;
}

function go Tab(t) {
  playTone(520, 0.05, "sine", 0.06);
  document.querySelectorAll(".b-tab").forEach(b => b.classList.toggle("active", b.dataset.t === t));
  document.querySelectorAll(".sec").forEach(s => s.classList.remove("active"));
  document.getElementById("" + t).classList.add("active");
  if (t === "top") loadRefTop();
}

function openCase(cid) {
  playTone(620, 0.06, "triangle", 0.07);
  activeCase = STATE.cases.find(x => x.id === cid);
  if (!activeCase) return;
  isSpinning = false;
  document.getElementById("mTitle").textContent = activeCase.title;
  document.getElementById("winOut").innerHTML = "";
  document.getElementById("spinBtn").innerHTML = `Ochish (${COIN_SVG} ${activeCase.price.toLocaleString()})`;
  document.getElementById("spinBtn").disabled = false;

  const strip = document.getElementById("rStrip");
  strip.style.transition = "none";
  strip.style.transform = "translateX(0px)";
  const list = [];
  for (let i = 0; i < 36; i++) list.push(activeCase.cards[i % activeCase.cards.length]);
  strip.innerHTML = list.map(p => `
    <div class="r-cell ${rarClass(p.rarity)}">
      ${imgTag(p.img)}
      <div style="font-size:10px;font-weight:800;">${p.ovr} ${p.pos}</div>
      <div style="font-size:9px;font-weight:700;">${p.name.split('(')[0]}</div>
    </div>
  `).join("");

  document.getElementById("mCards").innerHTML = activeCase.cards.map(p => cardHTML(p, false)).join("");
  document.getElementById("caseModal").classList.add("open");
}

function closeModal() {
  if (isSpinning) return;
  playTone(380, 0.05);
  document.getElementById("caseModal").classList.remove("open");
}

async function spinCase() {
  if (!activeCase || isSpinning) return;
  isSpinning = true;
  const btn = document.getElementById("spinBtn");
  btn.disabled = true;
  document.getElementById("winOut").innerHTML = "";

  try {
    const res = await api("/api/open", { user_id: user.id, case_id: activeCase.id });
    if (res.error) {
      alert(res.error);
      btn.disabled = false;
      isSpinning = false;
      return;
    }

    const won = res.player;
    const strip = document.getElementById("rStrip");
    strip.style.transition = "none";
    strip.style.transform = "translate3d(0,0,0)";
    const winIdx = 22;
    const list = [];
    for (let i = 0; i < 28; i++) {
      list.push(i === winIdx ? won : activeCase.cards[Math.floor(Math.random() * activeCase.cards.length)]);
    }
    strip.innerHTML = list.map(p => `
      <div class="r-cell ${rarClass(p.rarity)}">
        ${imgTag(p.img)}
        <div style="font-size:10px;font-weight:800;">${p.ovr} ${p.pos}</div>
        <div style="font-size:9px;font-weight:700;">${p.name.split('(')[0]}</div>
      </div>
    `).join("");

    let tick = 0;
    const tickTimer = setInterval(() => {
      tick++;
      playTone(350 + (tick % 4) * 70, 0.03, "square", 0.03);
      if (tick > 22) clearInterval(tickTimer);
    }, 140);

    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        strip.style.transition = "transform 3.2s cubic-bezier(0.12, 0.85, 0.22, 1)";
        strip.style.transform = `translate3d(-${winIdx * 108 + 50}px, 0, 0)`;
      });
    });

    setTimeout(async () => {
      clearInterval(tickTimer);
      playWinSound();
      document.getElementById("winOut").innerHTML = `
        <div style="padding:11px;border-radius:14px;background:#161b28;border:1px solid ${won.color}">
          <div style="font-size:11px;color:var(--muted);">Tabriklaymiz! Sizga tushdi:</div>
          <div style="font-size:15px;font-weight:800;color:${won.color};margin-top:2px;">${won.name} (${won.ovr}) — +${won.value} Token</div>
        </div>
      `;
      const walkoutEl = document.querySelector("#winOut > div");
triggerWalkoutEffect(won.rarity, walkoutEl);
      btn.disabled = false;
      isSpinning = false;
      await syncState();setTimeout(() => {
  const sp = document.getElementById("splashScreen");
  if (sp) sp.classList.add("hide");
}, 2500);
    }, 3300);
  } catch (e) {
    alert("Xatolik: " + e.message);
    btn.disabled = false;
    isSpinning = false;
  }
}

async function sellCard(id) {
  playTone(700, 0.07, "triangle", 0.08);
  const res = await api("/api/sell", { user_id: user.id, inv_id: id });
  if (res.error) return alert(res.error);
  await syncState();
}

async function claimDaily() {
  const res = await api("/api/daily", { user_id: user.id });
  if (!res.error) playWinSound();
  alert(res.message || res.error);
  await syncState();
}

function copyRef() {
  const inp = document.getElementById("refLinkInp");
  inp.select();
  navigator.clipboard?.writeText(inp.value);
  playTone(650, 0.06);
  alert("Referal havola nusxalandi!");
}

function shareRef() {
  const link = document.getElementById("refLinkInp").value;
  const text = encodeURIComponent("PackRush — eFootball Arena! Afsonaviy kartalar va keyslar oching:");
  const url = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${text}`;
  if (tg) tg.openTelegramLink(url);
  else window.open(url, "_blank");
}

function openSponsor(ch) {
  const clean = ch.replace("@", "");
  const url = `https://t.me/${clean}`;
  if (tg) tg.openTelegramLink(url);
  else window.open(url, "_blank");
}

async function checkSponsor(ch) {
  const res = await api("/api/sponsor_check", { user_id: user.id, channel: ch });
  if (!res.error) playWinSound();
  alert(res.message || res.error);
  await syncState();
}

async function applyPromo() {
  const code = document.getElementById("promoInp").value.trim();
  if (!code) return;
  const res = await api("/api/promo", { user_id: user.id, code });
  if (!res.error) playWinSound();
  alert(res.message || res.error);
  await syncState();
}

async function startBattle() {
  const cid = document.getElementById("battleSelect").value;
  const res = await api("/api/battle", { user_id: user.id, case_id: cid });
  if (res.error) return alert(res.error);
  if (res.won) playWinSound();
  else playTone(220, 0.2, "sawtooth", 0.08);
  document.getElementById("battleOut").innerHTML = `
    <div style="padding:13px;border-radius:14px;background:#0b0d14;border:1px solid var(--border)">
      <div><b>Siz:</b> ${res.user_player.name} (${res.user_player.value} Token)</div>
      <div style="margin-top:3px;"><b>Bot:</b> ${res.bot_player.name} (${res.bot_player.value} Token)</div>
      <div style="margin-top:9px;font-weight:800;color:${res.won ? '#22c55e' : '#ef4444'}">
        ${res.won ? 'GʻALABA! Ikkala karta ham sizniki!' : 'Yutqazdingiz!'}
      </div>
    </div>
  `;
  await syncState();
}

async function buyStars(pid) {
  const res = await api("/api/invoice", { user_id: user.id, package_id: pid });
  if (res.invoice_link && tg) tg.openInvoice(res.invoice_link, () => syncState());
  else alert(res.error || "Telegram ichidan oching");
}

function buyCard(pid) {
  const url = `https://t.me/${STATE.bot_username}?start=pay_${pid}`;
  if (tg) { tg.openTelegramLink(url); tg.close(); }
  else window.open(url, "_blank");
}

async function exchangeCoin(pkgId) {
  const efId = document.getElementById("efIdInp").value.trim();
  if (!efId || efId.length < 6) {
    return alert("Avval eFootball User ID raqamingizni kiriting!");
  }
  const res = await api("/api/exchange-coins", {
    user_id: user.id,
    package_id: pkgId,
    efootball_id: efId
  });
  if (res.ok) {
    playWinSound();
    alert(res.message);
    await syncState();
  } else {
    alert(res.error || "Xatolik yuz berdi");
  }
}

syncState();
setInterval(syncState, 8000);
async function loadRefTop() {
  const box = document.getElementById("refTopList");
  if (!box) return;
  box.innerHTML = `<div style="font-size:12px;color:var(--muted);">Yuklanmoqda...</div>`;
  try {
    const res = await fetch("/api/ref_top");
    const data = await res.json();
    const list = data.top || [];
    if (!list.length) {
      box.innerHTML = `<div style="font-size:12px;color:var(--muted);">Hozircha referal qilganlar yo'q.</div>`;
      return;
    }
    const medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"];
    box.innerHTML = list.map((u, i) => {
      const label = u.username ? `@${u.username}` : u.first_name;
      return `<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 12px;margin-bottom:8px;border-radius:12px;background:#0b0d13;border:1px solid var(--border);">
        <b style="font-size:13px;">${medals[i] || (i+1)+'.'} ${label}</b>
        <span style="color:var(--gold);font-weight:800;font-size:12.5px;">${u.ref_count} ref</span>
      </div>`;
    }).join("");
  } catch (e) {
    box.innerHTML = `<div style="font-size:12px;color:#f87171;">Yuklashda xato.</div>`;
  }
}
function getRefEndTime() {
  const now = new Date();
  const end = new Date(now);
  const daysToSunday = (7 - now.getDay()) % 7;
  end.setDate(now.getDate() + (daysToSunday === 0 ? 7 : daysToSunday));
  end.setHours(23, 59, 59, 0);
  return end.getTime();
}

const REF_END_MS = getRefEndTime();

function updateRefTimer() {
  const el = document.getElementById("refTopTimer");
  if (!el) return;
  const diff = REF_END_MS - Date.now();
  if (diff <= 0) {
    el.innerHTML = `🏁 <b style="color:var(--gold);">Turnir yakunlandi!</b>`;
    return;
  }
  const d = Math.floor(diff / 86400000);
  const h = Math.floor((diff % 86400000) / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  const s = Math.floor((diff % 60000) / 1000);
  el.innerHTML = `⏳ Tugashiga: <b style="color:var(--gold);">${d} kun ${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}</b>`;
}
setInterval(updateRefTimer, 1000);
updateRefTimer();
const I18N = {
  uz: {
    daily_title: "Kunlik bepul bonus!",
    nav_cases: "Keyslar",
    nav_battle: "Battle",
    nav_bonus: "Bonus",
    nav_coins: "Coins",
    nav_team: "Jamoam",
    nav_cards: "Kartalar",
    nav_top: "Top-5",
    battle_title: "Keys Battle (1v1)",
    battle_btn: "Jangni boshlash",
    streak_title: "7 kunlik seriya (Daily Streak)",
    daily_btn: "Kunlik bonusni olish",
    ref_title: "Doʻstlarni taklif qilish (+500 Token)",
    copy_btn: "Nusxalash",
    share_btn: "Ulashish",
    promo_title: "Promokod",
    promo_ph: "Promokodni kiriting...",
    promo_btn: "Faollashtirish",
    sell_btn: "Sotish",
    open_btn: "Ochish",
    close_btn: "Yopish",
    loading: "Yuklanmoqda...",
    empty_inv: "Hozircha kartalar yoʻq",
    coins_title: "eFootball Coins",
    top_title: "Top-5 Referal Reyting",
    battle_desc: 'Bot bilan bir xil keys oching! Kimning o‘yinchisi qimmatroq chiqsa, <b>ikkala o‘yinchini ham</b> o‘zi oladi!',
  },
  ru: {
    daily_title: "Ежедневный бонус!",
    nav_cases: "Кейсы",
    nav_battle: "Баттл",
    nav_bonus: "Бонус",
    nav_coins: "Монеты",
    nav_team: "Команда",
    nav_cards: "Карты",
    nav_top: "Топ-5",
    battle_title: "Баттл кейсов (1v1)",
    battle_btn: "Начать бой",
    streak_title: "Серия 7 дней (Daily Streak)",
    daily_btn: "Забрать бонус",
    ref_title: "Пригласить друзей (+500 Токенов)",
    copy_btn: "Копировать",
    share_btn: "Поделиться",
    promo_title: "Промокод",
    promo_ph: "Введите промокод...",
    promo_btn: "Активировать",
    sell_btn: "Продать",
    open_btn: "Открыть",
    close_btn: "Закрыть",
    loading: "Загрузка...",
    empty_inv: "Пока нет карт",
    coins_title: "Монеты eFootball",
    top_title: "Топ-5 Рефералов",
    battle_desc: 'Откройте один и тот же кейс с ботом! У кого игрок дороже, тот забирает <b>обоих игроков</b>!',
  },
  en: {
    daily_title: "Daily free bonus!",
    nav_cases: "Cases",
    nav_battle: "Battle",
    nav_bonus: "Bonus",
    nav_coins: "Coins",
    nav_team: "My Team",
    nav_cards: "Cards",
    nav_top: "Top-5",
    battle_title: "Case Battle (1v1)",
    battle_btn: "Start Battle",
    streak_title: "7-Day Streak (Daily Streak)",
    daily_btn: "Claim Daily Bonus",
    ref_title: "Invite Friends (+500 Tokens)",
    copy_btn: "Copy",
    share_btn: "Share",
    promo_title: "Promo Code",
    promo_ph: "Enter promo code...",
    promo_btn: "Apply",
    sell_btn: "Sell",
    open_btn: "Open",
    close_btn: "Close",
    loading: "Loading...",
    empty_inv: "No cards yet",
    coins_title: "eFootball Coins",
    top_title: "Top-5 Referral Ranking",
    battle_desc: 'Open the same case as the bot! Whoever gets the more expensive player keeps <b>both players</b>!',
  },
};

function getCurrentLang() {
  const saved = localStorage.getItem("packrush_lang");
  return ["uz", "ru", "en"].includes(saved) ? saved : "uz";
}

function buildTextMap(dict) {
  const pairs = [
    ["Kunlik bepul bonus!", "Ежедневный бонус!", "Daily free bonus!", dict.daily_title],
    ["Keyslar", "Кейсы", "Cases", dict.nav_cases],
    ["Battle", "Баттл", "Battle", dict.nav_battle],
    ["Bonus", "Бонус", "Bonus", dict.nav_bonus],
    ["Coins", "Монеты", "Coins", dict.nav_coins],
    ["Jamoam", "Команда", "My Team", dict.nav_team],
    ["Kartalar", "Карты", "Cards", dict.nav_cards],
    ["Top-5", "Топ-5", "Top-5", dict.nav_top],
    ["Keys Battle (1v1)", "Баттл кейсов (1v1)", "Case Battle (1v1)", dict.battle_title],
    ["Jangni boshlash", "Начать бой", "Start Battle", dict.battle_btn],
    ["7 kunlik seriya (Daily Streak)", "Серия 7 дней (Daily Streak)", "7-Day Streak (Daily Streak)", dict.streak_title],
    ["Kunlik bonusni olish", "Забрать бонус", "Claim Daily Bonus", dict.daily_btn],
    ["Doʻstlarni taklif qilish (+500 Token)", "Пригласить друзей (+500 Токенов)", "Invite Friends (+500 Tokens)", dict.ref_title],
    ["Nusxalash", "Копировать", "Copy", dict.copy_btn],
    ["Ulashish", "Поделиться", "Share", dict.share_btn],
    ["Promokod", "Промокод", "Promo Code", dict.promo_title],
    ["Faollashtirish", "Активировать", "Apply", dict.promo_btn],
    ["Sotish", "Продать", "Sell", dict.sell_btn],
    ["Ochish", "Открыть", "Open", dict.open_btn],
    ["Yopish", "Закрыть", "Close", dict.close_btn],
    ["Yuklanmoqda...", "Загрузка...", "Loading...", dict.loading],
    ["Hozircha kartalar yoʻq", "Пока нет карт", "No cards yet", dict.empty_inv],
    ["eFootball Coins", "Монеты eFootball", "eFootball Coins", dict.coins_title],
    ["Top-5 Referal Reyting", "Топ-5 Рефералов", "Top-5 Referral Ranking", dict.top_title],
  ];
  const map = {};
  for (const [uz, ru, en, target] of pairs) {
    map[uz] = target;
    map[ru] = target;
    map[en] = target;
  }
  return map;
}

function applyLang(lang) {
  const dict = I18N[lang] || I18N.uz;
  document.documentElement.lang = lang;
  const textMap = buildTextMap(dict);

  // 1) Oddiy (ichida tag bo'lmagan) elementlar
  document.querySelectorAll("div, span, button, p, h1, h2, h3, label").forEach((el) => {
    if (el.children.length === 0) {
      const t = el.textContent.trim();
      if (textMap[t]) el.textContent = textMap[t];
    }
  });

  // 2) Battle tavsifi (ichida <b> bor)
  const battleP = document.querySelector("#battle .panel p");
  if (battleP) battleP.innerHTML = dict.battle_desc;

  // 3) Referal matni (ichida <b id="refCnt"> bor)
  const refCntEl = document.getElementById("refCnt");
  if (refCntEl && refCntEl.parentElement) {
    const cnt = refCntEl.textContent.trim() || "0";
    if (lang === "ru") {
      refCntEl.parentElement.innerHTML = `За каждого приглашённого друга получите <b>+100 Токенов</b>! Приглашено: <b id="refCnt">${cnt}</b>`;
    } else if (lang === "en") {
      refCntEl.parentElement.innerHTML = `Get <b>+100 Tokens</b> for each invited friend! Invites: <b id="refCnt">${cnt}</b>`;
    } else {
      refCntEl.parentElement.innerHTML = `Har bir taklif qilingan doʻst uchun <b>+100 Token</b> oling! Takliflar soni: <b id="refCnt">${cnt}</b>`;
    }
  }

  // 4) Input placeholder
  const promoInp = document.getElementById("promoInp");
  if (promoInp) promoInp.placeholder = dict.promo_ph;

  // 5) Kunlik banner qatori
  const bannerSub = document.getElementById("bannerSub");
  if (bannerSub) {
    const m = bannerSub.textContent.match(/\d+/g);
    if (m && m.length >= 2) {
      if (lang === "ru") bannerSub.textContent = `Награда ${m[0]}-го дня: +${m[1]} Токенов`;
      else if (lang === "en") bannerSub.textContent = `Day ${m[0]} reward: +${m[1]} Tokens`;
      else bannerSub.textContent = `${m[0]}-kun mukofoti: +${m[1]} Token`;
    }
  }

  // 6) Tugma aktiv holati
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
  });
}

function setLang(lang) {
  if (!["uz", "ru", "en"].includes(lang)) lang = "uz";
  localStorage.setItem("packrush_lang", lang);
  applyLang(lang);
}

window.setLang = setLang;
document.addEventListener("DOMContentLoaded", () => {
  applyLang(getCurrentLang());
});
</script>
</body>
</html>"""

class WithdrawRequest(BaseModel):
    user_id: int
    package_id: str
    efootball_id: str


@app.get("/api/coin-packages")
async def get_coin_packages():
    return {"packages": COIN_PACKAGES}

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
            ORDER BY ref_count DESC, user_id ASC
            LIMIT 5
        """)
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
async def exchange_coins(req: WithdrawRequest):
    pkg = next((p for p in COIN_PACKAGES if p["id"] == req.package_id), None)
    if not pkg:
        return {"ok": False, "error": "Noto‘g‘ri paket tanlandi"}

    if not db_pool:
        return {"ok": False, "error": "Baza ulanmagan"}

    async with db_pool.acquire() as conn:
        user = await conn.fetchrow("SELECT tokens, created_at FROM users WHERE user_id = $1", req.user_id)
        if not user:
            return {"ok": False, "error": "Foydalanuvchi topilmadi"}

        created_at = user["created_at"] or datetime.now(timezone.utc)
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        days_passed = (datetime.now(timezone.utc) - created_at).days

        if days_passed < 7:
            left_days = 7 - days_passed
            return {
                "ok": False,
                "error": f"Coin chiqarish uchun botga kirganingizga 7 kun to‘lishi kerak. Yana {left_days} kun qoldi!"
            }

        recent = await conn.fetchrow(
            "SELECT id FROM coin_withdrawals WHERE user_id = $1 AND created_at > NOW() - INTERVAL '7 days'",
            req.user_id
        )
        if recent:
            return {"ok": False, "error": "Haftasiga faqat 1 marta coin chiqarish mumkin!"}

        if (user["tokens"] or 0) < pkg["tokens_required"]:
            return {"ok": False, "error": "Token yetarli emas!"}

        await conn.execute(
            "UPDATE users SET tokens = tokens - $1 WHERE user_id = $2",
            pkg["tokens_required"], req.user_id
        )
        await conn.execute(
            """INSERT INTO coin_withdrawals (user_id, package_id, coins, tokens_spent, efootball_id)
               VALUES ($1, $2, $3, $4, $5)""",
            req.user_id, pkg["id"], pkg["coins"], pkg["tokens_required"], req.efootball_id
        )

    if ADMIN_ID:
        text = (
            f"🟡 <b>Yangi Coin Almashtirish Arizasi!</b>\n\n"
            f"👤 User ID: <code>{req.user_id}</code>\n"
            f"🎮 eFootball ID: <code>{req.efootball_id}</code>\n"
            f"🪙 Miqdor: <b>{pkg['coins']} Coins</b>\n"
            f"💎 Yechilgan token: <b>{pkg['tokens_required']}</b>\n"
            f"📅 Botdagi staji: <b>{days_passed} kun</b>"
        )
        await bot.send_message(ADMIN_ID, text, parse_mode="HTML")

    return {"ok": True, "message": "Arizangiz qabul qilindi! 24 soat ichida eFootball hisobingizga tushiriladi."}
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
