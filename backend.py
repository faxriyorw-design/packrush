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
SPONSOR_CHANNEL = os.getenv("SPONSOR_CHANNEL", "@efootball_arena")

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
    if not db_pool:
        return {
            "user_id": user_id,
            "username": username,
            "first_name": first_name,
            "lang": "uz",
            "tokens": 1000,
            "ref_count": 0,
            "bio_claimed": False,
            "sub_claimed": False,
            "last_daily": 0,
        }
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
                    "UPDATE users SET tokens = tokens + 250, ref_count = ref_count + 1 WHERE user_id = $1",
                    valid_ref,
                )
        return dict(row)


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
    lang = user.get("lang", "uz")
    t = BOT_TEXTS.get(lang, BOT_TEXTS["uz"])
    inline_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t["open_btn"], web_app=WebAppInfo(url=WEBAPP_URL))]]
    )
    await message.answer(
        t["welcome"].format(name=message.from_user.first_name, tokens=user["tokens"]),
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
        f"👤 <b>{user['first_name']}</b>\n"
        f"🪙 Token: <b>{user['tokens']}</b>\n"
        f"👥 Referallar: <b>{user['ref_count']}</b>",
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
  <link href="
