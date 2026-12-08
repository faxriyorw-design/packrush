import asyncio
import json
import os
import random
import time
from contextlib import asynccontextmanager

import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://packrush.onrender.com/app")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db_pool: asyncpg.Pool | None = None

ALL_PLAYERS = [
    {"id": "p1", "name": "L. Messi (2015 Big Time)", "ovr": 106, "pos": "RWF", "rarity": "Big Time", "value": 4200, "color": "#facc15"},
    {"id": "p2", "name": "C. Ronaldo (2017 Show Time)", "ovr": 105, "pos": "CF", "rarity": "Big Time", "value": 3900, "color": "#facc15"},
    {"id": "p3", "name": "Pelé (1970 King)", "ovr": 106, "pos": "SS", "rarity": "Big Time", "value": 4500, "color": "#facc15"},
    {"id": "p4", "name": "D. Maradona (1986)", "ovr": 105, "pos": "AMF", "rarity": "Big Time", "value": 4000, "color": "#facc15"},
    {"id": "p5", "name": "Z. Zidane (1998 WC)", "ovr": 104, "pos": "AMF", "rarity": "Epic", "value": 2800, "color": "#ec4899"},
    {"id": "p6", "name": "Ronaldinho (2005)", "ovr": 104, "pos": "LWF", "rarity": "Epic", "value": 2700, "color": "#ec4899"},
    {"id": "p7", "name": "Ronaldo Nazário (2002)", "ovr": 105, "pos": "CF", "rarity": "Big Time", "value": 3800, "color": "#facc15"},
    {"id": "p8", "name": "J. Cruyff (1974)", "ovr": 104, "pos": "SS", "rarity": "Epic", "value": 2600, "color": "#ec4899"},
    {"id": "p9", "name": "P. Maldini (1994)", "ovr": 103, "pos": "CB", "rarity": "Epic", "value": 2200, "color": "#ec4899"},
    {"id": "p10", "name": "D. Beckham (1999 UCL)", "ovr": 102, "pos": "RMF", "rarity": "Epic", "value": 1900, "color": "#ec4899"},
    {"id": "p11", "name": "Neymar Jr (Santos 2011)", "ovr": 103, "pos": "LWF", "rarity": "Epic", "value": 2300, "color": "#ec4899"},
    {"id": "p12", "name": "Lamine Yamal", "ovr": 102, "pos": "RWF", "rarity": "Epic", "value": 1800, "color": "#ec4899"},
    {"id": "p13", "name": "K. Mbappé", "ovr": 102, "pos": "CF", "rarity": "Highlight", "value": 1400, "color": "#38bdf8"},
    {"id": "p14", "name": "E. Haaland", "ovr": 101, "pos": "CF", "rarity": "Highlight", "value": 1250, "color": "#38bdf8"},
    {"id": "p15", "name": "J. Bellingham", "ovr": 101, "pos": "AMF", "rarity": "Highlight", "value": 1200, "color": "#38bdf8"},
    {"id": "p16", "name": "Vinícius Jr", "ovr": 101, "pos": "LWF", "rarity": "Highlight", "value": 1150, "color": "#38bdf8"},
    {"id": "p17", "name": "Endrick", "ovr": 99, "pos": "CF", "rarity": "Trending", "value": 650, "color": "#10b981"},
    {"id": "p18", "name": "Arda Güler", "ovr": 98, "pos": "AMF", "rarity": "Trending", "value": 520, "color": "#10b981"},
    {"id": "p19", "name": "A. Husanov", "ovr": 97, "pos": "CB", "rarity": "Trending", "value": 480, "color": "#10b981"},
    {"id": "p20", "name": "A. Fayzullayev", "ovr": 97, "pos": "AMF", "rarity": "Trending", "value": 450, "color": "#10b981"},
    {"id": "p21", "name": "E. Shomurodov", "ovr": 96, "pos": "CF", "rarity": "Trending", "value": 360, "color": "#10b981"},
    {"id": "p22", "name": "Gavi", "ovr": 96, "pos": "CMF", "rarity": "Trending", "value": 320, "color": "#10b981"},
    {"id": "p23", "name": "Kobbie Mainoo", "ovr": 95, "pos": "CMF", "rarity": "Base", "value": 180, "color": "#94a3b8"},
    {"id": "p24", "name": "B. Saka", "ovr": 98, "pos": "RWF",
