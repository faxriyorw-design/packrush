import asyncio
import os
import random
import time
from contextlib import asynccontextmanager

import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandObject, CommandStart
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

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://packrush.onrender.com/app")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")
CARD_NUMBER = os.getenv("CARD_NUMBER", "9860 1201 6367 0934")
CARD_OWNER = os.getenv("CARD_OWNER", "FAXRIYOR O'RMONOV")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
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


class AdminStates(StatesGroup):
    waiting_broadcast = State()
    waiting_promo_code = State()
    waiting_promo_reward = State()
    waiting_promo_uses = State()
    waiting_receipt = State()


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
                created_at TIMESTAMP DEFAULT NOW()
            );
            ALTER TABLE users ADD COLUMN IF NOT EXISTS tokens INT DEFAULT 1000;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS referred_by BIGINT DEFAULT NULL;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS ref_count INT DEFAULT 0;
            ALTER TABLE users ADD COLUMN IF NOT EXISTS last_daily BIGINT DEFAULT 0;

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
        "tokens": 1000,
        "ref_count": 0,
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
        if data.get("ref_count") is None:
            data["ref_count"] = 0
        return data


def is_admin(user_id: int) -> bool:
    return ADMIN_ID == 0 or user_id == ADMIN_ID


def get_reply_kb(user_id: int):
    rows = [[KeyboardButton(text="⚽ O'yinni ochish (Mini App)", web_app=WebAppInfo(url=WEBAPP_URL))]]
    if is_admin(user_id):
        rows.append([KeyboardButton(text="📢 Habar"), KeyboardButton(text="🎟 Promokod")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject, state: FSMContext):
    await state.clear()
    args = command.args or ""
    if args.startswith("pay_"):
        pkg_id = args.replace("pay_", "")
        pkg = next((x for x in TOKEN_PACKAGES if x["id"] == pkg_id), None)
        if pkg:
            await state.set_state(AdminStates.waiting_receipt)
            await state.update_data(pkg_id=pkg["id"], tokens=pkg["tokens"], price_uzs=pkg["price_uzs"])
            await message.answer(
                f"💳 <b>Karta orqali toʻlov</b>\n\n"
                f"📦 Paket: <b>{pkg['tokens']} Token</b>\n"
                f"💰 Toʻlov summasi: <b>{pkg['price_uzs']}</b>\n\n"
                f"💳 Karta raqami:\n<code>{CARD_NUMBER}</code>\n"
                f"👤 Karta egasi: <b>{CARD_OWNER}</b>\n\n"
                f"📸 Toʻlovni amalga oshirib, <b>chek rasmini</b> shu yerga yuboring:",
                parse_mode="HTML",
                reply_markup=get_reply_kb(message.from_user.id),
            )
            return

    ref_id = int(args) if args.isdigit() else None
    user = await get_or_create_user(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "Manager",
        ref_id,
    )
    inline_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⚽ PackRush oʻyinini ochish", web_app=WebAppInfo(url=WEBAPP_URL))]]
    )
    await message.answer(
        f"⚽ <b>PackRush — eFootball</b> ga xush kelibsiz, {message.from_user.first_name}!\n\n"
        f"🪙 Balansingiz: <b>{user.get('tokens', 1000)} Token</b>\n"
        f"🎁 32 ta keys, Keys Battle va afsonaviy kartalar sizni kutmoqda!",
        parse_mode="HTML",
        reply_markup=inline_kb,
    )
    await message.answer("👇 Quyidagi tugma orqali oʻyinga kiring:", reply_markup=get_reply_kb(message.from_user.id))


# --- KARTA ORQALI TO'LOV CHEKINI QABUL QILISH ---
@dp.message(AdminStates.waiting_receipt, F.photo)
async def handle_receipt_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    tokens = data.get("tokens", 500)
    price_uzs = data.get("price_uzs", "")
    uid = message.from_user.id
    uname = f"@{message.from_user.username}" if message.from_user.username else message.from_user.first_name

    if ADMIN_ID:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=f"✅ Tasdiqlash (+{tokens})", callback_data=f"app_pay:{uid}:{tokens}"),
                    InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"rej_pay:{uid}"),
                ]
            ]
        )
        await bot.send_photo(
            ADMIN_ID,
            photo=message.photo[-1].file_id,
            caption=(
                f"💳 <b>Yangi toʻlov cheki!</b>\n\n"
                f"👤 Foydalanuvchi: {uname} (<code>{uid}</code>)\n"
                f"🪙 Paket: <b>{tokens} Token</b> ({price_uzs})"
            ),
            parse_mode="HTML",
            reply_markup=kb,
        )
    await message.answer("✅ Chekingiz adminga yuborildi! Tasdiqlanishi bilan balansga token qoʻshiladi.")


@dp.callback_query(F.data.startswith("app_pay:"))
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
        await bot.send_message(uid, f"🎉 Toʻlovingiz tasdiqlandi! Hisobingizga <b>+{tokens} Token</b> qoʻshildi!", parse_mode="HTML")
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


# --- TELEGRAM STARS AVTOMATIK TO'LOV ---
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


# --- ADMIN: 📢 HABAR BO'LIMI ---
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


# --- ADMIN: 🎟 PROMOKOD BO'LIMI ---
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
    await message.answer(f"🪙 <code>{code}</code> promokodi uchun nechta <b>Token</b> berilsin? (Faqat raqam yozing, masalan: <code>500</code>):", parse_mode="HTML")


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
    if len(LIVE_DROPS) > 30:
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
    me = await bot.get_me() if BOT_TOKEN else None
    bot_username = me.username if me else "packrush_bot"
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
        "bot_username": bot_username,
        "card_number": CARD_NUMBER,
        "card_owner": CARD_OWNER,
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
    --border: rgba(255,255,255,0.08);
    --text: #f8fafc;
    --muted: #8b95aa;
    --gold: #facc15;
    --green: #22c55e;
    --blue: #3b82f6;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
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

  /* AUTO-SCROLL LIVE LENTA */
  .live-wrap {
    display: flex; align-items: center; gap: 8px;
    padding: 8px 10px;
    background: rgba(10,12,18,0.96);
    border-bottom: 1px solid var(--border);
    overflow: hidden;
  }
  .live-pill {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 4px; padding: 10px 7px; border-radius: 10px;
    background: rgba(34,197,94,0.14); border: 1px solid rgba(34,197,94,0.35);
    color: #4ade80; font-size: 9px; font-weight: 900; letter-spacing: 0.8px;
    flex-shrink: 0; z-index: 5;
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
  .live-marquee {
    overflow: hidden; width: 100%; position: relative;
  }
  .live-track {
    display: flex; gap: 8px; width: max-content;
    animation: marqueeScroll 38s linear infinite;
  }
  .live-track:hover { animation-play-state: paused; }
  @keyframes marqueeScroll {
    0% { transform: translateX(0); }
    100% { transform: translateX(-50%); }
  }

  /* MINI EFOOTBALL KARTA (LIVE UCHUN) */
  .ef-mini {
    width: 78px; height: 96px; border-radius: 12px;
    position: relative; overflow: hidden; flex-shrink: 0;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 5px; border: 1.5px solid rgba(255,255,255,0.2);
    box-shadow: 0 4px 12px rgba(0,0,0,0.6);
  }
  .ef-mini::after {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(135deg, rgba(255,255,255,0.22) 0%, transparent 45%, rgba(255,255,255,0.08) 100%);
    pointer-events: none;
  }
  .ef-mini img {
    position: absolute; bottom: 14px; right: -4px;
    width: 62px; height: 68px; object-fit: cover;
    border-radius: 10px;
    mask-image: linear-gradient(to top, transparent 0%, black 22%);
    -webkit-mask-image: linear-gradient(to top, transparent 0%, black 22%);
  }
  .ef-mini .ovr { position: relative; z-index: 2; font-size: 13px; font-weight: 900; line-height: 1; text-shadow: 0 1px 4px #000; }
  .ef-mini .pos { position: relative; z-index: 2; font-size: 8px; font-weight: 800; opacity: 0.9; }
  .ef-mini .bot-info {
    position: relative; z-index: 2; background: rgba(0,0,0,0.72);
    border-radius: 6px; padding: 2px 4px; text-align: center;
  }
  .ef-mini .pname { font-size: 8.5px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .ef-mini .uname { font-size: 7.5px; color: #cbd5e1; }

  /* RARITY FONLARI (HAQIQIY EFOOTBALL STILI) */
  .rar-bigtime { background: linear-gradient(145deg, #78350f 0%, #eab308 48%, #422006 100%); border-color: #fde047 !important; }
  .rar-epic { background: linear-gradient(145deg, #500724
