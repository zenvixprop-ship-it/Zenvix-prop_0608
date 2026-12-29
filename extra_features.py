import os
import sqlite3
from pathlib import Path
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

extra_router = Router()
DB_PATH = Path(__file__).with_name("zenvix_bot.db")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7893532460"))
SUPPORT_USER = "СИЗНИНГ_ЮЗЕРНЕЙМИНГИЗ"  # @ белгисисиз ёзинг (масалан: zenvix_admin)

class CalcState(StatesGroup):
    bal = State()
    risk = State()
    sl = State()

class SupportState(StatesGroup):
    waiting_msg = State()

EXT_TEXTS = {
    "uz": {
        "calc_step1": "1️⃣ Депозит балансингизни USD да киритинг (масалан: <code>10000</code>):",
        "calc_err_num": "❌ Тўғри рақам киритинг:",
        "calc_step2": "2️⃣ Риск фоизини (%) киритинг (масалан: <code>1</code>):",
        "calc_err_pct": "❌ 0.1 дан 100 гача фоиз киритинг:",
        "calc_step3": "3️⃣ Stop Loss масофасини пипсда киритинг (масалан: <code>30</code>):",
        "calc_err_sl": "❌ Тўғри пипс киритинг:",
        "calc_res": "✅ <b>Натижа:</b>\n💰 Баланс: <code>${bal:,.2f}</code>\n⚠️ Риск: <code>${usd:,.2f}</code>\n📊 Тавсия этилган лот: <code>{lot} lot</code>",
        "ref_msg": "👥 <b>Реферал дастур (10% бонус)</b>\n\n🔗 Ҳавола:\n<code>{link}</code>\n\n👤 Таклифлар: <code>{cnt} та</code>\n💵 Баланс: <code>{bal:,} сўм</code>",
        "rules_msg": "📜 <b>ZENVIX PROP ҚОИДАЛАРИ (1-STEP)</b>\n\n🎯 Profit Target: <code>8%</code>\n🛑 Max Drawdown: <code>5%</code>\n📅 Минимал савдо куни: <code>3 кун</code>\n💸 Profit Split: <code>80% / 20%</code>\n⚠️ Фақат 18+ ёшдагилар учун.",
        "sup_btn_bot": "✍️ Бот орқали савол юбориш",
        "sup_btn_op": "👨‍💻 Операторга тўғридан-тўғри ёзиш",
        "sup_title": "💬 <b>Zenvix Prop Қўллаб-қувватлаш маркази</b>\n\nСаволингиз бўлса, қуйидаги тугма орқали хабар қолдиринг — оператор тез орада жавоб беради 👇",
        "sup_ask": "✍️ <b>Саволингиз ёки мурожаатингизни ёзиб юборинг:</b>",
        "sup_sent": "✅ Мурожаатингиз админга юборилди! Тез орада жавоб берамиз.",
        "sup_reply": "👨‍💻 <b>Қўллаб-қувватлаш маркази жавоби:</b>\n\n{text}"
    },
    "ru": {
        "calc_step1": "1️⃣ Введите баланс депозита в USD (например: <code>10000</code>):",
        "calc_err_num": "❌ Введите корректное число:",
        "calc_step2": "2️⃣ Введите процент риска (%) (например: <code>1</code>):",
        "calc_err_pct": "❌ Введите процент от 0.1 до 100:",
        "calc_step3": "3️⃣ Введите дистанцию Stop Loss в пипсах (например: <code>30</code>):",
        "calc_err_sl": "❌ Введите корректное значение пипсов:",
        "calc_res": "✅ <b>Результат:</b>\n💰 Баланс: <code>${bal:,.2f}</code>\n⚠️ Риск: <code>${usd:,.2f}</code>\n📊 Рекомендуемый лот: <code>{lot} lot</code>",
        "ref_msg": "👥 <b>Реферальная программа (бонус 10%)</b>\n\n🔗 Ваша ссылка:\n<code>{link}</code>\n\n👤 Приглашено: <code>{cnt} чел.</code>\n💵 Баланс: <code>{bal:,} сум</code>",
        "rules_msg": "📜 <b>ПРАВИЛА ZENVIX PROP (1-STEP)</b>\n\n🎯 Profit Target: <code>8%</code>\n🛑 Max Drawdown: <code>5%</code>\n📅 Минимум торговых дней: <code>3 дня</code>\n💸 Profit Split: <code>80% / 20%</code>\n⚠️ Только для лиц старше 18 лет.",
        "sup_btn_bot": "✍️ Отправить вопрос через бота",
        "sup_btn_op": "👨‍💻 Написать оператору напрямую",
        "sup_title": "💬 <b>Центр поддержки Zenvix Prop</b>\n\nЕсли у вас есть вопрос, оставьте сообщение через кнопку ниже — оператор скоро ответит 👇",
        "sup_ask": "✍️ <b>Напишите ваш вопрос или обращение:</b>",
        "sup_sent": "✅ Ваше обращение отправлено администратору! Мы скоро ответим.",
        "sup_reply": "👨‍💻 <b>Ответ службы поддержки:</b>\n\n{text}"
    }
}

def get_lang(uid: int) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT lang FROM users WHERE user_id=?", (uid,)).fetchone()
        return row[0] if row and row[0] in EXT_TEXTS else "uz"

# 1. РИСК КАЛЬКУЛЯТОР
@extra_router.message(F.text.in_(["🧮 Риск калькулятор", "🧮 Калькулятор риска"]))
async def calc_start(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    await state.set_state(CalcState.bal)
    await msg.answer(EXT_TEXTS[lang]["calc_step1"])

@extra_router.message(CalcState.bal)
async def calc_b(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    try:
        b = float(msg.text.replace(",", "."))
        assert b > 0
    except Exception:
        return await msg.answer(EXT_TEXTS[lang]["calc_err_num"])
    await state.update_data(bal=b)
    await state.set_state(CalcState.risk)
    await msg.answer(EXT_TEXTS[lang]["calc_step2"])

@extra_router.message(CalcState.risk)
async def calc_r(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    try:
        r = float(msg.text.replace(",", "."))
        assert 0 < r <= 100
    except Exception:
        return await msg.answer(EXT_TEXTS[lang]["calc_err_pct"])
    await state.update_data(risk=r)
    await state.set_state(CalcState.sl)
    await msg.answer(EXT_TEXTS[lang]["calc_step3"])

@extra_router.message(CalcState.sl)
async def calc_s(msg: types.Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    try:
        s = float(msg.text.replace(",", "."))
        assert s > 0
    except Exception:
        return await msg.answer(EXT_TEXTS[lang]["calc_err_sl"])
    d = await state.get_data()
    usd = round(d["bal"] * d["risk"] / 100, 2)
    lot = round(usd / (s * 10), 2)
    await state.clear()
    await msg.answer(EXT_TEXTS[lang]["calc_res"].format(bal=d["bal"], usd=usd, lot=lot))

# 2. РЕФЕРАЛ ДАСТУР
@extra_router.message(F.text.in_(["👥 Реферал дастур", "👥 Реферальная программа"]))
async def ref_info(msg: types.Message):
    uid = msg.from_user.id
    lang = get_lang(uid)
    me = await msg.bot.get_me()
    link = f"https://t." + f"me/{me.username}?start={uid}"
    with sqlite3.connect(DB_PATH) as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM users WHERE referrer_id = ?", (uid,)).fetchone()[0]
        row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (uid,)).fetchone()
        bal = row[0] if row else 0
    await msg.answer(EXT_TEXTS[lang]["ref_msg"].format(link=link, cnt=cnt, bal=bal))

# 3. ҚОИДАЛАР ВА ОФЕРТА
@extra_router.message(F.text.in_(["📜 Қоидалар ва Оферта", "📜 Правила и Оферта"]))
async def rules_info(msg: types.Message):
    lang = get_lang(msg.from_user.id)
    await msg.answer(EXT_TEXTS[lang]["rules_msg"])

# 4. ҚЎЛЛАБ-ҚУВВАТЛАШ (ТЎЛИҚ ИШЛАЙДИГАН ТИЗИМ)
@extra_router.message(F.text.in_(["💬 Қўллаб-қувватлаш", "💬 Поддержка"]))
async def sup_info(msg: types.Message):
    lang = get_lang(msg.from_user.id)
    buttons = [[InlineKeyboardButton(text=EXT_TEXTS[lang]["sup_btn_bot"], callback_data="ask_support")]]
    if SUPPORT_USER != "СИЗНИНГ_ЮЗЕРНЕЙМИНГИЗ" and SUPPORT_USER.strip():
        url = "https://t." + f"me/{SUPPORT_USER.lstrip('@')}"
        buttons.append([InlineKeyboardButton(text=EXT_TEXTS[lang]["sup_btn_op"], url=url)])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await msg.answer(EXT_TEXTS[lang]["sup_title"], reply_markup=kb)

@extra_router.callback_query(F.data == "ask_support")
async def ask_sup_btn(cb: types.CallbackQuery, state: FSMContext):
    lang = get_lang(cb.from_user.id)
    await state.set_state(SupportState.waiting_msg)
    await cb.message.edit_text(EXT_TEXTS[lang]["sup_ask"])

@extra_router.message(SupportState.waiting_msg)
async def forward_to_admin(msg: types.Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    lang = get_lang(uid)
    name = msg.from_user.full_name
    uname = f"@{msg.from_user.username}" if msg.from_user.username else "юзернейм йўқ"
    await msg.bot.send_message(
        ADMIN_ID,
        f"📩 <b>Янги мурожаат!</b>\n"
        f"👤 Мижоз: {name} ({uname})\n"
        f"🆔 ID: <code>{uid}</code>\n\n"
        f"💬 <b>Хабар:</b>\n{msg.text}\n\n"
        f"<i>Жавоб бериш учун шу хабарга Reply қилинг.</i>"
    )
    await msg.answer(EXT_TEXTS[lang]["sup_sent"])

# Админ мижоз хабарига Reply қилганда мижозга жавоб юбориш
@extra_router.message(F.from_user.id == ADMIN_ID, F.reply_to_message)
async def admin_reply_support(msg: types.Message):
    orig = msg.reply_to_message.text or ""
    if "🆔 ID:" in orig:
        try:
            uid_str = orig.split("🆔 ID:")[1].splitlines()[0].strip()
            target_id = int(uid_str)
            target_lang = get_lang(target_id)
            await msg.bot.send_message(target_id, EXT_TEXTS[target_lang]["sup_reply"].format(text=msg.text))
            await msg.answer("✅ Жавобингиз мижозга юборилди!")
        except Exception as e:
            await msg.answer(f"⚠️ Жавоб юборишда хатолик: {e}")
