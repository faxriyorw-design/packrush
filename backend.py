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

IMG_BASE = "https://raw.githubusercontent.com/faxriyorw-design/packrush/main/assets/players"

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


@app.get("/")
async def root():
    return {"status": "ok", "app": "PackRush"}


@app.get("/api/state")
async def api_state(user_id: int, first_name: str = "Manager", username: str = ""):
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
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #08090d;
    --surface: #11131a;
    --surface-2: #181b25;
    --border: rgba(255,255,255,0.07);
    --text: #f8fafc;
    --muted: #8b94a8;
    --accent: #3b82f6;
    --gold: #facc15;
    --green: #10b981;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body {
    font-family: 'Inter', sans-serif;
    background-color: var(--bg);
    background-image: radial-gradient(circle at 50% -10%, rgba(59,130,246,0.14), transparent 55%),
      url("data:image/svg+xml,%3Csvg width='80' height='80' viewBox='0 0 80 80' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23ffffff' stroke-opacity='0.025' stroke-width='1.2'%3E%3Ccircle cx='40' cy='40' r='16'/%3E%3Cpath d='M10 10h14v20H10zM56 50h14v20H56z'/%3E%3C/g%3E%3C/svg%3E");
    color: var(--text);
    min-height: 100vh;
    padding-bottom: 40px;
  }

  .live-bar {
    display: flex; align-items: center; gap: 8px;
    padding: 8px 12px;
    background: #0b0d13;
    border-bottom: 1px solid var(--border);
    overflow: hidden;
  }
  .live-badge {
    writing-mode: vertical-rl; transform: rotate(180deg);
    font-size: 10px; font-weight: 900; letter-spacing: 1px;
    color: #22c55e; background: rgba(34,197,94,0.12);
    padding: 8px 4px; border-radius: 6px; border: 1px solid rgba(34,197,94,0.25);
  }
  .live-track {
    display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none;
  }
  .live-track::-webkit-scrollbar { display: none; }
  .live-card {
    min-width: 82px; height: 86px; border-radius: 12px;
    background: linear-gradient(180deg, #161923 0%, #0e1017 100%);
    border: 1px solid var(--border);
    position: relative; overflow: hidden;
    display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
    padding: 6px 4px; flex-shrink: 0;
  }
  .live-card img {
    position: absolute; top: 4px; width: 54px; height: 54px;
    object-fit: cover; border-radius: 50%;
    border: 1.5px solid rgba(255,255,255,0.15);
  }
  .live-card .ovr-tag {
    position: absolute; top: 4px; left: 5px;
    font-size: 9px; font-weight: 900; padding: 1px 4px; border-radius: 4px;
    background: rgba(0,0,0,0.75);
  }
  .live-card .p-title {
    position: relative; z-index: 2; font-size: 9.5px; font-weight: 700;
    color: #e2e8f0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 74px;
  }
  .live-card .glow-line {
    position: absolute; bottom: 0; left: 0; right: 0; height: 3px;
  }

  .header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px 16px;
    background: rgba(11,13,19,0.85); backdrop-filter: blur(12px);
    position: sticky; top: 0; z-index: 50;
    border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo {
    font-size: 20px; font-weight: 900; letter-spacing: 0.5px;
    background: linear-gradient(90deg, #fff, #93c5fd);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .online-pill {
    display: flex; align-items: center; gap: 5px;
    font-size: 11px; font-weight: 700; color: #94a3b8;
  }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 8px #22c55e; }
  .wallet {
    display: flex; align-items: center; gap: 8px;
    background: #151822; border: 1px solid var(--border);
    padding: 5px 6px 5px 12px; border-radius: 12px;
  }
  .bal { font-weight: 800; font-size: 14px; color: var(--gold); }
  .plus-btn {
    background: #22c55e; color: #052e16; border: none;
    width: 26px; height: 26px; border-radius: 8px;
    font-weight: 900; font-size: 16px; cursor: pointer;
  }

  .nav {
    display: flex; gap: 6px; padding: 10px 14px; overflow-x: auto; scrollbar-width: none;
    border-bottom: 1px solid var(--border);
  }
  .nav::-webkit-scrollbar { display: none; }
  .nav-btn {
    background: transparent; border: none; color: var(--muted);
    font-size: 12.5px; font-weight: 700; padding: 8px 12px;
    border-radius: 10px; cursor: pointer; white-space: nowrap; transition: 0.2s;
  }
  .nav-btn.active {
    color: #fff; background: #181c28;
    box-shadow: inset 0 -2px 0 #3b82f6;
  }

  .container { max-width: 1100px; margin: 0 auto; padding: 14px; }

  .hero-banner {
    background: linear-gradient(135deg, #171c2c 0%, #0f121b 60%, #1e1b4b 100%);
    border: 1px solid rgba(99,102,241,0.25);
    border-radius: 18px; padding: 16px; margin-bottom: 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    position: relative; overflow: hidden;
  }
  .hero-banner h2 { font-size: 17px; font-weight: 900; margin-bottom: 4px; }
  .hero-banner p { font-size: 12px; color: #94a3b8; }
  .hero-cta {
    background: linear-gradient(135deg, #facc15, #eab308);
    color: #090a0f; border: none; padding: 10px 16px; border-radius: 12px;
    font-weight: 900; font-size: 12px; cursor: pointer; white-space: nowrap;
  }

  .cases-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(162px, 1fr)); gap: 12px;
  }
  .case-card {
    background: linear-gradient(180deg, #151823 0%, #0d0f16 100%);
    border: 1px solid var(--border);
    border-radius: 18px; padding: 12px;
    display: flex; flex-direction: column; align-items: center; text-align: center;
    cursor: pointer; transition: transform 0.2s, border-color 0.2s;
    position: relative; overflow: hidden;
  }
  .case-card:hover { transform: translateY(-3px); border-color: rgba(250,204,21,0.45); }
  .case-visual {
    width: 100%; height: 112px; border-radius: 14px;
    background: radial-gradient(circle at 50% 45%, rgba(59,130,246,0.22), rgba(15,18,27,0.9));
    display: flex; align-items: center; justify-content: center;
    position: relative; margin-bottom: 10px;
  }
  .case-visual img.star-preview {
    width: 78px; height: 78px; object-fit: cover; border-radius: 50%;
    border: 2px solid rgba(250,204,21,0.5);
    box-shadow: 0 8px 20px rgba(0,0,0,0.65);
  }
  .case-emoji-badge {
    position: absolute; bottom: 6px; right: 8px;
    background: rgba(0,0,0,0.75); border: 1px solid var(--border);
    border-radius: 8px; padding: 2px 6px; font-size: 14px;
  }
  .case-title { font-size: 13.5px; font-weight: 800; color: #fff; margin-bottom: 2px; }
  .case-sub { font-size: 11px; color: var(--muted); margin-bottom: 10px; }
  .price-pill {
    background: #1b2030; border: 1px solid rgba(250,204,21,0.25);
    color: var(--gold); font-weight: 800; font-size: 12.5px;
    padding: 6px 14px; border-radius: 10px; width: 100%;
  }

  .players-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px;
  }
  .ef-card {
    border-radius: 16px; padding: 10px;
    background: linear-gradient(160deg, #1a1e2e 0%, #0c0e14 100%);
    border: 1px solid var(--border);
    position: relative; overflow: hidden;
    display: flex; flex-direction: column; align-items: center;
  }
  .ef-top {
    width: 100%; display: flex; justify-content: space-between; align-items: center;
    z-index: 2; margin-bottom: 4px;
  }
  .ef-ovr { font-size: 20px; font-weight: 900; line-height: 1; }
  .ef-pos { font-size: 10px; font-weight: 800; opacity: 0.85; }
  .ef-rarity {
    font-size: 9px; font-weight: 800; padding: 2px 6px; border-radius: 6px;
    background: rgba(0,0,0,0.6); text-transform: uppercase;
  }
  .ef-avatar {
    width: 88px; height: 88px; border-radius: 50%; object-fit: cover;
    margin: 4px 0 8px; border: 2px solid rgba(255,255,255,0.2);
    box-shadow: 0 6px 18px rgba(0,0,0,0.6);
  }
  .ef-name { font-size: 12px; font-weight: 800; text-align: center; margin-bottom: 6px; }
  .sell-btn {
    width: 100%; padding: 6px; border-radius: 8px; border: none;
    background: rgba(239,68,68,0.16); color: #fca5a5;
    font-size: 11px; font-weight: 800; cursor: pointer;
  }

  .modal {
    display: none; position: fixed; inset: 0; z-index: 100;
    background: rgba(5,6,10,0.88); backdrop-filter: blur(10px);
    align-items: center; justify-content: center; padding: 14px;
  }
  .modal.open { display: flex; }
  .modal-box {
    width: 100%; max-width: 540px; background: #11141d;
    border: 1px solid var(--border); border-radius: 22px; padding: 18px;
  }
  .roulette-wrap {
    position: relative; overflow: hidden; height: 140px;
    background: #090b10; border-radius: 14px; border: 1px solid var(--border);
    margin: 14px 0;
  }
  .roulette-pin {
    position: absolute; top: 0; bottom: 0; left: 50%; width: 3px;
    background: var(--gold); z-index: 10; box-shadow: 0 0 12px var(--gold);
  }
  .roulette-strip {
    display: flex; align-items: center; height: 100%; gap: 8px; padding-left: 50%;
    transition: transform 4.2s cubic-bezier(0.12, 0.85, 0.22, 1);
  }
  .r-item {
    min-width: 104px; height: 118px; border-radius: 12px;
    background: #151924; border: 1px solid var(--border);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 6px; text-align: center; flex-shrink: 0;
  }
  .r-item img { width: 54px; height: 54px; border-radius: 50%; object-fit: cover; margin-bottom: 5px; }
  .btn-primary {
    width: 100%; padding: 13px; border-radius: 12px; border: none;
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: #fff; font-weight: 800; font-size: 14px; cursor: pointer;
  }
  .section { display: none; }
  .section.active { display: block; }
  .card-panel {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 16px; padding: 16px; margin-bottom: 12px;
  }
  .input-dark {
    width: 100%; padding: 11px 12px; border-radius: 10px;
    background: #0b0d13; border: 1px solid var(--border); color: #fff;
    margin-bottom: 10px;
  }
</style>
</head>
<body>

<div class="live-bar">
  <div class="live-badge">LIVE</div>
  <div class="live-track" id="liveTrack"></div>
</div>

<div class="header">
  <div class="brand">
    <div class="logo">PACK RUSH</div>
    <div class="online-pill"><span class="dot"></span> <span id="onlineCnt">1 284</span></div>
  </div>
  <div class="wallet">
    <span class="bal">🪙 <span id="balVal">0</span></span>
    <button class="plus-btn" onclick="switchTab('shop')">+</button>
  </div>
</div>

<div class="nav">
  <button class="nav-btn active" data-tab="cases" onclick="switchTab('cases')">📦 Keyslar (32)</button>
  <button class="nav-btn" data-tab="battle" onclick="switchTab('battle')">⚔️ Keys Battle</button>
  <button class="nav-btn" data-tab="bonus" onclick="switchTab('bonus')">🎁 Bonuslar</button>
  <button class="nav-btn" data-tab="my" onclick="switchTab('my')">⚽ Oʻyinchilarim</button>
  <button class="nav-btn" data-tab="all" onclick="switchTab('all')">🃏 Barcha kartalar</button>
</div>

<div class="container">
  <div id="tab-cases" class="section active">
    <div class="hero-banner">
      <div>
        <h2>🔥 eFootball Big Time & Epic Arena</h2>
        <p>Har kunlik bepul bonus va afsonaviy oʻyinchilar toʻplami</p>
      </div>
      <button class="hero-cta" onclick="claimDaily()">🎁 Kunlik +250 🪙</button>
    </div>
    <div class="cases-grid" id="casesGrid"></div>
  </div>

  <div id="tab-battle" class="section">
    <div class="card-panel">
      <h3 style="margin-bottom:6px;">⚔️ Keys Battle (1v1 Botga qarshi)</h3>
      <p style="font-size:12px;color:var(--muted);margin-bottom:12px;">Kimning oʻyinchisi qimmatroq tushsa — ikkala kartani ham yutib oladi!</p>
      <select id="battleCaseSelect" class="input-dark"></select>
      <button class="btn-primary" onclick="startBattle()">⚔️ Battle boshlash</button>
      <div id="battleResult" style="margin-top:14px;"></div>
    </div>
  </div>

  <div id="tab-bonus" class="section">
    <div class="card-panel">
      <h3>🎁 Kunlik bonus</h3>
      <p style="font-size:12px;color:var(--muted);margin:6px 0 12px;">Har 24 soatda 250 token oling.</p>
      <button class="btn-primary" onclick="claimDaily()">Bonusni olish (+250 🪙)</button>
    </div>
    <div class="card-panel">
      <h3>🎟 Promokod</h3>
      <input id="promoInput" class="input-dark" placeholder="Promokodni kiriting..." />
      <button class="btn-primary" onclick="applyPromo()">Faollashtirish</button>
    </div>
  </div>

  <div id="tab-my" class="section">
    <div class="players-grid" id="myPlayersGrid"></div>
  </div>

  <div id="tab-all" class="section">
    <div class="players-grid" id="allPlayersGrid"></div>
  </div>

  <div id="tab-shop" class="section">
    <div class="cases-grid" id="shopGrid"></div>
  </div>
</div>

<div class="modal" id="caseModal">
  <div class="modal-box">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h3 id="mTitle">Case</h3>
      <button onclick="closeModal()" style="background:none;border:none;color:#fff;font-size:20px;cursor:pointer;">✕</button>
    </div>
    <div class="roulette-wrap">
      <div class="roulette-pin"></div>
      <div class="roulette-strip" id="rStrip"></div>
    </div>
    <div id="winBox" style="text-align:center;margin-bottom:12px;"></div>
    <button class="btn-primary" id="spinBtn" onclick="spinCase()">Ochish</button>
    <div id="caseContents" class="players-grid" style="margin-top:14px;max-height:210px;overflow-y:auto;"></div>
  </div>
</div>

<script>
const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const user = tg?.initDataUnsafe?.user || { id: 123456789, first_name: "Manager", username: "manager" };

let STATE = { cases: [], players: [], packages: [], me: { tokens: 0, inventory: [] } };
let currentCase = null;

async function api(path, body = null) {
  const opts = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : { method: "GET" };
  const res = await fetch(path, opts);
  return res.json();
}

async function init() {
  const data = await api(`/api/state?user_id=${user.id}&first_name=${encodeURIComponent(user.first_name || "Manager")}&username=${encodeURIComponent(user.username || "")}`);
  STATE = data;
  renderAll();
}

function renderAll() {
  document.getElementById("balVal").textContent = STATE.me.tokens;

  const liveTrack = document.getElementById("liveTrack");
  const topPlayers = [...STATE.players].slice(0, 14);
  liveTrack.innerHTML = [...topPlayers, ...topPlayers].map(p => `
    <div class="live-card">
      <span class="ovr-tag" style="color:${p.color}">${p.ovr}</span>
      <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div class="p-title">${p.name.split('(')[0]}</div>
      <div class="glow-line" style="background:${p.color};box-shadow:0 0 10px ${p.color}"></div>
    </div>
  `).join("");

  document.getElementById("casesGrid").innerHTML = STATE.cases.map(c => {
    const star = c.cards[c.cards.length - 1];
    return `
      <div class="case-card" onclick="openCaseModal('${c.id}')">
        <div class="case-visual">
          <img class="star-preview" src="${star.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
          <span class="case-emoji-badge">${c.emoji}</span>
        </div>
        <div class="case-title">${c.title}</div>
        <div class="case-sub">${c.sub}</div>
        <div class="price-pill">🪙 ${c.price}</div>
      </div>
    `;
  }).join("");

  document.getElementById("battleCaseSelect").innerHTML = STATE.cases.map(c =>
    `<option value="${c.id}">${c.emoji} ${c.title} — ${c.price} 🪙</option>`
  ).join("");

  const inv = STATE.me.inventory || [];
  document.getElementById("myPlayersGrid").innerHTML = inv.length
    ? inv.map(item => renderPlayerCard(item, true)).join("")
    : `<p style="color:var(--muted);">Hozircha oʻyinchilar yoʻq. Keys oching!</p>`;

  document.getElementById("allPlayersGrid").innerHTML = STATE.players.map(p => renderPlayerCard(p, false)).join("");

  document.getElementById("shopGrid").innerHTML = (STATE.packages || []).map(pkg => `
    <div class="case-card" onclick="buyTokens('${pkg.id}')">
      <div style="font-size:11px;font-weight:900;color:#22c55e;margin-bottom:6px;">${pkg.tag}</div>
      <div class="case-title">🪙 ${pkg.tokens} Token</div>
      <div class="case-sub">${pkg.price_uzs} / ⭐ ${pkg.stars}</div>
      <div class="price-pill">Sotib olish</div>
    </div>
  `).join("");
}

function renderPlayerCard(p, canSell) {
  return `
    <div class="ef-card" style="border-color:${p.color}55;box-shadow:inset 0 0 24px ${p.color}18;">
      <div class="ef-top">
        <div>
          <div class="ef-ovr" style="color:${p.color}">${p.ovr}</div>
          <div class="ef-pos">${p.pos}</div>
        </div>
        <span class="ef-rarity" style="color:${p.color}">${p.rarity}</span>
      </div>
      <img class="ef-avatar" src="${p.img}" style="border-color:${p.color}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div class="ef-name">${p.name}</div>
      ${canSell
        ? `<button class="sell-btn" onclick="sellPlayer(${p.inv_id})">Sotish (+${p.value} 🪙)</button>`
        : `<div style="font-size:11px;color:var(--gold);font-weight:800;">🪙 ${p.value}</div>`}
    </div>
  `;
}

function switchTab(tab) {
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
  document.getElementById("tab-" + tab).classList.add("active");
}

function openCaseModal(cid) {
  currentCase = STATE.cases.find(x => x.id === cid);
  if (!currentCase) return;
  document.getElementById("mTitle").textContent = `${currentCase.emoji} ${currentCase.title}`;
  document.getElementById("winBox").innerHTML = "";
  document.getElementById("spinBtn").textContent = `Ochish (🪙 ${currentCase.price})`;
  document.getElementById("spinBtn").disabled = false;

  const strip = document.getElementById("rStrip");
  strip.style.transition = "none";
  strip.style.transform = "translateX(0px)";
  const items = [];
  for (let i = 0; i < 36; i++) items.push(currentCase.cards[i % currentCase.cards.length]);
  strip.innerHTML = items.map(p => `
    <div class="r-item" style="border-color:${p.color}66">
      <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div style="font-size:10px;font-weight:800;color:${p.color}">${p.ovr} ${p.pos}</div>
      <div style="font-size:10px;font-weight:700;">${p.name.split('(')[0]}</div>
    </div>
  `).join("");

  document.getElementById("caseContents").innerHTML = currentCase.cards.map(p => renderPlayerCard(p, false)).join("");
  document.getElementById("caseModal").classList.add("open");
}

function closeModal() { document.getElementById("caseModal").classList.remove("open"); }

async function spinCase() {
  if (!currentCase) return;
  const btn = document.getElementById("spinBtn");
  btn.disabled = true;
  const res = await api("/api/open", { user_id: user.id, case_id: currentCase.id });
  if (res.error) { alert(res.error); btn.disabled = false; return; }

  const won = res.player;
  const strip = document.getElementById("rStrip");
  const items = [];
  for (let i = 0; i < 40; i++) {
    items.push(i === 32 ? won : currentCase.cards[Math.floor(Math.random() * currentCase.cards.length)]);
  }
  strip.innerHTML = items.map(p => `
    <div class="r-item" style="border-color:${p.color}66">
      <img src="${p.img}" onerror="this.src='https://cdn-icons-png.flaticon.com/512/166/166344.png'" />
      <div style="font-size:10px;font-weight:800;color:${p.color}">${p.ovr} ${p.pos}</div>
      <div style="font-size:10px;font-weight:700;">${p.name.split('(')[0]}</div>
    </div>
  `).join("");

  requestAnimationFrame(() => {
    strip.style.transition = "transform 4.2s cubic-bezier(0.12, 0.85, 0.22, 1)";
    strip.style.transform = `translateX(-${32 * 112 + 52}px)`;
  });

  setTimeout(async () => {
    document.getElementById("winBox").innerHTML = `
      <div style="padding:10px;border-radius:12px;background:#181c28;border:1px solid ${won.color}">
        <div style="font-size:12px;color:#94a3b8;">Tabriklaymiz! Sizga tushdi:</div>
        <div style="font-size:16px;font-weight:900;color:${won.color}">${won.name} (${won.ovr})</div>
      </div>
    `;
    btn.disabled = false;
    await init();
  }, 4300);
}

async function sellPlayer(invId) {
  const res = await api("/api/sell", { user_id: user.id, inv_id: invId });
  if (res.error) return alert(res.error);
  await init();
}

async function claimDaily() {
  const res = await api("/api/daily", { user_id: user.id });
  alert(res.message || res.error);
  await init();
}

async function applyPromo() {
  const code = document.getElementById("promoInput").value.trim();
  if (!code) return;
  const res = await api("/api/promo", { user_id: user.id, code });
  alert(res.message || res.error);
  await init();
}

async function startBattle() {
  const cid = document.getElementById("battleCaseSelect").value;
  const res = await api("/api/battle", { user_id: user.id, case_id: cid });
  if (res.error) return alert(res.error);
  document.getElementById("battleResult").innerHTML = `
    <div style="padding:12px;border-radius:12px;background:#0d1018;border:1px solid var(--border)">
      <div><b>Siz:</b> ${res.user_player.name} (🪙 ${res.user_player.value})</div>
      <div><b>Bot:</b> ${res.bot_player.name} (🪙 ${res.bot_player.value})</div>
      <div style="margin-top:8px;font-weight:900;color:${res.won ? '#22c55e' : '#ef4444'}">
        ${res.won ? '🏆 GʻALABA! Ikkala karta ham sizniki!' : '❌ Yutqazdingiz!'}
      </div>
    </div>
  `;
  await init();
}

async function buyTokens(pkgId) {
  const res = await api("/api/invoice", { user_id: user.id, package_id: pkgId });
  if (res.invoice_link && tg) tg.openInvoice(res.invoice_link, () => init());
  else alert(res.error || "Telegram ichidan oching");
}

init();
</script>
</body>
</html>"""


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
