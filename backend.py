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
    {"id": "p24", "name": "B. Saka", "ovr": 98, "pos": "RWF", "rarity": "Highlight", "value": 580, "color": "#38bdf8"},
    {"id": "p25", "name": "M. Salah", "ovr": 99, "pos": "RWF", "rarity": "Highlight", "value": 720, "color": "#38bdf8"},
    {"id": "p26", "name": "K. De Bruyne", "ovr": 98, "pos": "AMF", "rarity": "Base", "value": 240, "color": "#94a3b8"},
    {"id": "p27", "name": "Rodri", "ovr": 99, "pos": "DMF", "rarity": "Highlight", "value": 690, "color": "#38bdf8"},
    {"id": "p28", "name": "T. Henry (2004)", "ovr": 103, "pos": "CF", "rarity": "Epic", "value": 2400, "color": "#ec4899"},
    {"id": "p29", "name": "Kaká (2007)", "ovr": 103, "pos": "AMF", "rarity": "Epic", "value": 2350, "color": "#ec4899"},
    {"id": "p30", "name": "R. Carlos (1998)", "ovr": 102, "pos": "LB", "rarity": "Epic", "value": 1850, "color": "#ec4899"},
]
PLAYER_MAP = {p["id"]: p for p in ALL_PLAYERS}
 
RAW_CASES = [
    ("c01", "Starter Kickoff", "Boshlang'ich keys", 100, "🔥", ["p23", "p26", "p22", "p21", "p17"]),
    ("c02", "2000s Talents", "2000-yillar yoshlari", 150, "⚡", ["p23", "p22", "p18", "p17", "p12"]),
    ("c03", "Uzbekistan Stars", "Milliy terma jamoa", 200, "🇺🇿", ["p23", "p21", "p20", "p19", "p15"]),
    ("c04", "Wonderkids Box", "Kelajak yulduzlari", 250, "🌟", ["p23", "p22", "p18", "p17", "p12"]),
    ("c05", "Young Stars", "Hozirgi yosh yulduzlar", 350, "🚀", ["p22", "p18", "p17", "p15", "p12"]),
    ("c06", "Premier League Box", "APL yulduzlari", 450, "🦁", ["p23", "p26", "p24", "p25", "p14"]),
    ("c07", "LaLiga Stars", "Ispaniya chempionati", 550, "🇪🇸", ["p22", "p18", "p16", "p15", "p12"]),
    ("c08", "Serie A Classics", "Italiya futboli", 650, "🇮🇹", ["p26", "p21", "p29", "p9", "p4"]),
    ("c09", "Bundesliga Power", "Nemis mashinasi", 750, "🇩🇪", ["p23", "p26", "p15", "p14", "p8"]),
    ("c10", "Golden Boy Pack", "Golden Boy g'oliblari", 850, "🏅", ["p22", "p17", "p15", "p12", "p1"]),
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
    ("c27", "Ballon d'Or Pack", "Oltin to'p sohiblari", 7000, "⚽", ["p27", "p29", "p6", "p2", "p1"]),
    ("c28", "Iconic Moment", "Tarixiy lahzalar", 8200, "💎", ["p10", "p28", "p11", "p7", "p2"]),
    ("c29", "Legend Pack", "Buyuk afsonalar", 9500, "🔥", ["p9", "p8", "p6", "p5", "p3"]),
    ("c30", "Show Time Strikers", "Super to'purarlar", 11000, "💥", ["p14", "p13", "p28", "p7", "p2"]),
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
    {"id": "t1", "tokens": 500, "price_uzs": "9 000 so'm", "stars": 45, "tag": "START"},
    {"id": "t2", "tokens": 1500, "price_uzs": "24 000 so'm", "stars": 120, "tag": "+15% BONUS"},
    {"id": "t3", "tokens": 5000, "price_uzs": "69 000 so'm", "stars": 350, "tag": "🔥 XIT"},
    {"id": "t4", "tokens": 15000, "price_uzs": "179 000 so'm", "stars": 900, "tag": "VIP PACK"},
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
        "welcome": "⚽ <b>PackRush — eFootball</b> ga xush kelibsiz, {name}!\n\n🪙 Balansingiz: <b>{tokens} Token</b>\n🎁 32 ta keys, 3–4 kishilik Keys Battle va afsonaviy kartalar sizni kutmoqda!",
        "open_btn": "⚽ PackRush o'yinini ochish",
        "menu_play": "⚽ O'yinni ochish (Mini App)",
        "menu_profile": "👤 Profilim",
        "menu_ref": "👥 Do'stlarni taklif qilish",
        "menu_lang": "🌐 Tilni o'zgartirish (UZ/RU/EN)",
        "lang_set": "✅ Bot tili <b>O'zbekcha</b>ga o'zgartirildi!",
    },
    "ru": {
        "welcome": "⚽ Добро пожаловать в <b>PackRush — eFootball</b>, {name}!\n\n🪙 Ваш баланс: <b>{tokens} Токенов</b>\n🎁 32 кейса, Keys Battle на 3–4 игрока и легендарные карточки ждут вас!",
        "open_btn": "⚽ Открыть PackRush",
        "menu_play": "⚽ Играть (Mini App)",
        "menu_profile": "👤 Мой профиль",
        "menu_ref": "👥 Пригласить друзей",
        "menu_lang": "🌐 Сменить язык (UZ/RU/EN)",
        "lang_set": "✅ Язык бота переключен на <b>Русский</b>!",
    },
    "en": {
        "welcome": "⚽ Welcome to <b>PackRush — eFootball</b>, {name}!\n\n🪙 Your Balance: <b>{tokens} Tokens</b>\n🎁 32 cases, 3–4 player Keys Battle & legendary cards await you!",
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


@dp.message(F.text.in_(["🌐 Tilni o'zgartirish (UZ/RU/EN)", "🌐 Сменить язык (UZ/RU/EN)", "🌐 Change Language (UZ/RU/EN)"]))
async def choose_lang_msg(message: types.Message):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="setlang:uz"),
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


@dp.message(F.text.in_(["👥 Do'stlarni taklif qilish", "👥 Пригласить друзей", "👥 Invite Friends"]))
async def bot_ref(message: types.Message):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start={message.from_user.id}"
    await message.answer(
        f"👥 Har bir taklif qilingan do'st uchun <b>+250 Token</b> olasiz!\n\n🔗 Havolangiz:\n<code>{link}</code>",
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
        f"✅ Xabar <b>{sent}</b> ta foydalanuvchiga yuborildi!\n🗑 O'chirish uchun: <code>/del_last</code>",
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
            await message.answer("❌ O'chirish uchun yuborilgan umumiy xabar topilmadi.")
            return
        msgs = await conn.fetch("SELECT chat_id, message_id FROM broadcast_messages WHERE broadcast_id = $1", last_b)
    status_msg = await message.answer(f"🗑 {len(msgs)} ta chatdan xabar o'chirilmoqda...")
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
    await status_msg.edit_text(f"✅ Oxirgi umumiy xabar <b>{deleted}</b> ta chatdan o'chirildi!", parse_mode="HTML")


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


def build_mini_app_html() -> str:
    cases_json = json.dumps(list(CASES.values()), ensure_ascii=False)
    players_json = json.dumps(ALL_PLAYERS, ensure_ascii=False)
    packages_json = json.dumps(TOKEN_PACKAGES, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>PackRush — eFootball Arena</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Rajdhani:wght@600;700;800&family=Inter:wght@500;600;700;800&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #050a18;
      --card: rgba(14, 24, 52, 0.9);
      --border: rgba(56, 189, 248, 0.22);
      --cyan: #38bdf8;
      --gold: #facc15;
      --pink: #ec4899;
      --green: #10b981;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; user-select: none; }}
    body {{
      font-family: 'Inter', sans-serif;
      background: radial-gradient(circle at 50% -10%, #102a6b 0%, #050a18 55%);
      color: #f8fafc;
      min-height: 100vh;
      padding-bottom: 35px;
    }}
    .live-strip {{
      display: flex; align-items: center; background: #080f24;
      border-bottom: 1px solid var(--border); padding: 6px 0; overflow: hidden;
    }}
    .live-badge {{
      background: #080f24; padding: 4px 10px; font-family: 'Rajdhani', sans-serif;
      font-weight: 800; font-size: 12px; color: #10b981; display: flex; align-items: center; gap: 5px; z-index: 3;
    }}
    .live-badge i {{ width: 7px; height: 7px; border-radius: 50%; background: #10b981; box-shadow: 0 0 8px #10b981; }}
    .ticker-move {{ display: flex; gap: 8px; white-space: nowrap; animation: scrollLeft 30s linear infinite; }}
    @keyframes scrollLeft {{ 0% {{ transform: translateX(0); }} 100% {{ transform: translateX(-50%); }} }}
    .live-card {{
      display: inline-flex; align-items: center; gap: 7px;
      background: rgba(255, 255, 255, 0.06); border-left: 3px solid var(--gold);
      padding: 4px 10px; border-radius: 7px; font-size: 11px;
    }}
    .live-card b {{ font-family: 'Rajdhani', sans-serif; color: var(--gold); font-size: 14px; }}
    .topbar {{
      display: flex; justify-content: space-between; align-items: center;
      padding: 10px 12px; background: rgba(9, 16, 38, 0.92);
      border-bottom: 1px solid var(--border); gap: 8px;
    }}
    .logo {{ font-family: 'Rajdhani', sans-serif; font-size: 20px; font-weight: 800; }}
    .logo span {{ color: var(--gold); }}
    .right-controls {{ display: flex; align-items: center; gap: 6px; }}
    .lang-switch {{ display: flex; background: #0d1736; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }}
    .lang-btn {{ background: none; border: none; color: #94a3b8; font-size: 10px; font-weight: 800; padding: 5px 6px; cursor: pointer; }}
    .lang-btn.active {{ background: var(--cyan); color: #04091a; }}
    .wallet-box {{
      display: flex; align-items: center; gap: 6px; background: #0d1736;
      border: 1px solid rgba(250, 204, 21, 0.45); padding: 4px 6px 4px 10px;
      border-radius: 10px; font-family: 'Rajdhani', sans-serif; font-weight: 800; font-size: 16px; color: var(--gold);
    }}
    .btn-plus {{
      width: 24px; height: 24px; border-radius: 7px; border: none; background: var(--green);
      color: #032215; font-weight: 900; font-size: 17px; cursor: pointer;
    }}
    .main-nav {{
      display: flex; gap: 6px; padding: 10px 12px; overflow-x: auto;
      background: rgba(7, 13, 32, 0.85); border-bottom: 1px solid var(--border);
    }}
    .main-nav::-webkit-scrollbar {{ display: none; }}
    .nav-pill {{
      white-space: nowrap; padding: 8px 13px; border-radius: 10px;
      border: 1px solid rgba(255,255,255,0.08); background: #0e1836;
      color: #94a3b8; font-size: 12px; font-weight: 700; cursor: pointer;
    }}
    .nav-pill.active {{
      background: linear-gradient(90deg, #0284c7, #2563eb); color: #fff;
      border-color: var(--cyan); box-shadow: 0 0 14px rgba(56, 189, 248, 0.35);
    }}
    .container {{ padding: 14px 12px; max-width: 640px; margin: 0 auto; }}
    .section {{ display: none; }}
    .section.active {{ display: block; }}
    .cases-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
    .case-card {{
      background: linear-gradient(155deg, #111f47 0%, #091128 100%);
      border: 1px solid rgba(56, 189, 248, 0.25); border-radius: 15px;
      padding: 12px; text-align: center; cursor: pointer;
    }}
    .case-card:active {{ transform: scale(0.96); }}
    .case-card.vip {{
      border-color: rgba(250, 204, 21, 0.6);
      background: linear-gradient(155deg, #3b1245 0%, #10193d 60%, #3d2c07 100%);
    }}
    .case-emoji {{ font-size: 36px; margin: 4px 0; }}
    .case-name {{ font-family: 'Rajdhani', sans-serif; font-size: 16px; font-weight: 800; color: #fff; }}
    .case-sub {{ font-size: 11px; color: #8ba3d4; margin-bottom: 8px; }}
    .case-price {{
      display: inline-block; background: rgba(250, 204, 21, 0.16);
      border: 1px solid rgba(250, 204, 21, 0.45); color: var(--gold);
      font-family: 'Rajdhani', sans-serif; font-weight: 800; font-size: 14px;
      padding: 4px 12px; border-radius: 8px;
    }}
    .battle-box {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 16px; }}
    .form-label {{ font-size: 12px; color: #94a3b8; margin: 10px 0 6px; display: block; font-weight: 700; }}
    select, input[type="text"] {{
      width: 100%; padding: 11px 12px; border-radius: 10px; border: 1px solid #283b6b;
      background: #081026; color: #fff; font-size: 13px; outline: none;
    }}
    .seats-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 14px; }}
    .seat-btn {{
      padding: 10px; border-radius: 10px; border: 1px solid #283b6b;
      background: #081026; color: #cbd5e1; font-weight: 800; cursor: pointer;
    }}
    .seat-btn.active {{ background: var(--gold); color: #050a18; border-color: var(--gold); }}
    .btn-action {{
      width: 100%; padding: 13px; border: none; border-radius: 12px;
      font-family: 'Rajdhani', sans-serif; font-size: 16px; font-weight: 800;
      text-transform: uppercase; cursor: pointer;
      background: linear-gradient(90deg, #facc15, #f59e0b); color: #050a18;
    }}
    .battle-arena {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 16px; }}
    .battle-slot {{ background: #081026; border: 1.5px solid #243663; border-radius: 14px; padding: 12px; text-align: center; }}
    .battle-slot.winner {{ border-color: var(--gold); box-shadow: 0 0 20px rgba(250, 204, 21, 0.35); }}
    .task-item {{
      display: flex; justify-content: space-between; align-items: center;
      background: var(--card); border: 1px solid var(--border);
      border-radius: 14px; padding: 13px; margin-bottom: 10px; gap: 10px;
    }}
    .task-reward {{ color: var(--green); font-size: 12px; font-weight: 800; margin-top: 3px; }}
    .btn-small {{
      padding: 8px 14px; border: none; border-radius: 9px; font-weight: 800;
      font-size: 12px; cursor: pointer; background: var(--cyan); color: #04091a;
    }}
    .btn-small:disabled {{ opacity: 0.45; }}
    .sub-tabs {{ display: flex; gap: 8px; margin-bottom: 12px; }}
    .sub-tab {{
      flex: 1; padding: 9px; border-radius: 10px; border: 1px solid var(--border);
      background: #0b1430; color: #94a3b8; font-weight: 800; font-size: 12px; cursor: pointer;
    }}
    .sub-tab.active {{ background: var(--cyan); color: #04091a; }}
    .players-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
    .p-card {{
      background: linear-gradient(160deg, #12214a 0%, #080f24 100%);
      border: 1.5px solid #28407a; border-radius: 14px; padding: 12px;
    }}
    .p-ovr {{ font-family: 'Rajdhani', sans-serif; font-size: 28px; font-weight: 800; line-height: 1; color: var(--gold); }}
    .p-pos {{ font-size: 11px; font-weight: 800; color: var(--cyan); }}
    .p-name {{ font-size: 13px; font-weight: 800; margin: 6px 0; }}
    .p-val {{ font-size: 12px; color: var(--green); font-weight: 700; margin-bottom: 8px; }}
    .btn-sell {{
      width: 100%; padding: 7px; border-radius: 8px; background: rgba(16, 185, 129, 0.2);
      border: 1px solid var(--green); color: #34d399; font-weight: 800; font-size: 11px; cursor: pointer;
    }}
    .modal {{
      display: none; position: fixed; inset: 0; background: rgba(3, 6, 16, 0.92);
      z-index: 100; align-items: center; justify-content: center; padding: 14px;
    }}
    .modal.open {{ display: flex; }}
    .modal-box {{
      background: #0d1736; border: 1px solid var(--cyan); border-radius: 20px;
      width: 100%; max-width: 440px; padding: 18px; text-align: center; max-height: 90vh; overflow-y: auto;
    }}
    .roulette-wrap {{
      position: relative; height: 125px; background: #060b1c; border: 2px solid #233666;
      border-radius: 14px; overflow: hidden; margin: 14px 0;
    }}
    .pointer {{ position: absolute; top: 0; bottom: 0; left: 50%; width: 3px; background: var(--gold); z-index: 5; }}
    .tape {{ display: flex; height: 100%; align-items: center; will-change: transform; }}
    .r-item {{
      min-width: 106px; height: 102px; margin: 0 4px; background: #111e42;
      border-radius: 10px; padding: 8px; display: flex; flex-direction: column;
      justify-content: space-between; border-bottom: 4px solid var(--gold);
    }}
    .pkg-card {{
      display: flex; justify-content: space-between; align-items: center;
      background: #081026; border: 1px solid #263b70; border-radius: 12px; padding: 12px; margin-bottom: 8px; text-align: left;
    }}
  </style>
</head>
<body>
  <div class="live-strip">
    <div class="live-badge"><i></i>LIVE</div>
    <div class="ticker-move" id="live-ticker"></div>
  </div>
  <div class="topbar">
    <div class="logo">PACK<span>RUSH</span></div>
    <div class="right-controls">
      <div class="lang-switch">
        <button class="lang-btn active" onclick="setLang('uz', this)">UZB</button>
        <button class="lang-btn" onclick="setLang('ru', this)">RUS</button>
        <button class="lang-btn" onclick="setLang('en', this)">ENG</button>
      </div>
      <div class="wallet-box">
        <span>🪙 <span id="tokens">1000</span></span>
        <button class="btn-plus" onclick="openShop()">+</button>
      </div>
    </div>
  </div>
  <div class="main-nav">
    <button class="nav-pill active" onclick="switchTab('cases', this)" data-i18n="nav_cases">📦 Keyslar (32)</button>
    <button class="nav-pill" onclick="switchTab('battle', this)" data-i18n="nav_battle">⚔️ Keys Battle</button>
    <button class="nav-pill" onclick="switchTab('bonus', this)" data-i18n="nav_bonus">🎁 Bonuslar</button>
    <button class="nav-pill" onclick="switchTab('myplayers', this)" data-i18n="nav_my">⚽ O'yinchilarim</button>
    <button class="nav-pill" onclick="switchTab('catalog', this)" data-i18n="nav_cat">🃏 O'yinchilar</button>
  </div>
  <div class="container">
    <div class="section active" id="sec-cases">
      <div class="cases-grid" id="cases-grid"></div>
    </div>
    <div class="section" id="sec-battle">
      <div class="battle-box">
        <h3 style="font-family:'Rajdhani',sans-serif;font-size:20px;color:var(--gold);" data-i18n="battle_title">⚔️ KEYS BATTLE (2–4 O'yinchi)</h3>
        <p style="font-size:12px;color:#94a3b8;margin-top:4px;" data-i18n="battle_desc">Keys tanlang va xona oching. Eng qimmat o'yinchi tushgan ishtirokchi barcha tushgan o'yinchilarni yutib oladi!</p>
        <label class="form-label" data-i18n="choose_case">Keysni tanlang:</label>
        <select id="battle-case-select"></select>
        <label class="form-label" data-i18n="choose_seats">O'yinchilar soni (max 4):</label>
        <div class="seats-row">
          <button class="seat-btn" onclick="selectSeats(2, this)">2 Kishi</button>
          <button class="seat-btn active" onclick="selectSeats(3, this)">3 Kishi</button>
          <button class="seat-btn" onclick="selectSeats(4, this)">4 Kishi</button>
        </div>
        <button class="btn-action" id="btn-start-battle" onclick="startBattle()" data-i18n="start_battle">⚔️ Xona ochish va Battle boshlash</button>
        <div class="battle-arena" id="battle-arena"></div>
      </div>
    </div>
    <div class="section" id="sec-bonus">
      <div class="task-item">
        <div>
          <b data-i18n="t_daily">📅 Kunlik kirish bonusi</b>
          <div class="task-reward">+150 Token / 24h</div>
        </div>
        <button class="btn-small" onclick="claimTask('daily')" data-i18n="btn_claim">Olish</button>
      </div>
      <div class="task-item">
        <div>
          <b data-i18n="t_bio">📝 Telegram Bio'ga bot havolasini qo'yish</b>
          <div class="task-reward">+300 Token (Bir martalik)</div>
        </div>
        <button class="btn-small" id="btn-bio" onclick="claimTask('bio')" data-i18n="btn_check">Tekshirish</button>
      </div>
      <div class="task-item">
        <div>
          <b data-i18n="t_sub">📢 Homiy kanalga obuna bo'lish</b>
          <div class="task-reward">+200 Token</div>
        </div>
        <button class="btn-small" id="btn-sub" onclick="claimTask('sub')" data-i18n="btn_check">Tekshirish</button>
      </div>
      <div class="task-item">
        <div>
          <b data-i18n="t_ref">👥 Do'stni taklif qilish</b>
          <div class="task-reward">+250 Token • Do'stlar: <span id="ref-count">0</span></div>
        </div>
        <button class="btn-small" onclick="copyRef()" data-i18n="btn_copy">Havola</button>
      </div>
      <div class="battle-box" style="margin-top:12px;">
        <b style="font-size:13px;" data-i18n="promo_title">🎟 Promokod kiritish:</b>
        <div style="display:flex;gap:8px;margin-top:8px;">
          <input type="text" id="promo-input" placeholder="KODNI YOZING..." />
          <button class="btn-small" onclick="applyPromo()">OK</button>
        </div>
      </div>
    </div>
    <div class="section" id="sec-myplayers">
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchMySub('active', this)">✅ Mavjud (<span id="cnt-active">0</span>)</button>
        <button class="sub-tab" onclick="switchMySub('sold', this)">💰 Sotilgan (<span id="cnt-sold">0</span>)</button>
      </div>
      <div class="players-grid" id="my-players-grid"></div>
    </div>
    <div class="section" id="sec-catalog">
      <input type="text" id="search-player" oninput="filterCatalog()" placeholder="🔍 Futbolchi ismini yozing (Messi, Yamal, Husanov...)" style="margin-bottom:12px;" />
      <div class="players-grid" id="catalog-grid"></div>
    </div>
  </div>
  <div class="modal" id="case-modal">
    <div class="modal-box">
      <h3 id="m-case-title" style="font-family:'Rajdhani',sans-serif;font-size:22px;color:var(--gold);">Keys</h3>
      <div class="roulette-wrap" id="r-box">
        <div class="pointer"></div>
        <div class="tape" id="r-tape"></div>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn-action" id="btn-spin" onclick="spinCase()">Ochish</button>
        <button class="btn-small" style="background:#1e293b;color:#fff;" onclick="closeModal('case-modal')">✕</button>
      </div>
      <div style="font-size:11px;color:#94a3b8;margin:12px 0 6px;">Keys ichidagi futbolchilar:</div>
      <div id="m-case-drops" style="display:flex;flex-wrap:wrap;gap:6px;justify-content:center;"></div>
    </div>
  </div>
  <div class="modal" id="shop-modal">
    <div class="modal-box">
      <h3 style="font-family:'Rajdhani',sans-serif;font-size:22px;color:var(--gold);margin-bottom:10px;" data-i18n="shop_title">🪙 Token Sotib Olish</h3>
      <div id="packages-list"></div>
      <button class="btn-small" style="width:100%;margin-top:8px;background:#1e293b;color:#fff;padding:10px;" onclick="closeModal('shop-modal')">Yopish</button>
    </div>
  </div>
  <script>
    var tg = window.Telegram && window.Telegram.WebApp;
    if (tg) {{ tg.ready(); tg.expand(); }}
    var user = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : {{ id: 123456789, first_name: "Manager", username: "player" }};
    var allCases = {cases_json};
    var allPlayers = {players_json};
    var allPackages = {packages_json};
    var currentLang = "uz";
    var myActive = [];
    var mySold = [];
    var currentMyTab = "active";
    var selectedCaseId = null;
    var battleSeats = 3;
    var botUsername = "packrush_bot";

    var I18N = {{
      uz: {{
        nav_cases: "📦 Keyslar (32)", nav_battle: "⚔️ Keys Battle", nav_bonus: "🎁 Bonuslar",
        nav_my: "⚽ O'yinchilarim", nav_cat: "🃏 O'yinchilar",
        battle_title: "⚔️ KEYS BATTLE (2–4 O'yinchi)",
        battle_desc: "Keys tanlang va xona oching. Eng qimmat o'yinchi tushgan ishtirokchi barcha tushgan o'yinchilarni yutib oladi!",
        choose_case: "Keysni tanlang:", choose_seats: "O'yinchilar soni (max 4):",
        start_battle: "⚔️ Xona ochish va Battle boshlash",
        t_daily: "📅 Kunlik kirish bonusi", t_bio: "📝 Telegram Bio'ga bot havolasini qo'yish",
        t_sub: "📢 Homiy kanalga obuna bo'lish", t_ref: "👥 Do'stni taklif qilish",
        btn_claim: "Olish", btn_check: "Tekshirish", btn_copy: "Havola",
        promo_title: "🎟 Promokod kiritish:", shop_title: "🪙 Token Sotib Olish"
      }},
      ru: {{
        nav_cases: "📦 Кейсы (32)", nav_battle: "⚔️ Keys Battle", nav_bonus: "🎁 Бонусы",
        nav_my: "⚽ Мои игроки", nav_cat: "🃏 Игроки",
        battle_title: "⚔️ KEYS BATTLE (2–4 Игрока)",
        battle_desc: "Выберите кейс и создайте комнату. Игрок с самой дорогой карточкой забирает всех выпавших игроков!",
        choose_case: "Выберите кейс:", choose_seats: "Количество игроков (макс 4):",
        start_battle: "⚔️ Создать комнату и начать Battle",
        t_daily: "📅 Ежедневный бонус", t_bio: "📝 Ссылка на бота в Bio Telegram",
        t_sub: "📢 Подписка на канал спонсора", t_ref: "👥 Пригласить друга",
        btn_claim: "Забрать", btn_check: "Проверить", btn_copy: "Ссылка",
        promo_title: "🎟 Ввести промокод:", shop_title: "🪙 Купить Токены"
      }},
      en: {{
        nav_cases: "📦 Cases (32)", nav_battle: "⚔️ Keys Battle", nav_bonus: "🎁 Bonuses",
        nav_my: "⚽ My Players", nav_cat: "🃏 Players",
        battle_title: "⚔️ KEYS BATTLE (2–4 Players)",
        battle_desc: "Pick a case and open a room. The player who pulls the highest value card wins all dropped players!",
        choose_case: "Choose a case:", choose_seats: "Number of players (max 4):",
        start_battle: "⚔️ Create Room & Start Battle",
        t_daily: "📅 Daily Login Bonus", t_bio: "📝 Put bot link in Telegram Bio",
        t_sub: "📢 Subscribe to Sponsor Channel", t_ref: "👥 Invite a Friend",
        btn_claim: "Claim", btn_check: "Verify", btn_copy: "Link",
        promo_title: "🎟 Enter Promo Code:", shop_title: "🪙 Buy Tokens"
      }}
    }};

    function setLang(lang, btn) {{
      currentLang = lang;
      document.querySelectorAll(".lang-btn").forEach(function(b) {{ b.classList.remove("active"); }});
      btn.classList.add("active");
      var dict = I18N[lang];
      document.querySelectorAll("[data-i18n]").forEach(function(el) {{
        var k = el.getAttribute("data-i18n");
        if (dict[k]) el.innerText = dict[k];
      }});
      fetch("/api/set-lang", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, lang: lang }})
      }}).catch(function() {{}});
    }}

    function switchTab(name, btn) {{
      document.querySelectorAll(".section").forEach(function(s) {{ s.classList.remove("active"); }});
      document.querySelectorAll(".nav-pill").forEach(function(p) {{ p.classList.remove("active"); }});
      document.getElementById("sec-" + name).classList.add("active");
      btn.classList.add("active");
    }}

    function switchMySub(status, btn) {{
      currentMyTab = status;
      document.querySelectorAll(".sub-tab").forEach(function(t) {{ t.classList.remove("active"); }});
      btn.classList.add("active");
      renderMyPlayers();
    }}

    function selectSeats(n, btn) {{
      battleSeats = n;
      document.querySelectorAll(".seat-btn").forEach(function(b) {{ b.classList.remove("active"); }});
      btn.classList.add("active");
    }}

    function renderLiveTicker() {{
      var sample = allPlayers.slice(0, 12).concat(allPlayers.slice(0, 12));
      document.getElementById("live-ticker").innerHTML = sample.map(function(p) {{
        return '<div class="live-card" style="border-left-color:' + p.color + '"><b>' + p.ovr + '</b> <span>' + p.name + '</span> <span style="color:#38bdf8;">' + p.value + ' 🪙</span></div>';
      }}).join("");
    }}

    function renderCases() {{
      document.getElementById("cases-grid").innerHTML = allCases.map(function(c, idx) {{
        var cls = idx >= 24 ? "case-card vip" : "case-card";
        return '<div class="' + cls + '" onclick="openCaseModal(\'' + c.id + '\')"><div class="case-emoji">' + c.emoji + '</div><div class="case-name">' + c.title + '</div><div class="case-sub">' + c.sub + '</div><div class="case-price">🪙 ' + c.price + '</div></div>';
      }}).join("");
    }}

    function renderBattleSelect() {{
      document.getElementById("battle-case-select").innerHTML = allCases.map(function(c) {{
        return '<option value="' + c.id + '">' + c.emoji + ' ' + c.title + ' — ' + c.price + ' Token</option>';
      }}).join("");
    }}

    function renderCatalog(list) {{
      document.getElementById("catalog-grid").innerHTML = list.map(function(p) {{
        return '<div class="p-card" style="border-color:' + p.color + '"><div style="display:flex;justify-content:space-between;align-items:center;"><span class="p-ovr" style="color:' + p.color + '">' + p.ovr + '</span><span class="p-pos">' + p.pos + ' • ' + p.rarity + '</span></div><div class="p-name">' + p.name + '</div><div class="p-val">Qiymati: ' + p.value + ' 🪙</div></div>';
      }}).join("");
    }}

    function filterCatalog() {{
      var q = document.getElementById("search-player").value.toLowerCase().trim();
      renderCatalog(allPlayers.filter(function(p) {{
        return p.name.toLowerCase().indexOf(q) !== -1 || p.pos.toLowerCase().indexOf(q) !== -1;
      }}));
    }}

    function renderMyPlayers() {{
      document.getElementById("cnt-active").innerText = myActive.length;
      document.getElementById("cnt-sold").innerText = mySold.length;
      var list = currentMyTab === "active" ? myActive : mySold;
      if (!list.length) {{
        document.getElementById("my-players-grid").innerHTML = '<p style="grid-column:span 2;text-align:center;color:#64748b;padding:24px;">Bu bo\'limda hozircha o\'yinchilar yo\'q</p>';
        return;
      }}
      document.getElementById("my-players-grid").innerHTML = list.map(function(p) {{
        var actionBtn = currentMyTab === "active"
          ? '<button class="btn-sell" onclick="sellPlayer(' + p.id + ', ' + p.value + ')">Sotish (+' + p.value + ' 🪙)</button>'
          : '<div style="font-size:11px;color:#94a3b8;text-align:center;">Sotilgan</div>';
        return '<div class="p-card" style="border-color:' + p.color + '"><div style="display:flex;justify-content:space-between;"><span class="p-ovr" style="color:' + p.color + '">' + p.ovr + '</span><span class="p-pos">' + p.pos + '</span></div><div class="p-name">' + p.player_name + '</div><div class="p-val">' + p.value + ' 🪙</div>' + actionBtn + '</div>';
      }}).join("");
    }}

    function renderPackages() {{
      document.getElementById("packages-list").innerHTML = allPackages.map(function(pkg) {{
        return '<div class="pkg-card"><div><b style="color:var(--gold);font-size:16px;">🪙 ' + pkg.tokens + ' Token</b><div style="font-size:11px;color:#38bdf8;">' + pkg.tag + '</div></div><button class="btn-small" onclick="alert(\'To\\\'lov uchun admin bilan bog\\\'laning: ' + pkg.price_uzs + '\')">' + pkg.price_uzs + '</button></div>';
      }}).join("");
    }}

    renderLiveTicker();
    renderCases();
    renderBattleSelect();
    renderCatalog(allPlayers);
    renderMyPlayers();
    renderPackages();

    function syncUser() {{
      fetch("/api/bootstrap/" + user.id + "?username=" + encodeURIComponent(user.username || "") + "&first_name=" + encodeURIComponent(user.first_name || "Manager"))
        .then(function(res) {{ return res.ok ? res.json() : null; }})
        .then(function(data) {{
          if (!data) return;
          botUsername = data.bot_username || "packrush_bot";
          document.getElementById("tokens").innerText = data.user.tokens;
          document.getElementById("ref-count").innerText = data.user.ref_count;
          if (data.user.bio_claimed) document.getElementById("btn-bio").disabled = true;
          if (data.user.sub_claimed) document.getElementById("btn-sub").disabled = true;
          myActive = data.active_players || [];
          mySold = data.sold_players || [];
          renderMyPlayers();
        }}).catch(function() {{}});
    }}
    syncUser();

    function openShop() {{ document.getElementById("shop-modal").classList.add("open"); }}
    function closeModal(id) {{ document.getElementById(id).classList.remove("open"); }}

    function openCaseModal(cid) {{
      selectedCaseId = cid;
      var c = allCases.find(function(x) {{ return x.id === cid; }});
      document.getElementById("m-case-title").innerText = c.emoji + " " + c.title + " (" + c.price + " 🪙)";
      document.getElementById("m-case-drops").innerHTML = c.cards.map(function(p) {{
        return '<span style="font-size:11px;background:#081026;border:1px solid ' + p.color + ';padding:3px 7px;border-radius:6px;"><b>' + p.ovr + '</b> ' + p.name + ' (' + p.value + '🪙)</span>';
      }}).join("");
      var tape = document.getElementById("r-tape");
      tape.style.transition = "none";
      tape.style.transform = "translateX(0px)";
      var preview = [];
      for (var i = 0; i < 12; i++) {{
        var p = c.cards[i % c.cards.length];
        preview.push('<div class="r-item" style="border-bottom-color:' + p.color + '"><b style="color:' + p.color + ';font-size:20px;">' + p.ovr + '</b><span style="font-size:10px;">' + p.name + '</span></div>');
      }}
      tape.innerHTML = preview.join("");
      document.getElementById("case-modal").classList.add("open");
    }}

    function spinCase() {{
      var btn = document.getElementById("btn-spin");
      btn.disabled = true;
      fetch("/api/open-case", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, case_id: selectedCaseId }})
      }}).then(function(res) {{
        return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
      }}).then(function(resp) {{
        if (!resp.ok) {{
          alert(resp.data.detail || "Xatolik");
          btn.disabled = false;
          return;
        }}
        var data = resp.data;
        var c = allCases.find(function(x) {{ return x.id === selectedCaseId; }});
        var tape = document.getElementById("r-tape");
        var winIdx = 32;
        var items = [];
        for (var i = 0; i < 40; i++) {{
          var p = (i === winIdx) ? data.won_player : c.cards[Math.floor(Math.random() * c.cards.length)];
          items.push('<div class="r-item" style="border-bottom-color:' + p.color + '"><b style="color:' + p.color + ';font-size:20px;">' + p.ovr + '</b><span style="font-size:10px;">' + p.name + '</span></div>');
        }}
        tape.style.transition = "none";
        tape.style.transform = "translateX(0px)";
        tape.innerHTML = items.join("");
        void tape.offsetWidth;
        var boxW = document.getElementById("r-box").offsetWidth;
        var targetX = -(winIdx * 114 - boxW / 2 + 57);
        tape.style.transition = "transform 3.6s cubic-bezier(0.1, 0.85, 0.15, 1)";
        tape.style.transform = "translateX(" + targetX + "px)";
        setTimeout(function() {{
          document.getElementById("tokens").innerText = data.new_tokens;
          myActive.unshift(data.saved_row);
          renderMyPlayers();
          alert("🎉 Tabriklaymiz! Sizga " + data.won_player.name + " (" + data.won_player.ovr + " OVR • " + data.won_player.value + " 🪙) tushdi!");
          btn.disabled = false;
        }}, 3700);
      }}).catch(function() {{ btn.disabled = false; }});
    }}

    function startBattle() {{
      var cid = document.getElementById("battle-case-select").value;
      var btn = document.getElementById("btn-start-battle");
      btn.disabled = true;
      fetch("/api/battle", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, case_id: cid, seats: battleSeats }})
      }}).then(function(res) {{
        return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
      }}).then(function(resp) {{
        btn.disabled = false;
        if (!resp.ok) {{ alert(resp.data.detail || "Xatolik"); return; }}
        var data = resp.data;
        document.getElementById("tokens").innerText = data.new_tokens;
        document.getElementById("battle-arena").innerHTML = data.participants.map(function(pt) {{
          var cls = pt.is_winner ? "battle-slot winner" : "battle-slot";
          var crown = pt.is_winner ? " 👑 G'OLIB" : "";
          var col = pt.is_winner ? "var(--gold)" : "#94a3b8";
          return '<div class="' + cls + '"><div style="font-size:12px;font-weight:800;color:' + col + ';">' + pt.name + crown + '</div><div style="font-family:\'Rajdhani\',sans-serif;font-size:26px;font-weight:800;color:' + pt.card.color + ';margin:4px 0;">' + pt.card.ovr + '</div><div style="font-size:12px;font-weight:700;">' + pt.card.name + '</div><div style="font-size:11px;color:var(--green);margin-top:3px;">' + pt.card.value + ' 🪙</div></div>';
        }}).join("");
        if (data.user_won) {{
          myActive = data.added_rows.concat(myActive);
          renderMyPlayers();
          alert("🏆 G'ALABA! Barcha " + battleSeats + " ta o'yinchi sizning O'yinchilarim bo'limingizga qo'shildi!");
        }} else {{
          alert("😔 Bu safar raqib qimmatroq karta tortdi. Yana urinib ko'ring!");
        }}
      }}).catch(function() {{ btn.disabled = false; }});
    }}

    function sellPlayer(rowId, val) {{
      fetch("/api/sell-player", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, row_id: rowId }})
      }}).then(function(res) {{
        return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
      }}).then(function(resp) {{
        if (!resp.ok) return alert(resp.data.detail);
        document.getElementById("tokens").innerText = resp.data.new_tokens;
        var idx = myActive.findIndex(function(x) {{ return x.id === rowId; }});
        if (idx > -1) {{
          var item = myActive.splice(idx, 1)[0];
          mySold.unshift(item);
          renderMyPlayers();
        }}
      }});
    }}

    function claimTask(type) {{
      fetch("/api/claim-task", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, task_type: type }})
      }}).then(function(res) {{
        return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
      }}).then(function(resp) {{
        if (!resp.ok) return alert(resp.data.detail);
        document.getElementById("tokens").innerText = resp.data.new_tokens;
        alert("✅ +" + resp.data.reward + " Token qo'shildi!");
        syncUser();
      }});
    }}

    function applyPromo() {{
      var code = document.getElementById("promo-input").value.trim();
      if (!code) return;
      fetch("/api/promo", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ user_id: user.id, code: code }})
      }}).then(function(res) {{
        return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
      }}).then(function(resp) {{
        if (!resp.ok) return alert(resp.data.detail);
        document.getElementById("tokens").innerText = resp.data.new_tokens;
        document.getElementById("promo-input").value = "";
        alert("🎉 Promokod faollashtirildi: +" + resp.data.reward + " Token!");
      }});
    }}

    function copyRef() {{
      var link = "https://t.me/" + botUsername + "?start=" + user.id;
      if (navigator.clipboard) navigator.clipboard.writeText(link);
      alert("🔗 Referal havolangiz nusxalandi:\n" + link);
    }}
  </script>
</body>
</html>"""


MINI_APP_HTML = build_mini_app_html()


class LangReq(BaseModel):
    user_id: int
    lang: str


class OpenCaseReq(BaseModel):
    user_id: int
    case_id: str


class BattleReq(BaseModel):
    user_id: int
    case_id: str
    seats: int = 3


class SellReq(BaseModel):
    user_id: int
    row_id: int


class TaskReq(BaseModel):
    user_id: int
    task_type: str


class PromoReq(BaseModel):
    user_id: int
    code: str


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
async def health():
    return {"status": "PackRush 24/7 OK"}


@app.get("/app", response_class=HTMLResponse)
async def serve_app():
    return MINI_APP_HTML


@app.get("/api/bootstrap/{user_id}")
async def bootstrap(user_id: int, username: str = "", first_name: str = "Manager"):
    user = await get_or_create_user(user_id, username, first_name)
    active_players, sold_players = [], []
    if db_pool:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM user_players WHERE user_id = $1 ORDER BY id DESC LIMIT 200", user_id)
            for r in rows:
                d = dict(r)
                d.pop("created_at", None)
                if d["status"] == "active":
                    active_players.append(d)
                else:
                    sold_players.append(d)
    me = await bot.get_me() if BOT_TOKEN else None
    user.pop("created_at", None)
    return {
        "user": user,
        "bot_username": me.username if me else "packrush_bot",
        "active_players": active_players,
        "sold_players": sold_players,
    }


@app.post("/api/set-lang")
async def api_set_lang(req: LangReq):
    if db_pool and req.lang in ("uz", "ru", "en"):
        async with db_pool.acquire() as conn:
            await conn.execute("UPDATE users SET lang = $1 WHERE user_id = $2", req.lang, req.user_id)
    return {"ok": True}


@app.post("/api/open-case")
async def api_open_case(req: OpenCaseReq):
    case = CASES.get(req.case_id)
    if not case:
        raise HTTPException(404, "Keys topilmadi")
    won = random.choices(case["cards"], weights=[c["weight"] for c in case["cards"]], k=1)[0]
    if not db_pool:
        return {"new_tokens": 900, "won_player": won, "saved_row": {"id": 1, "player_name": won["name"], **won}}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            u = await conn.fetchrow("SELECT tokens FROM users WHERE user_id = $1 FOR UPDATE", req.user_id)
            if not u or (u["tokens"] or 0) < case["price"]:
                raise HTTPException(400, "Token yetarli emas! Bonuslar orqali bepul token oling.")
            new_tokens = u["tokens"] - case["price"]
            await conn.execute("UPDATE users SET tokens = $1 WHERE user_id = $2", new_tokens, req.user_id)
            saved = await conn.fetchrow(
                """
                INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color, status)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'active')
                RETURNING id, player_id, player_name, ovr, pos, rarity, value, color, status
                """,
                req.user_id, won["id"], won["name"], won["ovr"], won["pos"], won["rarity"], won["value"], won["color"],
            )
    return {"new_tokens": new_tokens, "won_player": won, "saved_row": dict(saved)}


@app.post("/api/battle")
async def api_battle(req: BattleReq):
    case = CASES.get(req.case_id)
    seats = max(2, min(4, req.seats))
    if not case:
        raise HTTPException(404, "Keys topilmadi")
    bot_names = ["Aziz_Pro", "Sardor_FC", "Bekzod_UZ", "Javohir_10"]
    random.shuffle(bot_names)
    participants = []
    for i in range(seats):
        card = random.choices(case["cards"], weights=[c["weight"] for c in case["cards"]], k=1)[0]
        participants.append({
            "name": "Siz (You)" if i == 0 else bot_names[i - 1],
            "is_user": i == 0,
            "card": card,
            "is_winner": False,
        })
    winner_idx = max(range(seats), key=lambda idx: (participants[idx]["card"]["value"], participants[idx]["card"]["ovr"]))
    participants[winner_idx]["is_winner"] = True
    user_won = (winner_idx == 0)
    if not db_pool:
        return {"new_tokens": 500, "participants": participants, "user_won": user_won, "added_rows": []}
    added_rows = []
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            u = await conn.fetchrow("SELECT tokens FROM users WHERE user_id = $1 FOR UPDATE", req.user_id)
            if not u or (u["tokens"] or 0) < case["price"]:
                raise HTTPException(400, "Battle uchun token yetarli emas!")
            new_tokens = u["tokens"] - case["price"]
            await conn.execute("UPDATE users SET tokens = $1 WHERE user_id = $2", new_tokens, req.user_id)
            if user_won:
                for pt in participants:
                    c = pt["card"]
                    row = await conn.fetchrow(
                        """
                        INSERT INTO user_players (user_id, player_id, player_name, ovr, pos, rarity, value, color, status)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'active')
                        RETURNING id, player_id, player_name, ovr, pos, rarity, value, color, status
                        """,
                        req.user_id, c["id"], c["name"], c["ovr"], c["pos"], c["rarity"], c["value"], c["color"],
                    )
                    added_rows.append(dict(row))
    return {"new_tokens": new_tokens, "participants": participants, "user_won": user_won, "added_rows": added_rows}


@app.post("/api/sell-player")
async def api_sell_player(req: SellReq):
    if not db_pool:
        return {"new_tokens": 1200}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            p = await conn.fetchrow(
                "SELECT * FROM user_players WHERE id = $1 AND user_id = $2 AND status = 'active' FOR UPDATE",
                req.row_id, req.user_id,
            )
            if not p:
                raise HTTPException(404, "O'yinchi topilmadi")
            await conn.execute("UPDATE user_players SET status = 'sold' WHERE id = $1", req.row_id)
            new_tokens = await conn.fetchval(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2 RETURNING tokens",
                p["value"], req.user_id,
            )
    return {"new_tokens": new_tokens}


@app.post("/api/claim-task")
async def api_claim_task(req: TaskReq):
    if not db_pool:
        return {"new_tokens": 1150, "reward": 150}
    now = int(time.time())
    async with db_pool.acquire() as conn:
        u = await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", req.user_id)
        if not u:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        if req.task_type == "daily":
            if now - (u["last_daily"] or 0) < 86400:
                raise HTTPException(400, "Kunlik bonusni 24 soatda bir marta olish mumkin!")
            reward = 150
            new_tokens = await conn.fetchval(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1, last_daily = $2 WHERE user_id = $3 RETURNING tokens",
                reward, now, req.user_id,
            )
        elif req.task_type == "bio":
            if u["bio_claimed"]:
                raise HTTPException(400, "Bio bonusi allaqachon olingan!")
            reward = 300
            new_tokens = await conn.fetchval(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1, bio_claimed = TRUE WHERE user_id = $2 RETURNING tokens",
                reward, req.user_id,
            )
        elif req.task_type == "sub":
            if u["sub_claimed"]:
                raise HTTPException(400, "Obuna bonusi allaqachon olingan!")
            reward = 200
            new_tokens = await conn.fetchval(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1, sub_claimed = TRUE WHERE user_id = $2 RETURNING tokens",
                reward, req.user_id,
            )
        else:
            raise HTTPException(400, "Noto'g'ri topshiriq")
    return {"new_tokens": new_tokens, "reward": reward}


@app.post("/api/promo")
async def api_promo(req: PromoReq):
    code = req.code.strip().upper()
    if not db_pool:
        return {"new_tokens": 1500, "reward": 500}
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            p = await conn.fetchrow("SELECT * FROM promo_codes WHERE code = $1 FOR UPDATE", code)
            if not p or p["uses_left"] <= 0:
                raise HTTPException(400, "Bunday promokod mavjud emas yoki limiti tugagan!")
            used = await conn.fetchval("SELECT 1 FROM promo_uses WHERE user_id = $1 AND code = $2", req.user_id, code)
            if used:
                raise HTTPException(400, "Siz bu promokoddan foydalangansiz!")
            await conn.execute("INSERT INTO promo_uses (user_id, code) VALUES ($1, $2)", req.user_id, code)
            await conn.execute("UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = $1", code)
            new_tokens = await conn.fetchval(
                "UPDATE users SET tokens = COALESCE(tokens, 0) + $1 WHERE user_id = $2 RETURNING tokens",
                p["reward"], req.user_id,
            )
    return {"new_tokens": new_tokens, "reward": p["reward"]}


if __name__ == "__main__":
    uvicorn.run("backend:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
