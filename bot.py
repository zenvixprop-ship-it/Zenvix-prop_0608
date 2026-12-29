import asyncio
import logging
import os
import sqlite3
from pathlib import Path
from aiohttp import web
from aiogram import Bot, Dispatcher, F, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from mt5_manager import assign_mt5_account, init_mt5_db
from xauusd_indicator import get_xauusd_analysis
from extra_features import extra_router
from admin_panel import admin_router, auto_backup_loop
from ai_helper import ask_ai_support, analyze_receipt_image

logging.basicConfig(level=logging.INFO)
env_path = Path(__file__).with_name(".env")
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7893532460"))
CARD_NUMBER = os.environ.get("CARD_NUMBER", "8600 0000 0000 0000")
CHALLENGES = {
    "5k": {"name": "$5,000 Challenge", "price": 450000},
    "10k": {"name": "$10,000 Challenge", "price": 850000},
    "25k": {"name": "$25,000 Challenge", "price": 1800000},
    "50k": {"name": "$50,000 Challenge", "price": 3200000}
}
DB_PATH = Path(__file__).with_name("zenvix_bot.db")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
dp.include_router(admin_router)
dp.include_router(extra_router)

class OrderState(StatesGroup):
    promo = State()
    receipt = State()

TEXTS = {
    "uz": {
        "welcome": "✅ Тил танланди: <b>Ўзбек тили</b>\n\n👋 <b>Zenvix Prop</b> ботига хуш келибсиз!\n🤖 <i>Саволингиз бўлса, тўғридан-тўғри шу ерга ёзишингиз мумкин — AI ёрдамчи 24/7 жавоб беради!</i>",
        "btn_buy": "🚀 Challenge сотиб олиш",
        "btn_mt5": "📊 Менинг MT5 аккаунтим",
        "btn_xau": "📊 XAUUSD Индикатор",
        "btn_calc": "🧮 Риск калькулятор",
        "btn_ref": "👥 Реферал дастур",
        "btn_rules": "📜 Қоидалар ва Оферта",
        "btn_supp": "💬 Қўллаб-қувватлаш",
        "btn_lang": "🌐 Тилни ўзгартириш",
        "vip_only": "🔒 <b>Бу бўлим фақат VIP мижозлар учун!</b>",
        "vip_alert": "🔒 Фақат VIP мижозлар учун!",
        "xau_title": "📊 <b>XAU/USD техник таҳлили</b>\nТаймфреймни танланг 👇",
        "xau_wait": "⏳ <i>XAU/USD ({tf}) таҳлил қилинмоқда...</i>",
        "choose_tariff": "💼 <b>Тарифни танланг:</b>",
        "currency": "сўм",
        "tariff_info": "📌 Тариф: <b>{name}</b>\n💰 Нарх: <b>{price:,} сўм</b>",
        "btn_promo": "🎟 Промокод",
        "btn_pay": "💳 Тўловга ўтиш",
        "enter_promo": "🎟 Промокодни ёзинг:",
        "promo_not_found": "❌ Промокод топилмади.",
        "promo_ok": "✅ Янги нарх: <b>{price:,} сўм</b>",
        "pay_info": "💳 Карта: <code>{card}</code>\nСумма: <b>{price:,} сўм</b>\n\n📸 Чек расмини юборинг:",
        "receipt_sent": "✅ Чекингиз админга юборилди.",
        "approved_mt5": "🎉 <b>Тасдиқланди!</b>\nLogin: <code>{login}</code>\nPass: <code>{password}</code>\nServer: <code>{server}</code>",
        "approved_wait": "✅ Тасдиқланди! Админ MT5 юборади.",
        "no_mt5": "Сизга ҳали MT5 аккаунт бириктирилмаган."
    },
    "ru": {
        "welcome": "✅ Выбран язык: <b>Русский</b>\n\n👋 Добро пожаловать в <b>Zenvix Prop</b>!\n🤖 <i>Если есть вопросы, пишите прямо сюда — AI помощник ответит 24/7!</i>",
        "btn_buy": "🚀 Купить Challenge",
        "btn_mt5": "📊 Мой MT5 аккаунт",
        "btn_xau": "📊 Индикатор XAUUSD",
        "btn_calc": "🧮 Калькулятор риска",
        "btn_ref": "👥 Реферальная программа",
        "btn_rules": "📜 Правила и Оферта",
        "btn_supp": "💬 Поддержка",
        "btn_lang": "🌐 Сменить язык",
        "vip_only": "🔒 <b>Этот раздел только для VIP клиентов!</b>",
        "vip_alert": "🔒 Только для VIP клиентов!",
        "xau_title": "📊 <b>Технический анализ XAU/USD</b>\nВыберите таймфрейм 👇",
        "xau_wait": "⏳ <i>Анализ XAU/USD ({tf})...</i>",
        "choose_tariff": "💼 <b>Выберите тариф:</b>",
        "currency": "сум",
        "tariff_info": "📌 Тариф: <b>{name}</b>\n💰 Цена: <b>{price:,} сум</b>",
        "btn_promo": "🎟 Промокод",
        "btn_pay": "💳 Перейти к оплате",
        "enter_promo": "🎟 Введите промокод:",
        "promo_not_found": "❌ Промокод не найден.",
        "promo_ok": "✅ Новая цена: <b>{price:,} сум</b>",
        "pay_info": "💳 Карта: <code>{card}</code>\nСумма: <b>{price:,} сум</b>\n\n📸 Отправьте фото чека:",
        "receipt_sent": "✅ Ваш чек отправлен администратору.",
        "approved_mt5": "🎉 <b>Подтверждено!</b>\nLogin: <code>{login}</code>\nPass: <code>{password}</code>\nServer: <code>{server}</code>",
        "approved_wait": "✅ Подтверждено! Админ скоро отправит MT5.",
        "no_mt5": "Вам еще не назначен MT5 аккаунт."
    }
}

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, referrer_id INTEGER, balance INTEGER DEFAULT 0, lang TEXT DEFAULT 'uz')")
        try:
            conn.execute("ALTER TABLE users ADD COLUMN lang TEXT DEFAULT 'uz'")
        except sqlite3.OperationalError:
            pass
        conn.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, challenge_key TEXT, final_price INTEGER, status TEXT DEFAULT 'pending')")
        conn.execute("CREATE TABLE IF NOT EXISTS promo_codes (code TEXT PRIMARY KEY, discount_percent INTEGER)")
        conn.execute("INSERT OR IGNORE INTO promo_codes VALUES ('ZENVIX10', 10)")

def set_lang(uid: int, lang: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, uid))

def get_lang(uid: int) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT lang FROM users WHERE user_id=?", (uid,)).fetchone()
        return row[0] if row and row[0] in TEXTS else "uz"

def is_vip(uid: int) -> bool:
    if uid == ADMIN_ID:
        return True
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute("SELECT COUNT(*) FROM orders WHERE user_id=? AND status='approved'", (uid,)).fetchone()[0] > 0

def lang_kb():
    b1 = InlineKeyboardButton(text="🇺🇿 Ўзбек тили", callback_data="setlang_uz")
    b2 = InlineKeyboardButton(text="🇷🇺 Русский язык", callback_data="setlang_ru")
    return InlineKeyboardMarkup(inline_keyboard=[[b1, b2]])

def menu(lang: str = "uz"):
    t = TEXTS.get(lang, TEXTS["uz"])
    r1 = [KeyboardButton(text=t["btn_buy"]), KeyboardButton(text=t["btn_mt5"])]
    r2 = [KeyboardButton(text=t["btn_xau"]), KeyboardButton(text=t["btn_calc"])]
    r3 = [KeyboardButton(text=t["btn_ref"]), KeyboardButton(text=t["btn_rules"])]
    r4 = [KeyboardButton(text=t["btn_supp"]), KeyboardButton(text=t["btn_lang"])]
    return ReplyKeyboardMarkup(keyboard=[r1, r2, r3, r4], resize_keyboard=True)

def tf_kb():
    b1 = InlineKeyboardButton(text="⏱ M15", callback_data="xau_tf_M15")
    b2 = InlineKeyboardButton(text="⏱ H1", callback_data="xau_tf_H1")
    b3 = InlineKeyboardButton(text="⏱ H4", callback_data="xau_tf_H4")
    return InlineKeyboardMarkup(inline_keyboard=[[b1, b2, b3]])

@dp.message(Command("start"))
async def start_cmd(msg: types.Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    parts = (msg.text or "").split()
    ref = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() and int(parts[1]) != uid else None
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT OR IGNORE INTO users (user_id, username, referrer_id) VALUES (?, ?, ?)", (uid, msg.from_user.username or "", ref))
    await msg.answer("🇺🇿 Тилни танланг / 🇷🇺 Выберите язык:", reply_markup=lang_kb())

@dp.callback_query(F.data.startswith("setlang_"))
async def set_lang_cb(cb: types.CallbackQuery):
    lang = cb.data.split("_")[1]
    set_lang(cb.from_user.id, lang)
    await cb.message.delete()
    await cb.message.answer(TEXTS[lang]["welcome"], reply_markup=menu(lang))
    await cb.answer()

@dp.message(F.text.in_([TEXTS["uz"]["btn_lang"], TEXTS["ru"]["btn_lang"]]))
async def change_lang_btn(msg: types.Message):
    await msg.answer("🇺🇿 Тилни танланг / 🇷🇺 Выберите язык:", reply_markup=lang_kb())

@dp.message(F.text.in_([TEXTS["uz"]["btn_xau"], TEXTS["ru"]["btn_xau"]]))
async def xau_btn(msg: types.Message):
    lang = get_lang(msg.from_user.id)
    if not is_vip(msg.from_user.id):
        return await msg.answer(TEXTS[lang]["vip_only"])
    await msg.answer(TEXTS[lang]["xau_title"], reply_markup=tf_kb())

@dp.callback_query(F.data.startswith("xau_tf_"))
async def xau_cb(cb: types.CallbackQuery):
    lang = get_lang(cb.from_user.id)
    if not is_vip(cb.from_user.id):
        return await cb.answer(TEXTS[lang]["vip_alert"], show_alert=True)
    tf = cb.data.split("_")[2]
    await cb.message.edit_text(TEXTS[lang]["xau_wait"].format(tf=tf))
    await cb.message.edit_text(get_xauusd_analysis(tf), reply_markup=tf_kb())

@dp.message(F.text.in_([TEXTS["uz"]["btn_buy"], TEXTS["ru"]["btn_buy"]]))
async def buy_menu(msg: types.Message):
    lang = get_lang(msg.from_user.id)
    cur = TEXTS[lang]["currency"]
    btns = []
    for k, v in CHALLENGES.items():
        btns.append([InlineKeyboardButton(text=f"{v['name']} — {v['price']:,} {cur}", callback_data=f"buy_{k}")])
    await msg.answer(TEXTS[lang]["choose_tariff"], reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))

@dp.callback_query(F.data.startswith("buy_"))
async def buy_sel(cb: types.CallbackQuery, state: FSMContext):
    lang = get_lang(cb.from_user.id)
    k = cb.data.split("_")[1]
    await state.update_data(key=k, price=CHALLENGES[k]["price"])
    b1 = InlineKeyboardButton(text=TEXTS[lang]["btn_promo"], callback_data="promo")
    b2 = InlineKeyboardButton(text=TEXTS[lang]["btn_pay"], callback_data="pay")
    kb = InlineKeyboardMarkup(inline_keyboard=[[b1], [b2]])
    await cb.message.edit_text(TEXTS[lang]["tariff_info"].format(name=CHALLENGES[k]["name"], price=CHALLENGES[k]["price"]), reply_markup=kb)

@dp.callback_query(F.data == "promo")
async def promo_ask(cb: types.CallbackQuery, state: FSMContext):
    lang = get_lang(cb.from_user.id)
    await state.set_state(OrderState.promo)
    await cb.message.edit_text(TEXTS[lang]["enter_promo"])

@dp.message(OrderState.promo)
async def promo_chk(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    code = (msg.text or "").strip().upper()
    price = (await state.get_data()).get("price", 0)
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT discount_percent FROM promo_codes WHERE code=?", (code,)).fetchone()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=TEXTS[lang]["btn_pay"], callback_data="pay")]])
    if not row:
        return await msg.answer(TEXTS[lang]["promo_not_found"], reply_markup=kb)
    new_p = int(price * (100 - row[0]) / 100)
    await state.update_data(price=new_p)
    await msg.answer(TEXTS[lang]["promo_ok"].format(price=new_p), reply_markup=kb)

@dp.callback_query(F.data == "pay")
async def pay_go(cb: types.CallbackQuery, state: FSMContext):
    lang = get_lang(cb.from_user.id)
    d = await state.get_data()
    await state.set_state(OrderState.receipt)
    await cb.message.edit_text(TEXTS[lang]["pay_info"].format(card=CARD_NUMBER, price=d.get("price", 0)))

@dp.message(OrderState.receipt, F.photo)
async def got_pic(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    d = await state.get_data()
    with sqlite3.connect(DB_PATH) as conn:
        oid = conn.execute("INSERT INTO orders (user_id, challenge_key, final_price) VALUES (?, ?, ?)", (msg.from_user.id, d["key"], d["price"])).lastrowid
    await state.clear()
    await msg.answer(TEXTS[lang]["receipt_sent"])
    photo = msg.photo[-1]
    file_info = await bot.get_file(photo.file_id)
    downloaded_file = await bot.download_file(file_info.file_path)
    ai_report = await analyze_receipt_image(downloaded_file.read())
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Тасдиқлаш", callback_data=f"app_{oid}"), InlineKeyboardButton(text="❌ Рад этиш", callback_data=f"rej_{oid}")]])
    caption = f"🆕 #{oid} | ID: {msg.from_user.id}\n💼 Тариф: <b>{d['key']}</b> | Сумма: <b>{d['price']:,} сўм</b>\n\n🤖 <b>AI Чек Таҳлили:</b>\n{ai_report}"
    await bot.send_photo(ADMIN_ID, photo.file_id, caption=caption, reply_markup=kb)

@dp.callback_query(F.data.startswith("app_"))
async def app_ord(cb: types.CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    oid = int(cb.data.split("_")[1])
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT user_id, challenge_key, final_price, status FROM orders WHERE id=?", (oid,)).fetchone()
        if not row or row[3] != "pending":
            return await cb.answer("Кўрилган", show_alert=True)
        conn.execute("UPDATE orders SET status='approved' WHERE id=?", (oid,))
        ref = conn.execute("SELECT referrer_id FROM users WHERE user_id=?", (row[0],)).fetchone()
        if ref and ref[0]:
            conn.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (int(row[2] * 0.1), ref[0]))
    user_lang = get_lang(row[0])
    acc = assign_mt5_account(row[0], row[1])
    txt = TEXTS[user_lang]["approved_mt5"].format(**acc) if acc else TEXTS[user_lang]["approved_wait"]
    await bot.send_message(row[0], txt)
    await cb.message.edit_caption(caption=(cb.message.caption or "") + "\n\n✅ ТАСДИҚЛАНДИ")

@dp.message(F.text.contains("MT5"))
async def my_mt5(msg: types.Message):
    lang = get_lang(msg.from_user.id)
    db = Path(__file__).with_name("zenvix_mt5.db")
    init_mt5_db(db)
    with sqlite3.connect(db) as conn:
        row = conn.execute("SELECT challenge_key, login, password, server FROM mt5_accounts WHERE user_id=? ORDER BY id DESC LIMIT 1", (msg.from_user.id,)).fetchone()
    if not row:
        return await msg.answer(TEXTS[lang]["no_mt5"])
    await msg.answer(f"📊 <b>MT5:</b> {row[0]}\nLogin: <code>{row[1]}</code>\nPass: <code>{row[2]}</code>\nServer: <code>{row[3]}</code>")

@dp.message(F.text)
async def ai_text_support(msg: types.Message):
    if msg.text.startswith("/"):
        return
    await bot.send_chat_action(chat_id=msg.chat.id, action="typing")
    reply = await ask_ai_support(msg.text)
    await msg.answer(reply)

async def health_check(request):
    return web.Response(text="Zenvix Bot is alive!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    init_db()
    init_mt5_db()
    await start_web_server()
    asyncio.create_task(auto_backup_loop(bot, ADMIN_ID, DB_PATH))
    print("ZENVIX AI BOT TAYYOR!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
