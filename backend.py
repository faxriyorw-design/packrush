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
from pydantic import BaseModel

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db_pool: asyncpg.Pool | None = None

PACKS = {
    "legend": {
        "name": "Legend Pack",
        "price": 500,
        "cards": [
            {"name": "L. Messi (Big Time)", "rating": 106, "rarity": "Epic", "weight": 8},
            {"name": "C. Ronaldo (Show Time)", "rating": 105, "rarity": "Epic", "weight": 10},
            {"name": "Neymar Jr (Santos)", "rating": 103, "rarity": "Legendary", "weight": 22},
            {"name": "K. Mbappé", "rating": 101, "rarity": "Featured", "weight": 30},
            {"name": "J. Bellingham", "rating": 100, "rarity": "Featured", "weight": 30},
        ],
    },
    "young_stars": {
        "name": "Young Stars Pack",
        "price": 250,
        "cards": [
            {"name": "Lamine Yamal", "rating": 102, "rarity": "Epic", "weight": 12},
            {"name": "Endrick", "rating": 99, "rarity": "Legendary", "weight": 20},
            {"name": "Arda Güler", "rating": 98, "rarity": "Featured", "weight": 28},
            {"name": "Kobbie Mainoo", "rating": 96, "rarity": "Standard", "weight": 40},
        ],
    },
}


async def init_db():
    global db_pool
    if not DATABASE_URL:
        return
    db_pool = await asyncpg.create_pool(DATABASE_URL)
    async with db_pool.acquire() as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                coins INT DEFAULT 1000,
                created_at TIMESTAMP DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS user_cards (
                id SERIAL PRIMARY KEY,
                user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
                card_name TEXT NOT NULL,
                rating INT NOT NULL,
                rarity TEXT NOT NULL,
                opened_at TIMESTAMP DEFAULT NOW()
            );
            """
        )


async def get_or_create_user(user_id: int, username: str = "", first_name: str = ""):
    if not db_pool:
        return {"user_id": user_id, "username": username, "first_name": first_name, "coins": 1000}
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)
        if not row:
            row = await conn.fetchrow(
                """
                INSERT INTO users (user_id, username, first_name, coins)
                VALUES ($1, $2, $3, 1000)
                RETURNING *
                """,
                user_id,
                username,
                first_name,
            )
        return dict(row)


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user = await get_or_create_user(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "Player",
    )
    buttons = []
    if WEBAPP_URL:
        buttons.append(
            [InlineKeyboardButton(text="⚽ PackRush Mini App ochish", web_app=WebAppInfo(url=WEBAPP_URL))]
        )
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None
    await message.answer(
        f"🔥 <b>PackRush</b> ga xush kelibsiz, {message.from_user.first_name}!\n\n"
        f"💰 Balansingiz: <b>{user['coins']} Coins</b>\n"
        f"🎁 Paklarni oching va afsonaviy o‘yinchilarni yig‘ing!",
        parse_mode="HTML",
        reply_markup=keyboard,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    polling_task = None
    if BOT_TOKEN:
        await bot.delete_webhook(drop_pending_updates=True)
        polling_task = asyncio.create_task(dp.start_polling(bot))
    yield
    if polling_task:
        polling_task.cancel()
    if db_pool:
        await db_pool.close()


app = FastAPI(title="PackRush API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class OpenPackRequest(BaseModel):
    user_id: int
    pack_id: str
    username: str = ""
    first_name: str = ""


@app.get("/")
async def health():
    return {"status": "ok", "service": "PackRush Backend"}


@app.get("/api/packs")
async def list_packs():
    return {"packs": PACKS}


@app.get("/api/user/{user_id}")
async def user_profile(user_id: int):
    user = await get_or_create_user(user_id)
    cards = []
    if db_pool:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, card_name, rating, rarity, opened_at FROM user_cards WHERE user_id = $1 ORDER BY id DESC",
                user_id,
            )
            cards = [dict(r) for r in rows]
    return {"user": user, "cards": cards}


@app.post("/api/open-pack")
async def open_pack(req: OpenPackRequest):
    pack = PACKS.get(req.pack_id)
    if not pack:
        raise HTTPException(status_code=404, detail="Pack topilmadi")

    user = await get_or_create_user(req.user_id, req.username, req.first_name)
    if user["coins"] < pack["price"]:
        raise HTTPException(status_code=400, detail="Coins yetarli emas")

    cards = pack["cards"]
    weights = [c["weight"] for c in cards]
    won_card = random.choices(cards, weights=weights, k=1)[0]
    new_balance = user["coins"] - pack["price"]

    if db_pool:
        async with db_pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    "UPDATE users SET coins = $1 WHERE user_id = $2",
                    new_balance,
                    req.user_id,
                )
                await conn.execute(
                    """
                    INSERT INTO user_cards (user_id, card_name, rating, rarity)
                    VALUES ($1, $2, $3, $4)
                    """,
                    req.user_id,
                    won_card["name"],
                    won_card["rating"],
                    won_card["rarity"],
                )

    return {
        "card": won_card,
        "coins": new_balance,
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
