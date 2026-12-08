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

IMG_BASE = "https://raw.githubusercontent.com/faxriyorw-design/packrush/main/assets"
ALL_PLAYERS = [
    {"id": "p1", "name": "L. Messi (2015 Big Time)", "ovr": 106, "pos": "RWF", "rarity": "Big Time", "value": 4200, "color": "#facc15", "img": f"{IMG_BASE}/p1.jpg"},
    {"id": "p2", "name": "C. Ronaldo (2017 Show Time)", "ovr": 105, "pos": "CF", "rarity": "Big Time", "value": 3900, "color": "#facc15", "img": f"{IMG_BASE}/p2.jpg"},
    {"id": "p3", "name": "Pelé (1970 King)", "ovr": 106, "pos": "SS", "rarity": "Big Time", "value": 4500, "color": "#facc15", "img": f"{IMG_BASE}/p3.jpg"},
    {"id": "p4", "name": "D. Maradona (1986)", "ovr": 105, "pos": "AMF", "rarity": "Big Time", "value": 4000, "color": "#facc15", "img": f"{IMG_BASE}/p4.jpg"},
    {"id": "p5", "name": "Z. Zidane (1998 WC)", "ovr": 104, "pos": "AMF", "rarity": "Epic", "value": 2800, "color": "#ec4899", "img": f"{IMG_BASE}/p5.jpg"},
    {"id": "p6", "name": "Ronaldinho (2005)", "ovr": 104, "pos": "LWF", "rarity": "Epic", "value": 2700, "color": "#ec4899", "img": f"{IMG_BASE}/p6.jpg"},
    {"id": "p7", "name": "Ronaldo Nazário (2002)", "ovr": 105, "pos": "CF", "rarity": "Big Time", "value": 3800, "color": "#facc15", "img": f"{IMG_BASE}/p7.jpg"},
    {"id": "p8", "name": "J. Cruyff (1974)", "ovr": 104, "pos": "SS", "rarity": "Epic", "value": 2600, "color": "#ec4899", "img": f"{IMG_BASE}/p8.jpg"},
    {"id": "p9", "name": "P. Maldini (1994)", "ovr": 103, "pos": "CB", "rarity": "Epic", "value": 2200, "color": "#ec4899", "img": f"{IMG_BASE}/p9.jpg"},
    {"id": "p10", "name": "D. Beckham (1999 UCL)", "ovr": 102, "pos": "RMF", "rarity": "Epic", "value": 1900, "color": "#ec4899", "img": f"{IMG_BASE}/p10.jpg"},
    {"id": "p11", "name": "Neymar Jr (Santos 2011)", "ovr": 103, "pos": "LWF", "rarity": "Epic", "value": 2300, "color": "#ec4899", "img": f"{IMG_BASE}/p11.jpg"},
    {"id": "p12", "name": "Lamine Yamal", "ovr": 102, "pos": "RWF", "rarity": "Epic", "value": 1800, "color": "#ec4899", "img": f"{IMG_BASE}/p12.jpg"},
    {"id": "p13", "name": "K. Mbappé", "ovr": 102, "pos": "CF", "rarity": "Highlight", "value": 1400, "color": "#38bdf8", "img": f"{IMG_BASE}/p13.jpg"},
    {"id": "p14", "name": "E. Haaland", "ovr": 101, "pos": "CF", "rarity": "Highlight", "value": 1250, "color": "#38bdf8", "img": f"{IMG_BASE}/p14.jpg"},
    {"id": "p15", "name": "J. Bellingham", "ovr": 101, "pos": "AMF", "rarity": "Highlight", "value": 1200, "color": "#38bdf8", "img": f"{IMG_BASE}/p15.jpg"},
    {"id": "p16", "name": "Vinícius Jr", "ovr": 101, "pos": "LWF", "rarity": "Highlight", "value": 1150, "color": "#38bdf8", "img": f"{IMG_BASE}/p16.jpg"},
    {"id": "p17", "name": "Endrick", "ovr": 99, "pos": "CF", "rarity": "Trending", "value": 650, "color": "#10b981", "img": f"{IMG_BASE}/p17.jpg"},
    {"id": "p18", "name": "Arda Güler", "ovr": 98, "pos": "AMF", "rarity": "Trending", "value": 520, "color": "#10b981", "img": f"{IMG_BASE}/p18.jpg"},
    {"id": "p19", "name": "A. Husanov", "ovr": 97, "pos": "CB", "rarity": "Trending", "value": 480, "color": "#10b981", "img": f"{IMG_BASE}/p19.jpg"},
    {"id": "p20", "name": "A. Fayzullayev", "ovr": 97, "pos": "AMF", "rarity": "Trending", "value": 450, "color": "#10b981", "img": f"{IMG_BASE}/p20.jpg"},
    {"id": "p21", "name": "E. Shomurodov", "ovr": 96, "pos": "CF", "rarity": "Trending", "value": 360, "color": "#10b981", "img": f"{IMG_BASE}/p21.jpg"},
    {"id": "p22", "name": "Gavi", "ovr": 96, "pos": "CMF", "rarity": "Trending", "value": 320, "color": "#10b981", "img": f"{IMG_BASE}/p22.jpg"},
    {"id": "p23", "name": "Kobbie Mainoo", "ovr": 95, "pos": "CMF", "rarity": "Base", "value": 180, "color": "#94a3b8", "img": f"{IMG_BASE}/p23.jpg"},
    {"id": "p24", "name": "B. Saka", "ovr": 98, "pos": "RWF", "rarity": "Highlight", "value": 580, "color": "#38bdf8", "img": f"{IMG_BASE}/p24.jpg"},
    {"id": "p25", "name": "M. Salah", "ovr": 99, "pos": "RWF", "rarity": "Highlight", "value": 720, "color": "#38bdf8", "img": f"{IMG_BASE}/p25.jpg"},
    {"id": "p26", "name": "K. De Bruyne", "ovr": 98, "pos": "AMF", "rarity": "Base", "value": 240, "color": "#94a3b8", "img": f"{IMG_BASE}/p26.jpg"},
    {"id": "p27", "name": "Rodri", "ovr": 99, "pos": "DMF", "rarity": "Highlight", "value": 690, "color": "#38bdf8", "img": f"{IMG_BASE}/p27.jpg"},
    {"id": "p28", "name": "T. Henry (2004)", "ovr": 103, "pos": "CF", "rarity": "Epic", "value": 2400, "color": "#ec4899", "img": f"{IMG_BASE}/p28.jpg"},
    {"id": "p29", "name": "Kaká (2007)", "ovr": 103, "pos": "AMF", "rarity": "Epic", "value": 2350, "color": "#ec4899", "img": f"{IMG_BASE}/p29.jpg"},
    {"id": "p30", "name": "R. Carlos (1998)", "ovr": 102, "pos": "LB", "rarity": "Epic", "value": 1850, "color": "#ec4899", "img": f"{IMG_BASE}/p30.jpg"},
]

PLAYER_MAP = {p["id"]: p for p in ALL_PLAYERS}

RAW_CASES = [
    ("c01", "Starter Kickoff", "Boshlangʻich keys", 100, "🔥", ["p23", "p26", "p22", "p21", "p17"]),
    ("c02", "2000s Talents", "2000-yillar yoshlari", 150, "⚡", ["p23", "p22", "p18", "p17", "p12"]),
    ("c03", "Uzbekistan Stars", "Milliy terma jamoa", 200, "🇺🇿", ["p23", "p21", "p20", "p19", "p15"]),
    ("c04", "Wonderkids Box", "Kelajak yulduzlari", 250, "🌟", ["p23", "p22", "p18", "p17", "p12"]),
    ("c05", "Young Stars", "Hozirgi yosh yulduzlar", 350, "🚀", ["p22", "p18", "p17", "p15", "p12"]),
    ("c06", "Premier League Box", "APL yulduzlari", 450, "🦁", ["p23", "p26", "p24", "p25", "p14"]),
    ("c07", "LaLiga Stars", "Ispaniya chempionati", 550, "🇪🇸", ["p22", "p18", "p16", "p15", "p12"]),
    ("c08", "Serie A Classics", "Italiya futboli", 650, "🇮🇹", ["p26", "p21", "p29", "p9", "p4"]),
    ("c09", "Bundesliga Power", "Nemis mashinasi", 750, "🇩🇪", ["p23", "p26", "p15", "p14", "p8"]),
    ("c10", "Golden Boy Pack", "Golden Boy gʻoliblari", 850, "🏅", ["p22", "p17", "p15", "p12", "p1"]),
    ("c11", "Speedsters Pack", "Eng tezkor hujumchilar", 950, "💨", ["p24", "p25", "p16", "p13", "p7"]),
    ("c12", "Midfield Maestros", "Maydon markazi ustalari", 1100, "🎯", ["p26", "p27", "p15", "p10", "p5"]),
    ("c13", "Wall of Defense", "Eng kuchli himoyachilar", 1250, "🛡️", ["p23", "p19", "p27", "p30", "p9"]),
    ("c14", "POTW Ultimate", "Hafta eng yaxshilari", 1400, "⚡", ["p24", "p25", "p14", "p16", "p13"]),
    ("c15", "1990s Nostalgia", "1990-yillar afsonalari", 1600, "📼", ["p26", "p30", "p10", "p9", "p5"]),
    ("c16", "2000s Galácticos", "2000-yillar yulduzlari", 1850, "✨", ["p10", "p30", "p29", "p28", "p6"]),
    ("c17", "Champions League", "Chempionlar Ligasi", 2100, "🏆", ["p27", "p16", "p13", "p10", "p2"]),
    ("c18", "El Clásico Legends", "Real Madrid vs Barça", 2400, "⚔️", ["p18", "p16", "p15", "p6", "p1"]),
    ("c19", "Copa América Kings", "Janubiy Amerika qirollari", 2700, "🌎", ["p30", "p29", "p11", "p4", "p1"]),
    ("c20", "Euro Champions", "Yevropa chempionlari", 3000, "🇪🇺", ["p27", "p12", "p13", "p5", "p2"]),
    ("c21", "Samba Brazil", "Braziliya sehrgarlari", 3400, "🇧🇷", ["p16", "p30", "p29", "p11", "p6"]),
    ("c22", "Argentina Tango", "Argentina afsonalari", 3800, "🇦🇷", ["p26", "p14", "p11", "p4", "p1"]),
    ("c23", "France Les Bleus", "Fransiya oltin avlodi", 4300, "🇫🇷", ["p22", "p13", "p28", "p5", "p8"]),
    ("c24", "1980s Golden Era", "1980-yillar klassikasi", 4900, "👑", ["p9", "p8", "p5", "p4", "p3"]),
    ("c25", "1970s Total Football", "1970-yillar futboli", 5500, "🏛️", ["p9", "p8", "p4", "p3", "p7"]),
    ("c26", "World Cup Winners", "Jahon chempionlari", 6200, "🌍", ["p13", "p7", "p5", "p4", "p1"]),
    ("c27", "Ballon d'Or Pack", "Oltin toʻp sohiblari", 7000, "⚽", ["p27", "p29", "p6", "p2", "p1"]),
    ("c28", "Iconic Moment", "Tarixiy lahzalar", 8200, "💎", ["p10", "p28", "p11", "p7", "p2"]),
    ("c29", "Legend Pack", "Buyuk afsonalar", 9500, "🔥", ["p9", "p8", "p6", "p5", "p3"]),
    ("c30", "Show Time Strikers", "Super toʻpurarlar", 11000, "💥", ["p14", "p13", "p28", "p7", "p2"]),
    ("c31", "Big Time 2015", "MSN & BBC davri", 13000, "👑", ["p11", "p6", "p7", "p2", "p1"]),
    ("c32", "GOAT Ultimate Box", "Tarixdagi eng buyuklar", 15000, "🐐", ["p5", "p4", "p3", "p2", "p1"]),
]

CASES = {}
WEIGHT_TEMPLATE = [46, 26, 16, 8, 4]
for cid, title, sub, price, emoji, pids in RAW_CASES:
    cards = []
    for idx, pid in enumerate(pids):
        p = PLAYER_MAP[pid].copy()
        p["weight"] = WEIGHT_TEMPLATE[idx]
        cards.append(p)
    CASES[cid] = {"id": cid, "title": title, "sub": sub, "price": price, "emoji": emoji, "cards": cards}

TOKEN_PACKAGES = [
    {"id": "t1", "tokens": 500, "price_uzs": "9 000 soʻm", "stars": 45, "tag": "START"},
    {"id": "t2", "tokens": 1500, "price_uzs": "24 000 soʻm", "stars": 120, "tag": "+15% BONUS"},
    {"id": "t3", "tokens": 5000, "price_uzs": "69 000 soʻm", "stars": 350, "tag": "🔥 XIT"},
    {"id": "t4", "tokens": 15000, "price_uzs": "179 000 soʻm", "stars": 900, "tag": "VIP PACK"},
]


async def init_db():
    global db_pool
    if not DATABASE_URL:
        return
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=20)
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT 'Manager',
                lang TEXT DEFAULT 'uz',
                tokens INT DEFAULT 1000,
                referred_by BIGINT DEFAULT NULL,
                ref_count INT DEFAULT 0,
                last_daily BIGINT DEFAULT 0,
                bio_claimed BOOLEAN DEFAULT FALSE,
                sub_claimed BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT NOW()
            );
            ALTER TABLE users ADD COLUMN IF NOT EXISTS lang TEXT DEFAULT 'uz';
            ALTER TABLE users ADD COLUMN IF NOT EXISTS tokens INT DEFAULT 1000;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS referred_by BIGINT DEFAULT NULL;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS ref_count INT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS last_daily BIGINT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS bio_claimed BOOLEAN DEFAULT FALSE;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS sub_claimed BOOLEAN DEFAULT FALSE;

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
        "lang": "uz",
        "tokens": 1000,
        "ref_count": 0,
        "bio_claimed": False,
        "sub_claimed": False,
        "last_daily": 0,
    }
    if not db_pool:
        return default_user
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)
        if not row:
            valid_ref = ref_id if (ref_id and ref_id != user_id) else None
            row = await conn.fetchrow(
                """
                INSERT INTO users (user_id, username, first_name, tokens, referred_by)
                VALUES ($1, $2, $3, 1000, $4)
                RETURNING *
                """,
                user_id,
                username,
                first_name or "Manager",
                valid_ref,
            )
            if valid_ref:
                await conn.execute(
                    "UPDATE users SET tokens = COALESCE(tokens, 1000) + 250, ref_count = COALESCE(ref_count, 0) + 1 WHERE user_id = $1",
                    valid_ref,
                )
        data = dict(row)
        if data.get("tokens") is None:
            data["tokens"] = data.get("coins") or 1000
        if data.get("lang") is None:
            data["lang"] = "uz"
        if data.get("ref_count") is None:
            data["ref_count"] = 0
        return data


BOT_TEXTS = {
    "uz": {
        "welcome": "⚽ <b>PackRush — eFootball</b> ga xush kelibsiz, {name}!\n\n🪙 Balansingiz: <b>{tokens} Token</b>\n🎁 32 ta keys, Keys Battle va afsonaviy kartalar sizni kutmoqda!",
        "open_btn": "⚽ PackRush oʻyinini ochish",
        "menu_play": "⚽ Oʻyinni ochish (Mini App)",
        "menu_profile": "👤 Profilim",
        "menu_ref": "👥 Doʻstlarni taklif qilish",
        "menu_lang": "🌐 Tilni oʻzgartirish (UZ/RU/EN)",
        "lang_set": "✅ Bot tili <b>Oʻzbekcha</b>ga oʻzgartirildi!",
    },
    "ru": {
        "welcome": "⚽ Добро пожаловать в <b>PackRush — eFootball</b>, {name}!\n\n🪙 Ваш баланс: <b>{tokens} Токенов</b>\n🎁 32 кейса, Keys Battle и легендарные карточки ждут вас!",
        "open_btn": "⚽ Открыть PackRush",
        "menu_play": "⚽ Играть (Mini App)",
        "menu_profile": "👤 Мой профиль",
        "menu_ref": "👥 Пригласить друзей",
        "menu_lang": "🌐 Сменить язык (UZ/RU/EN)",
        "lang_set": "✅ Язык бота переключен на <b>Русский</b>!",
    },
    "en": {
        "welcome": "⚽ Welcome to <b>PackRush — eFootball</b>, {name}!\n\n🪙 Your Balance: <b>{tokens} Tokens</b>\n🎁 32 cases, Keys Battle & legendary cards await you!",
        "open_btn": "⚽ Open PackRush",
        "menu_play": "⚽ Play (Mini App)",
        "menu_profile": "👤 My Profile",
        "menu_ref": "👥 Invite Friends",
        "menu_lang": "🌐 Change Language (UZ/RU/EN)",
        "lang_set": "✅ Bot language switched to <b>English</b>!",
    },
}


def get_reply_kb(lang: str):
    t = BOT_TEXTS.get(lang, BOT_TEXTS["uz"])
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t["menu_play"], web_app=WebAppInfo(url=WEBAPP_URL))],
            [KeyboardButton(text=t["menu_profile"]), KeyboardButton(text=t["menu_ref"])],
            [KeyboardButton(text=t["menu_lang"])],
        ],
        resize_keyboard=True,
    )


@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    ref_id = int(command.args) if (command.args and command.args.isdigit()) else None
    user = await get_or_create_user(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "Manager",
        ref_id,
    )
    lang = user.get("lang") or "uz"
    t = BOT_TEXTS.get(lang, BOT_TEXTS["uz"])
    tokens_val = user.get("tokens", 1000)
    inline_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t["open_btn"], web_app=WebAppInfo(url=WEBAPP_URL))]]
    )
    await message.answer(
        t["welcome"].format(name=message.from_user.first_name, tokens=tokens_val),
        parse_mode="HTML",
        reply_markup=inline_kb,
    )
    await message.answer("👇", reply_markup=get_reply_kb(lang))


@dp.message(F.text.in_(["🌐 Tilni oʻzgartirish (UZ/RU/EN)", "🌐 Сменить язык (UZ/RU/EN)", "🌐 Change Language (UZ/RU/EN)"]))
async def choose_lang_msg(message: types.Message):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 Oʻzbekcha", callback_data="setlang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="setlang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="setlang:en"),
            ]
        ]
    )
    await message.answer("🌐 Tilni tanlang / Выберите язык / Choose language:", reply_markup=kb)


@dp.callback_query(F.data.startswith("setlang:"))
async def set_lang_cb(call: CallbackQuery):
    lang = call.data.split(":")[1]
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET lang = $1 WHERE user_id = $2", lang, call.from_user.id)
    t = BOT_TEXTS.get(lang, BOT_TEXTS["uz"])
    await call.message.answer(t["lang_set"], parse_mode="HTML", reply_markup=get_reply_kb(lang))
    await call.answer()


@dp.message(F.text.in_(["👤 Profilim", "👤 Мой профиль", "👤 My Profile"]))
async def bot_profile(message: types.Message):
    user = await get_or_create_user(message.from_user.id)
    await message.answer(
        f"👤 <b>{user.get('first_name', 'Manager')}</b>\n"
        f"🪙 Token: <b>{user.get('tokens', 1000)}</b>\n"
        f"👥 Referallar: <b>{user.get('ref_count', 0)}</b>",
        parse_mode="HTML",
    )


@dp.message(F.text.in_(["👥 Doʻstlarni taklif qilish", "👥 Пригласить друзей", "👥 Invite Friends"]))
async def bot_ref(message: types.Message):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start={message.from_user.id}"
    await message.answer(
        f"👥 Har bir taklif qilingan doʻst uchun <b>+250 Token</b> olasiz!\n\n🔗 Havolangiz:\n<code>{link}</code>",
        parse_mode="HTML",
    )


@dp.message(Command("send"))
async def admin_broadcast(message: types.Message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return
    if not db_pool:
        return
    text_to_send = message.text.replace("/send", "", 1).strip() if message.text else ""
    reply = message.reply_to_message
    if not text_to_send and not reply:
        await message.answer("ℹ️ Ishlatish: <code>/send Xabar matni</code> yoki xabarga reply qilib <code>/send</code> yozing.", parse_mode="HTML")
        return
    async with db_pool.acquire() as conn:
        b_id = await conn.fetchval("INSERT INTO broadcasts DEFAULT VALUES RETURNING id")
        users = await conn.fetch("SELECT user_id FROM users")
    status_msg = await message.answer(f"📤 Xabar {len(users)} ta foydalanuvchiga yuborilmoqda...")
    sent = 0
    records = []
    for u in users:
        uid = u["user_id"]
        try:
            if reply:
                m = await reply.copy_to(uid)
            else:
                m = await bot.send_message(uid, text_to_send, parse_mode="HTML")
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
    await status_msg.edit_text(
        f"✅ Xabar <b>{sent}</b> ta foydalanuvchiga yuborildi!\n🗑 Oʻchirish uchun: <code>/del_last</code>",
        parse_mode="HTML",
    )


@dp.message(Command("del_last"))
async def admin_delete_last_broadcast(message: types.Message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return
    if not db_pool:
        return
    async with db_pool.acquire() as conn:
        last_b = await conn.fetchval("SELECT MAX(id) FROM broadcasts")
        if not last_b:
            await message.answer("❌ Oʻchirish uchun yuborilgan umumiy xabar topilmadi.")
            return
        msgs = await conn.fetch("SELECT chat_id, message_id FROM broadcast_messages WHERE broadcast_id = $1", last_b)
    status_msg = await message.answer(f"🗑 {len(msgs)} ta chatdan xabar oʻchirilmoqda...")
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
    await status_msg.edit_text(f"✅ Oxirgi umumiy xabar <b>{deleted}</b> ta chatdan oʻchirildi!", parse_mode="HTML")


@dp.message(Command("promo"))
async def admin_create_promo(message: types.Message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return
    parts = (message.text or "").split()
    if len(parts) != 4 or not parts[2].isdigit() or not parts[3].isdigit():
        await message.answer("ℹ️ Ishlatish: <code>/promo SKIDKA50 500 100</code>", parse_mode="HTML")
        return
    code = parts[1].upper()
    reward = int(parts[2])
    uses = int(parts[3])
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
    await message.answer(f"✅ Promokod yaratildi: <code>{code}</code> — <b>{reward} Token</b> ({uses} ta odam uchun)", parse_mode="HTML")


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


class BattleReq(BaseModel):
    user_id: int
    case_id: str


class InvoiceReq(BaseModel):
    user_id: int
    package_id: str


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
    if len(LIVE_DROPS) > 25:
        LIVE_DROPS.pop()

def get_online_count() -> int:
    now = time.time()
    expired = [uid for uid, ts in ONLINE_SESSIONS.items() if now - ts > 45]
    for uid in expired:
        del ONLINE_SESSIONS[uid]
    return max(1, len(ONLINE_SESSIONS))

@app.get("/")
async def root():
    return {"status": "ok", "app": "PackRush"}


@app.get("/api/state")
async def api_state(user_id: int, first_name: str = "Manager", username: str = ""):
    ONLINE_SESSIONS[user_id] = time.time()
    u = await get_or_create_user(user_id, username, first_name)
    inv = []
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
                    "img": p_info.get("img", f"{IMG_BASE}/p1.jpg"),
                })
    return {
        "online": get_online_count(),
        "live_drops": LIVE_DROPS,
        "cases": list(CASES.values()),
        "players": ALL_PLAYERS,
        "packages": TOKEN_PACKAGES,
        "me": {
            "user_id": u["user_id"],
            "tokens": u["tokens"],
            "ref_count": u["ref_count"],
            "inventory": inv,
        },
    }


@app.post("/api/open")
async def api_open(req: OpenReq):
    case_obj = CASES.get(req.case_id)
    if not case_obj:
        return {"error": "Keys topilmadi"}
    u = await get_or_create_user(req.user_id)
    if u["tokens"] < case_obj["price"]:
        return {"error": "Token yetarli emas!"}
    won = pick_card(case_obj)
    record_drop(u.get("first_name", "Manager"), won, case_obj["title"])
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET tokens = tokens - $1 WHERE user_id = $2", case_obj["price"], req.user_id)
            await conn.execute(
                """
                INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                req.user_id,
                won["id"],
                won["name"],
                won["ovr"],
                won["pos"],
                won["rarity"],
                won["value"],
                won["color"],
            )
    return {"player": won}


@app.post("/api/sell")
async def api_sell(req: SellReq):
    if not db_pool:
        return {"error": "DB ulanmagan"}
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM user_players WHERE id = $1 AND user_id = $2 AND status = 'active'",
            req.inv_id,
            req.user_id,
        )
        if not row:
            return {"error": "Karta topilmadi"}
        await conn.execute("UPDATE user_players SET status = 'sold' WHERE id = $1", req.inv_id)
        await conn.execute("UPDATE users SET tokens = tokens + $1 WHERE user_id = $2", row["value"], req.user_id)
    return {"ok": True}


@app.post("/api/daily")
async def api_daily(req: DailyReq):
    u = await get_or_create_user(req.user_id)
    now = int(time.time())
    if now - (u.get("last_daily") or 0) < 86400:
        return {"error": "Kunlik bonusni olib boʻlgansiz! 24 soatdan keyin urinib koʻring."}
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET tokens = tokens + 250, last_daily = $1 WHERE user_id = $2", now, req.user_id)
    return {"message": "✅ +250 Token hisobingizga qoʻshildi!"}


@app.post("/api/promo")
async def api_promo(req: PromoReq):
    if not db_pool:
        return {"error": "DB ulanmagan"}
    code = req.code.strip().upper()
    async with db_pool.acquire() as conn:
        p = await conn.fetchrow("SELECT * FROM promo_codes WHERE code = $1", code)
        if not p or p["uses_left"] <= 0:
            return {"error": "Promokod yaroqsiz yoki tugagan"}
        used = await conn.fetchrow("SELECT 1 FROM promo_uses WHERE user_id = $1 AND code = $2", req.user_id, code)
        if used:
            return {"error": "Siz bu promokoddan foydalangansiz"}
        await conn.execute("INSERT INTO promo_uses (user_id, code) VALUES ($1, $2)", req.user_id, code)
        await conn.execute("UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = $1", code)
        await conn.execute("UPDATE users SET tokens = tokens + $1 WHERE user_id = $2", p["reward"], req.user_id)
    return {"message": f"✅ +{p['reward']} Token qoʻshildi!"}


@app.post("/api/battle")
async def api_battle(req: BattleReq):
    case_obj = CASES.get(req.case_id)
    if not case_obj:
        return {"error": "Keys topilmadi"}
    u = await get_or_create_user(req.user_id)
    if u["tokens"] < case_obj["price"]:
        return {"error": "Token yetarli emas!"}
    user_p = pick_card(case_obj)
    bot_p = pick_card(case_obj)
    won = user_p["value"] >= bot_p["value"]
    if db_pool:
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET tokens = tokens - $1 WHERE user_id = $2", case_obj["price"], req.user_id)
            if won:
                for card in (user_p, bot_p):
                    await conn.execute(
                        """
                        INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        """,
                        req.user_id,
                        card["id"],
                        card["name"],
                        card["ovr"],
                        card["pos"],
                        card["rarity"],
                        card["value"],
                        card["color"],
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
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800;900&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #07080c;
    --card: #10131c;
    --card-hover: #161a26;
    --border: rgba(255,255,255,0.08);
    --text: #f8fafc;
    --muted: #8b95aa;
    --gold: #facc15;
    --green: #22c55e;
    --blue: #3b82f6;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html { scroll-behavior: smooth; }
  body {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    background: var(--bg);
    background-image:
      radial-gradient(ellipse 80% 40% at 50% -10%, rgba(59,130,246,0.18), transparent),
      radial-gradient(circle at 90% 80%, rgba(250,204,21,0.06), transparent 40%);
    color: var(--text);
    min-height: 100vh;
    padding-bottom: 84px;
    overflow-x: hidden;
  }

  /* LIVE TICKER */
  .live-wrap {
    display: flex; align-items: center; gap: 8px;
    padding: 8px 10px;
    background: rgba(10,12,18,0.95);
    border-bottom: 1px solid var(--border);
  }
  .live-pill {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 4px; padding: 8px 6px; border-radius: 10px;
    background: rgba(34,197,94,0.12); border: 1px solid rgba(34,197,94,0.3);
    color: #4ade80; font-size: 9px; font-weight: 900; letter-spacing: 0.8px;
    flex-shrink: 0;
  }
  .pulse {
    width: 7px; height: 7px; border-radius: 50%; background: #22c55e;
    animation: pulseAnim 1.4s infinite;
  }
  @keyframes pulseAnim {
    0% { box-shadow: 0 0 0 0 rgba(34,197,94,0.75); }
    70% { box-shadow: 0 0 0 7px rgba(34,197,94,0); }
    100% { box-shadow: 0 0 0 0 rgba(34,197,94,0); }
  }
  .live-feed {
    display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; width: 100%;
  }
  .live-feed::-webkit-scrollbar { display: none; }
  .drop-chip {
    min-width: 84px; height: 84px; border-radius: 14px;
    background: linear-gradient(180deg, #151925 0%, #0d1018 100%);
    border: 1px solid var(--border);
    position: relative; overflow: hidden;
    display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
    padding: 5px; flex-shrink: 0;
    animation: slideIn 0.35s ease;
  }
  @keyframes slideIn { from { opacity: 0; transform: translateX(-10px); } to { opacity: 1; transform: translateX(0); } }
  .drop-chip img {
    position: absolute; top: 5px; width: 48px; height: 48px;
    border-radius: 50%; object-fit: cover;
    border: 1.5px solid rgba(255,255,255,0.2);
  }
  .drop-chip .ovr {
    position: absolute; top: 4px; left: 5px;
    font-size: 9px; font-weight: 900; background: rgba(0,0,0,0.75);
    padding: 1px 4px; border-radius: 5px;
  }
  .drop-chip .pname {
    position: relative; z-index: 2; font-size: 9.5px; font-weight: 800;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 74px;
  }
  .drop-chip .uname {
    position: relative; z-index: 2; font-size: 8px; color: var(--muted);
  }
  .drop-chip .bar { position: absolute; bottom: 0; left: 0; right: 0; height: 2.5px; }

  /* STICKY TOP HEADER */
  .topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 14px;
    background: rgba(11,13,20,0.82); backdrop-filter: blur(14px);
    position: sticky; top: 0; z-index: 40;
    border-bottom: 1px solid var(--border);
  }
  .logo-box { display: flex; align-items: center; gap: 8px; }
  .logo-txt {
    font-size: 18px; font-weight: 900; letter-spacing: 0.4px;
    background: linear-gradient(90deg, #ffffff, #60a5fa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .online-box {
    display: flex; align-items: center; gap: 5px;
    background: rgba(34,197,94,0.1); border: 1px solid rgba(34,197,94,0.25);
    padding: 3px 8px; border-radius: 20px;
    font-size: 11px; font-weight: 800; color: #4ade80;
  }
  .bal-box {
    display: flex; align-items: center; gap: 8px;
    background: #141824; border: 1px solid var(--border);
    padding: 4px 5px 4px 11px; border-radius: 12px;
  }
  .bal-num { font-size: 13.5px; font-weight: 900; color: var(--gold); }
  .add-btn {
    width: 26px; height: 26px; border-radius: 8px; border: none;
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: #042f14; font-weight: 900; font-size: 17px; cursor: pointer;
    transition: transform 0.15s;
  }
  .add-btn:active { transform: scale(0.92); }

  /* MAIN CONTAINER */
  .wrap { max-width: 960px; margin: 0 auto; padding: 12px; }

  .banner {
    background: linear-gradient(135deg, #161d31 0%, #0f1320 65%, #1e1b4b 100%);
    border: 1px solid rgba(99,102,241,0.28);
    border-radius: 18px; padding: 14px; margin-bottom: 14px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
  }
  .banner h2 { font-size: 15px; font-weight: 900; margin-bottom: 3px; }
  .banner p { font-size: 11.5px; color: var(--muted); }
  .banner-btn {
    background: linear-gradient(135deg, #facc15, #eab308);
    color: #090a0f; border: none; border-radius: 11px;
    padding: 9px 13px; font-size: 11.5px; font-weight: 900;
    cursor: pointer; white-space: nowrap; transition: transform 0.15s;
  }
  .banner-btn:active { transform: scale(0.95); }

  /* CASES GRID */
  .grid-cases {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px;
  }
  @media (min-width: 640px) { .grid-cases { grid-template-columns: repeat(4, 1fr); } }
  .c-card {
    background: linear-gradient(180deg, #131722 0%, #0c0e15 100%);
    border: 1px solid var(--border); border-radius: 18px; padding: 11px;
    display: flex; flex-direction: column; align-items: center; text-align: center;
    cursor: pointer; transition: transform 0.18s ease, border-color 0.18s ease;
  }
  .c-card:active { transform: scale(0.96); border-color: rgba(250,204,21,0.5); }
  .c-img-wrap {
    width: 100%; height: 104px; border-radius: 13px;
    background: radial-gradient(circle at 50% 45%, rgba(59,130,246,0.22), rgba(12,14,21,0.95));
    display: flex; align-items: center; justify-content: center;
    position: relative; margin-bottom: 9px;
  }
  .c-img-wrap img {
    width: 74px; height: 74px; border-radius: 50%; object-fit: cover;
    border: 2px solid rgba(250,204,21,0.45);
    box-shadow: 0 8px 20px rgba(0,0,0,0.65);
  }
  .c-badge {
    position: absolute; bottom: 6px; right: 6px;
    background: rgba(0,0,0,0.75); border: 1px solid var(--border);
    border-radius: 8px; padding: 2px 6px; font-size: 13px;
  }
  .c-name { font-size: 13px; font-weight: 800; margin-bottom: 2px; }
  .c-desc { font-size: 10.5px; color: var(--muted); margin-bottom: 9px; }
  .c-price {
    width: 100%; padding: 6px 10px; border-radius: 10px;
    background: #181d2c; border: 1px solid rgba(250,204,21,0.25);
    color: var(--gold); font-size: 12px; font-weight: 900;
  }

  /* PLAYER CARDS */
  .grid-players { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  @media (min-width: 640px) { .grid-players { grid-template-columns: repeat(4, 1fr); } }
  .p-card {
    background: linear-gradient(160deg, #171c2b 0%, #0b0d14 100%);
    border: 1px solid var(--border); border-radius: 16px; padding: 10px;
    display: flex; flex-direction: column; align-items: center;
  }
  .p-head { width: 100%; display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
  .p-ovr { font-size: 19px; font-weight: 900; line-height: 1; }
  .p-pos { font-size: 10px; font-weight: 800; opacity: 0.85; }
  .p-rar { font-size: 8.5px; font-weight: 800; padding: 2px 6px; border-radius: 6px; background: rgba(0,0,0,0.6); text-transform: uppercase; }
  .p-ava { width: 82px; height: 82px; border-radius: 50%; object-fit: cover; margin: 4px 0 8px; border: 2px solid rgba(255,255,255,0.2); }
  .p-nm { font-size: 11.5px; font-weight: 800; text-align: center; margin-bottom: 6px; }
  .btn-sell {
    width: 100%; padding: 6px; border-radius: 8px; border: none;
    background: rgba(239,68,68,0.18); color: #fca5a5;
    font-size: 11px; font-weight: 800; cursor: pointer;
  }

  /* PANEL & INPUTS */
  .panel {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 18px; padding: 15px; margin-bottom: 12px;
  }
  .inp {
    width: 100%; padding: 11px 12px; border-radius: 11px;
    background: #0a0c12; border: 1px solid var(--border);
    color: #fff; font-size: 13px; margin: 8px 0 10px;
  }
  .btn-main {
    width: 100%; padding: 12px; border-radius: 12px; border: none;
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: #fff; font-size: 13.5px; font-weight: 800; cursor: pointer;
    transition: transform 0.15s;
  }
  .btn-main:active { transform: scale(0.98); }

  /* BOTTOM GLASS NAVIGATION */
  .bottom-nav {
    position: fixed; bottom: 10px; left: 10px; right: 10px; z-index: 60;
    max-width: 560px; margin: 0 auto;
    background: rgba(15,18,28,0.88); backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 18px; padding: 6px;
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.65);
  }
  .b-tab {
    background: transparent; border: none; color: var(--muted);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 3px; padding: 6px 2px; border-radius: 12px;
    font-size: 10px; font-weight: 700; cursor: pointer; transition: 0.2s;
  }
  .b-tab span.ico { font-size: 16px; }
  .b-tab.active {
    background: rgba(59,130,246,0.18); color: #fff;
  }

  /* MODAL & ROULETTE */
  .modal {
    display: none; position: fixed; inset: 0; z-index: 100;
    background: rgba(5,6,10,0.88); backdrop-filter: blur(10px);
    align-items: center; justify-content: center; padding: 14px;
  }
  .modal.open { display: flex; }
  .modal-card {
    width: 100%; max-width: 500px; background: #10131d;
    border: 1px solid var(--border); border-radius: 22px; padding: 16px;
  }
  .r-box {
    position: relative; overflow: hidden; height: 134px;
    background: #080a0f; border-radius: 14px; border: 1px solid var(--border);
    margin: 12px 0;
  }
  .r-pin {
    position: absolute; top: 0; bottom: 0; left: 50%; width: 3px;
    background: var(--gold); z-index: 10; box-shadow: 0 0 12px var(--gold);
  }
  .r-strip {
    display: flex; align-items: center; height: 100%; gap: 8px; padding-left: 50%;
    transition: transform 4.2s cubic-bezier(0.12, 0.85, 0.22, 1);
  }
  .r-cell {
    min-width: 100px; height: 112px; border-radius: 12px;
    background: #141824; border: 1px solid var(--border);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 5px; text-align: center; flex-shrink: 0;
  }
  .r-cell img { width: 52px; height: 52px; border-radius: 50%; object-fit: cover; margin-bottom: 4px; }
  .sec { display: none; animation: fadeIn 0.2s ease; }
  .sec.active { display: block; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
</style>
</head>
<body>

<div class="live-wrap">
  <div class="live-pill"><span class="pulse"></span>LIVE</div>
  <div class="live-feed" id="liveFeed"></div>
</div>

<div class="topbar">
  <div class="logo-box">
    <div class="logo-txt">PACK RUSH</div>
    <div class="online-box"><span class="pulse"></span> <span id="onlineNum">1</span> online</div>
  </div>
  <div class="bal-box">
    <span class="bal-num">🪙 <span id="balVal">0</span></span>
    <button class="add-btn" onclick="goTab('shop')">+</button>
  </div>
</div>

<div class="wrap">
  <div id="sec-cases" class="sec active">
    <div class="banner">
      <div>
        <h2>🔥 eFootball Big Time Arena</h2>
        <p>Har kunlik bepul bonus va afsonaviy oʻyinchilar</p>
      </div>
      <button class="banner-btn" onclick="claimDaily()">🎁 +250 🪙</button>
    </div>
    <div class="grid-cases" id="casesGrid"></div>
  </div>

  <div id="sec-battle" class="sec">
    <div class="panel">
      <h3>⚔️ Keys Battle (1v1)</h3>
      <p style="font-size:12px;color:var(--muted);margin-top:4px;">Kimning oʻyinchisi qimmatroq tushsa — ikkala kartani ham yutadi!</p>
      <select id="battleSelect" class="inp"></select>
      <button class="btn-main" onclick="startBattle()">⚔️ Battle boshlash</button>
      <div id="battleOut" style="margin-top:12px;"></div>
    </div>
  </div>

  <div id="sec-bonus" class="sec">
    <div class="panel">
      <h3>🎁 Kunlik bonus</h3>
      <p style="font-size:12px;color:var(--muted);margin:5px 0 10px;">Har 24 soatda 250 token oling.</p>
      <button class="btn-main" onclick="claimDaily()">Bonusni olish (+250 🪙)</button>
    </div>
    <div class="panel">
      <h3>🎟 Promokod</h3>
      <input id="promoInp" class="inp" placeholder="Promokodni kiriting..." />
      <button class="btn-main" onclick="applyPromo()">Faollashtirish</button>
    </div>
  </div>

  <div id="sec-my" class="sec">
    <div class="grid-players" id="myGrid"></div>
  </div>

  <div id="sec-all" class="sec">
    <div class="grid-players" id="allGrid"></div>
  </div>

  <div id="sec-shop" class="sec">
    <div class="grid-cases" id="shopGrid"></div>
  </div>
</div>

<div class="bottom-nav">
  <button class="b-tab active" data-t="cases" onclick="goTab('cases')"><span class="ico">📦</span>Keyslar</button>
  <button class="b-tab" data-t="battle" onclick="goTab('battle')"><span class="ico">⚔️</span>Battle</button>
  <button class="b-tab" data-t="bonus" onclick="goTab('bonus')"><span class="ico">🎁</span>Bonus</button>
  <button class="b-tab" data-t="my" onclick="goTab('my')"><span class="ico">⚽</span>Jamoam</button>
  <button class="b-tab" data-t="all" onclick="goTab('all')"><span class="ico">🃏</span>Kartalar</button>
</div>

<div class="modal" id="caseModal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h3 id="mTitle">Case</h3>
      <button onclick="closeModal()" style="background:none;border:none;color:#fff;font-size:20px;cursor:pointer;">✕</button>
    </div>
    <div class="r-box">
      <div class="r-pin"></div>
      <div class="r-strip" id="rStrip"></div>
    </div>
    <div id="winOut" style="text-align:center;margin-bottom:10px;"></div>
    <button class="btn-main" id="spinBtn" onclick="spinCase()">Ochish</button>
    <div id="mCards" class="grid-players" style="margin-top:12px;max-height:200px;overflow-y:auto;"></div>
  </div>
</div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const user = tg?.initDataUnsafe?.user || { id: 123456789, first_name: "Manager", username: "manager" };

let STATE = { cases: [], players: [], packages: [], live_drops: [], online: 1, me: { tokens: 0, inventory: [] } };
let activeCase = null;

async function api(url, body = null) {
  const opts = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : { method: "GET" };
  const r = await fetch(url, opts);
  return r.json();
}

async function syncState() {
  const data = await api(`/api/state?user_id=${user.id}&first_name=${encodeURIComponent(user.first_name || "Manager")}&username=${encodeURIComponent(user.username || "")}`);
  STATE = data;
  render();
}

function render() {
  document.getElementById("balVal").textContent = STATE.me.tokens;
  document.getElementById("onlineNum").textContent = STATE.online || 1;

  const drops = (STATE.live_drops && STATE.live_drops.length)
    ? STATE.live_drops
    : STATE.players.slice(0, 10).map(p => ({ user: "Arena", player: p }));

  document.getElementById("liveFeed").innerHTML = drops.map(d => {
    const p = d.player;
    return `
      <div class="drop-chip">
        <span class="ovr" style="color:${p.color}">${p.ovr}</span>
        <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
        <div class="pname">${p.name.split('(')[0]}</div>
        <div class="uname">${d.user}</div>
        <div class="bar" style="background:${p.color};box-shadow:0 0 8px ${p.color}"></div>
      </div>
    `;
  }).join("");

  document.getElementById("casesGrid").innerHTML = STATE.cases.map(c => {
    const top = c.cards[c.cards.length - 1];
    return `
      <div class="c-card" onclick="openCase('${c.id}')">
        <div class="c-img-wrap">
          <img src="${top.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
          <span class="c-badge">${c.emoji}</span>
        </div>
        <div class="c-name">${c.title}</div>
        <div class="c-desc">${c.sub}</div>
        <div class="c-price">🪙 ${c.price}</div>
      </div>
    `;
  }).join("");

  document.getElementById("battleSelect").innerHTML = STATE.cases.map(c =>
    `<option value="${c.id}">${c.emoji} ${c.title} — ${c.price} 🪙</option>`
  ).join("");

  const inv = STATE.me.inventory || [];
  document.getElementById("myGrid").innerHTML = inv.length
    ? inv.map(p => cardHTML(p, true)).join("")
    : `<p style="color:var(--muted);grid-column:1/-1;text-align:center;padding:24px;">Hozircha oʻyinchilar yoʻq. Keys oching!</p>`;

  document.getElementById("allGrid").innerHTML = STATE.players.map(p => cardHTML(p, false)).join("");

  document.getElementById("shopGrid").innerHTML = (STATE.packages || []).map(pkg => `
    <div class="c-card" onclick="buyPkg('${pkg.id}')">
      <div style="font-size:10px;font-weight:900;color:#4ade80;margin-bottom:6px;">${pkg.tag}</div>
      <div class="c-name">🪙 ${pkg.tokens} Token</div>
      <div class="c-desc">${pkg.price_uzs} • ⭐ ${pkg.stars}</div>
      <div class="c-price">Sotib olish</div>
    </div>
  `).join("");
}

function cardHTML(p, sellable) {
  return `
    <div class="p-card" style="border-color:${p.color}55;box-shadow:inset 0 0 20px ${p.color}18;">
      <div class="p-head">
        <div>
          <div class="p-ovr" style="color:${p.color}">${p.ovr}</div>
          <div class="p-pos">${p.pos}</div>
        </div>
        <span class="p-rar" style="color:${p.color}">${p.rarity}</span>
      </div>
      <img class="p-ava" src="${p.img}" style="border-color:${p.color}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div class="p-nm">${p.name}</div>
      ${sellable
        ? `<button class="btn-sell" onclick="sellCard(${p.inv_id})">Sotish (+${p.value} 🪙)</button>`
        : `<div style="font-size:11px;color:var(--gold);font-weight:800;">🪙 ${p.value}</div>`}
    </div>
  `;
}

function goTab(t) {
  document.querySelectorAll(".b-tab").forEach(b => b.classList.toggle("active", b.dataset.t === t));
  document.querySelectorAll(".sec").forEach(s => s.classList.remove("active"));
  document.getElementById("sec-" + t).classList.add("active");
}

function openCase(cid) {
  activeCase = STATE.cases.find(x => x.id === cid);
  if (!activeCase) return;
  document.getElementById("mTitle").textContent = `${activeCase.emoji} ${activeCase.title}`;
  document.getElementById("winOut").innerHTML = "";
  document.getElementById("spinBtn").textContent = `Ochish (🪙 ${activeCase.price})`;
  document.getElementById("spinBtn").disabled = false;

  const strip = document.getElementById("rStrip");
  strip.style.transition = "none";
  strip.style.transform = "translateX(0px)";
  const list = [];
  for (let i = 0; i < 36; i++) list.push(activeCase.cards[i % activeCase.cards.length]);
  strip.innerHTML = list.map(p => `
    <div class="r-cell" style="border-color:${p.color}66">
      <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div style="font-size:10px;font-weight:900;color:${p.color}">${p.ovr} ${p.pos}</div>
      <div style="font-size:9.5px;font-weight:700;">${p.name.split('(')[0]}</div>
    </div>
  `).join("");

  document.getElementById("mCards").innerHTML = activeCase.cards.map(p => cardHTML(p, false)).join("");
  document.getElementById("caseModal").classList.add("open");
}

function closeModal() { document.getElementById("caseModal").classList.remove("open"); }

async function spinCase() {
  if (!activeCase) return;
  const btn = document.getElementById("spinBtn");
  btn.disabled = true;
  const res = await api("/api/open", { user_id: user.id, case_id: activeCase.id });
  if (res.error) { alert(res.error); btn.disabled = false; return; }

  const won = res.player;
  const strip = document.getElementById("rStrip");
  const list = [];
  for (let i = 0; i < 40; i++) {
    list.push(i === 32 ? won : activeCase.cards[Math.floor(Math.random() * activeCase.cards.length)]);
  }
  strip.innerHTML = list.map(p => `
    <div class="r-cell" style="border-color:${p.color}66">
      <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div style="font-size:10px;font-weight:900;color:${p.color}">${p.ovr} ${p.pos}</div>
      <div style="font-size:9.5px;font-weight:700;">${p.name.split('(')[0]}</div>
    </div>
  `).join("");

  requestAnimationFrame(() => {
    strip.style.transition = "transform 4.2s cubic-bezier(0.12, 0.85, 0.22, 1)";
    strip.style.transform = `translateX(-${32 * 108 + 50}px)`;
  });

  setTimeout(async () => {
    document.getElementById("winOut").innerHTML = `
      <div style="padding:10px;border-radius:12px;background:#161b28;border:1px solid ${won.color}">
        <div style="font-size:11px;color:var(--muted);">Tabriklaymiz! Sizga tushdi:</div>
        <div style="font-size:15px;font-weight:900;color:${won.color}">${won.name} (${won.ovr})</div>
      </div>
    `;
    btn.disabled = false;
    await syncState();
  }, 4300);
}

async function sellCard(id) {
  const res = await api("/api/sell", { user_id: user.id, inv_id: id });
  if (res.error) return alert(res.error);
  await syncState();
}

async function claimDaily() {
  const res = await api("/api/daily", { user_id: user.id });
  alert(res.message || res.error);
  await syncState();
}

async function applyPromo() {
  const code = document.getElementById("promoInp").value.trim();
  if (!code) return;
  const res = await api("/api/promo", { user_id: user.id, code });
  alert(res.message || res.error);
  await syncState();
}

async function startBattle() {
  const cid = document.getElementById("battleSelect").value;
  const res = await api("/api/battle", { user_id: user.id, case_id: cid });
  if (res.error) return alert(res.error);
  document.getElementById("battleOut").innerHTML = `
    <div style="padding:12px;border-radius:12px;background:#0b0d14;border:1px solid var(--border)">
      <div><b>Siz:</b> ${res.user_player.name} (🪙 ${res.user_player.value})</div>
      <div><b>Bot:</b> ${res.bot_player.name} (🪙 ${res.bot_player.value})</div>
      <div style="margin-top:8px;font-weight:900;color:${res.won ? '#22c55e' : '#ef4444'}">
        ${res.won ? '🏆 GʻALABA! Ikkala karta ham sizniki!' : '❌ Yutqazdingiz!'}
      </div>
    </div>
  `;
  await syncState();
}

async function buyPkg(pid) {
  const res = await api("/api/invoice", { user_id: user.id, package_id: pid });
  if (res.invoice_link && tg) tg.openInvoice(res.invoice_link, () => syncState());
  else alert(res.error || "Telegram ichidan oching");
}

syncState();
setInterval(syncState, 5000);
</script>
</body>
</html>"""
