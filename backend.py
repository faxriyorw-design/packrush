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
        "name": "Legend Pack",
        "price": 500,
        "badge": "EPIC & LEGEND",
        "cards": [
            {"name": "L. Messi (Big Time)", "rating": 106, "rarity": "Epic", "pos": "RWF", "weight": 8},
            {"name": "C. Ronaldo (Show Time)", "rating": 105, "rarity": "Epic", "pos": "CF", "weight": 10},
            {"name": "Neymar Jr (Santos)", "rating": 103, "rarity": "Legendary", "pos": "LWF", "weight": 22},
            {"name": "K. Mbappé", "rating": 101, "rarity": "Featured", "pos": "CF", "weight": 30},
            {"name": "J. Bellingham", "rating": 100, "rarity": "Featured", "pos": "AMF", "weight": 30},
        ],
    },
    "young_stars": {
        "name": "Young Stars Pack",
        "price": 250,
        "badge": "RISING TALENTS",
        "cards": [
            {"name": "Lamine Yamal", "rating": 102, "rarity": "Epic", "pos": "RWF", "weight": 12},
            {"name": "Endrick", "rating": 99, "rarity": "Legendary", "pos": "CF", "weight": 20},
            {"name": "Arda Güler", "rating": 98, "rarity": "Featured", "pos": "AMF", "weight": 28},
            {"name": "Kobbie Mainoo", "rating": 96, "rarity": "Standard", "pos": "CMF", "weight": 40},
        ],
    },
}

MINI_APP_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>PackRush — eFootball Pack Opening</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { background: #0b0f19; color: #fff; min-height: 100vh; padding: 16px; }
    .header { display: flex; justify-content: space-between; align-items: center; background: #141b2d; padding: 14px 16px; border-radius: 16px; border: 1px solid #232f4b; margin-bottom: 18px; }
    .title { font-size: 20px; font-weight: 800; background: linear-gradient(90deg, #38bdf8, #fbbf24); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .balance { background: #1e293b; padding: 8px 14px; border-radius: 12px; font-weight: 700; color: #fbbf24; font-size: 15px; border: 1px solid #334155; }
    .section-title { font-size: 16px; font-weight: 700; margin: 16px 0 10px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px; }
    .packs { display: grid; gap: 14px; }
    .pack-card { background: linear-gradient(135deg, #172033 0%, #0f172a 100%); border: 1px solid #2a3958; border-radius: 18px; padding: 18px; position: relative; overflow: hidden; }
    .pack-card.legend { border-color: #f59e0b; box-shadow: 0 0 20px rgba(245, 158, 11, 0.15); }
    .badge { display: inline-block; font-size: 11px; font-weight: 800; padding: 4px 10px; border-radius: 99px; background: rgba(251, 191, 36, 0.15); color: #fbbf24; margin-bottom: 8px; }
    .pack-name { font-size: 21px; font-weight: 800; margin-bottom: 6px; }
    .pack-desc { font-size: 13px; color: #94a3b8; margin-bottom: 14px; }
    .btn-open { width: 100%; padding: 13px; border: none; border-radius: 12px; font-size: 15px; font-weight: 800; cursor: pointer; background: linear-gradient(90deg, #f59e0b, #eab308); color: #0b0f19; transition: transform 0.15s; }
    .btn-open:active { transform: scale(0.97); }
    .btn-open:disabled { opacity: 0.5; cursor: not-allowed; }
    .cards-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 10px; }
    .player-card { background: #141b2d; border: 1px solid #26334d; border-radius: 14px; padding: 12px; text-align: center; }
    .player-card.Epic { border-color: #ec4899; background: linear-gradient(180deg, rgba(236,72,153,0.18), #141b2d); }
    .player-card.Legendary { border-color: #f59e0b; background: linear-gradient(180deg, rgba(245,158,11,0.18), #141b2d); }
    .player-card.Featured { border-color: #38bdf8; background: linear-gradient(180deg, rgba(56,189,248,0.15), #141b2d); }
    .rating { font-size: 26px; font-weight: 900; color: #fbbf24; }
    .rarity { font-size: 11px; font-weight: 700; text-transform: uppercase; opacity: 0.85; margin-bottom: 4px; }
    .pname { font-size: 14px; font-weight: 700; }
    .modal { display: none; position: fixed; inset: 0; background: rgba(5, 8, 17, 0.92); z-index: 50; align-items: center; justify-content: center; padding: 20px; }
    .modal.show { display: flex; }
    .modal-box { background: linear-gradient(180deg, #1e293b, #0f172a); border: 2px solid #fbbf24; border-radius: 24px; padding: 28px 20px; text-align: center; width: 100%; max-width: 320px; animation: pop 0.35s ease; }
    @keyframes pop { 0% { transform: scale(0.6); opacity: 0; } 100% { transform: scale(1); opacity: 1; } }
    .modal-rating { font-size: 48px; font-weight: 900; color: #fbbf24; line-height: 1; }
    .modal-name { font-size: 22px; font-weight: 800; margin: 10px 0 6px; }
    .modal-rarity { font-size: 13px; font-weight: 700; color: #38bdf8; margin-bottom: 20px; }
    .btn-close { width: 100%; padding: 12px; border-radius: 12px; border: none; background: #38bdf8; color: #0b0f19; font-weight: 800; font-size: 15px; cursor: pointer; }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <div class="title">⚽ PackRush</div>
      <div style="font-size:12px;color:#94a3b8;" id="username">Player</div>
    </div>
    <div class="balance">💰 <span id="coins">1000</span></div>
  </div>

  <div class="section-title">🎁 Paklar</div>
  <div class="packs">
    <div class="pack-card legend">
      <div class="badge">EPIC & LEGEND</div>
      <div class="pack-name">Legend Pack</div>
      <div class="pack-desc">Messi (106), Ronaldo (105), Neymar (103) va boshqalar</div>
      <button class="btn-open" onclick="openPack('legend', this)">Ochish — 500 Coins</button>
    </div>
    <div class="pack-card">
      <div class="badge">RISING TALENTS</div>
      <div class="pack-name">Young Stars Pack</div>
      <div class="pack-desc">Lamine Yamal (102), Endrick (99), Arda Güler (98)</div>
      <button class="btn-open" onclick="openPack('young_stars', this)">Ochish — 250 Coins</button>
    </div>
  </div>

  <div class="section-title">🃏 Mening kartalarim (<span id="card-count">0</span>)</div>
  <div class="cards-grid" id="cards-list"></div>

  <div class="modal" id="win-modal">
    <div class="modal-box">
      <div style="font-size:13px;color:#94a3b8;margin-bottom:8px;">🎉 YANGI O‘YINCHI!</div>
      <div class="modal-rating" id="m-rating">106</div>
      <div class="modal-name" id="m-name">L. Messi</div>
      <div class="modal-rarity" id="m-rarity">Epic</div>
      <button class="btn-close" onclick="closeModal()">Davom etish</button>
    </div>
  </div>

  <script>
    const tg = window.Telegram?.WebApp;
    if (tg) { tg.ready(); tg.expand(); }
    const user = tg?.initDataUnsafe?.user || { id: 123456789, first_name: "Mehmon", username: "guest" };
    document.getElementById("username").innerText = user.first_name || "Player";

    async function loadProfile() {
      const res = await fetch(`/api/user/${user.id}`);
      const data = await res.json();
      document.getElementById("coins").innerText = data.user.coins;
      renderCards(data.cards || []);
    }

    function renderCards(cards) {
      document.getElementById("card-count").innerText = cards.length;
      const list = document.getElementById("cards-list");
      list.innerHTML = cards.map(c => `
        <div class="player-card ${c.rarity}">
          <div class="rating">${c.rating}</div>
          <div class="rarity">${c.rarity}</div>
          <div class="pname">${c.card_name}</div>
        </div>
      `).join("");
    }

    async function openPack(packId, btn) {
      btn.disabled = true;
      const oldText = btn.innerText;
      btn.innerText = "Ochilmoqda...";
      try {
        const res = await fetch("/api/open-pack", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_id: user.id,
            pack_id: packId,
            username: user.username || "",
            first_name: user.first_name || "Player"
          })
        });
        const data = await res.json();
        if (!res.ok) {
          alert(data.detail || "Xatolik yuz berdi");
        } else {
          document.getElementById("coins").innerText = data.coins;
          document.getElementById("m-rating").innerText = data.card.rating;
          document.getElementById("m-name").innerText = data.card.name;
          document.getElementById("m-rarity").innerText = data.card.rarity;
          document.getElementById("win-modal").classList.add("show");
          await loadProfile();
        }
      } catch (e) {
        alert("Serverga ulanishda xato");
      } finally {
        btn.disabled = false;
        btn.innerText = oldText;
      }
    }

    function closeModal() {
      document.getElementById("win-modal").classList.remove("show");
    }

    loadProfile();
  </script>
</body>
</html>
"""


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
    app_url = WEBAPP_URL or "https://packrush.onrender.com/app"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⚽ PackRush Mini App ochish", web_app=WebAppInfo(url=app_url))]
        ]
    )
    await message.answer(
        f"🔥 <b>PackRush</b> ga xush kelibsiz, {message.from_user.first_name}!\n\n"
        f"💰 Balansingiz: <b>{user['coins']} Coins</b>\n"
        f"🎁 Pastdagi tugmani bosib Mini App'ni oching va afsonaviy o‘yinchilarni yig‘ing!",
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
    return {"status": "ok", "service": "PackRush Backend", "mini_app": "https://packrush.onrender.com/app"}


@app.get("/app", response_class=HTMLResponse)
async def mini_app():
    return MINI_APP_HTML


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
