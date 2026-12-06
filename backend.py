import asyncio
import os
import random
from contextlib import asynccontextmanager

import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://packrush.onrender.com/app")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db_pool: asyncpg.Pool | None = None

PACKS = {
    "legend": {
        "name": "Epic: Worldwide Legends",
        "price": 500,
        "badge": "BOOSTER • EPIC",
        "cards": [
            {"name": "L. Messi", "tag": "Big Time • 2015", "rating": 106, "rarity": "Epic", "pos": "RWF", "weight": 8},
            {"name": "C. Ronaldo", "tag": "Show Time", "rating": 105, "rarity": "Epic", "pos": "CF", "weight": 10},
            {"name": "Neymar Jr", "tag": "Santos FC", "rating": 103, "rarity": "Legendary", "pos": "LWF", "weight": 22},
            {"name": "K. Mbappé", "tag": "POTW", "rating": 101, "rarity": "Featured", "pos": "CF", "weight": 30},
            {"name": "J. Bellingham", "tag": "Highlight", "rating": 100, "rarity": "Featured", "pos": "AMF", "weight": 30},
        ],
    },
    "young_stars": {
        "name": "Young Stars & Wonderkids",
        "price": 250,
        "badge": "RISING STARS",
        "cards": [
            {"name": "Lamine Yamal", "tag": "Epic Booster", "rating": 102, "rarity": "Epic", "pos": "RWF", "weight": 12},
            {"name": "Endrick", "tag": "Legendary", "rating": 99, "rarity": "Legendary", "pos": "CF", "weight": 20},
            {"name": "Arda Güler", "tag": "Highlight", "rating": 98, "rarity": "Featured", "pos": "AMF", "weight": 28},
            {"name": "Kobbie Mainoo", "tag": "Trending", "rating": 96, "rarity": "Standard", "pos": "CMF", "weight": 40},
        ],
    },
}

MINI_APP_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>PackRush — eFootball Edition</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Rajdhani:wght@600;700;800&family=Inter:wght@500;600;700;800&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-deep: #04091a;
      --ef-blue: #0047ff;
      --ef-cyan: #00e5ff;
      --ef-yellow: #ffe600;
      --ef-pink: #ff2a85;
      --glass: rgba(13, 25, 58, 0.72);
      --glass-border: rgba(0, 229, 255, 0.18);
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      -webkit-tap-highlight-color: transparent;
      user-select: none;
    }

    body {
      font-family: 'Inter', sans-serif;
      background:
        radial-gradient(circle at 50% -15%, rgba(0, 102, 255, 0.45), transparent 55%),
        radial-gradient(circle at 90% 85%, rgba(255, 230, 0, 0.12), transparent 45%),
        linear-gradient(180deg, #071130 0%, #030714 100%);
      color: #ffffff;
      min-height: 100vh;
      padding-bottom: 84px;
      overflow-x: hidden;
    }

    /* Stadion chiziqlari fon naqshi */
    body::before {
      content: "";
      position: fixed;
      inset: 0;
      background-image:
        linear-gradient(rgba(0, 229, 255, 0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 229, 255, 0.04) 1px, transparent 1px);
      background-size: 36px 36px;
      pointer-events: none;
      z-index: 0;
    }

    /* Jonli yutuqlar lentasi */
    .live-ticker {
      position: relative;
      z-index: 2;
      background: rgba(5, 12, 34, 0.9);
      border-bottom: 1px solid rgba(0, 229, 255, 0.16);
      padding: 8px 0;
      overflow: hidden;
      display: flex;
      align-items: center;
    }
    .live-dot {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 0 12px;
      font-family: 'Rajdhani', sans-serif;
      font-weight: 800;
      font-size: 12px;
      color: var(--ef-cyan);
      background: rgba(5, 12
