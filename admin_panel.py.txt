import asyncio, os, sqlite3
from pathlib import Path
from aiogram import Router, F, types, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

admin_router = Router()
BOT_DB = Path(__file__).with_name("zenvix_bot.db")
MT5_DB = Path(__file__).with_name("zenvix_mt5.db")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "7893532460"))

class AdminState(StatesGroup):
    broadcast = State()
    add_promo = State()
    add_mt5 = State()

def admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="adm_stats"),
         InlineKeyboardButton(text="📢 Рассилка", callback_data="adm_bc")],
        [InlineKeyboardButton(text="➕ MT5 қўшиш", callback_data="adm_mt5"),
         InlineKeyboardButton(text="🎟 Промокод қўшиш", callback_data="adm_promo")],
        [InlineKeyboardButton(text="💾 Ҳозир Backup олиш", callback_data="adm_backup")]
    ])

# --- BACKUP YUBORISH FUNKSIYASI ---
async def send_db_backup(bot: Bot, reason: str = "Авто-Backup"):
    for db_file in [BOT_DB, MT5_DB]:
        if db_file.exists() and db_file.stat().st_size > 0:
            try:
                await bot.send_document(
                    ADMIN_ID,
                    FSInputFile(db_file),
                    caption=f"💾 <b>{reason}</b>: <code>{db_file.name}</code>"
                )
            except Exception:
                pass

async def auto_backup_loop(bot: Bot):
    while True:
        await asyncio.sleep(6 * 3600)  # Har 6 soatda backup
        await send_db_backup(bot, "Режали 6 соатлик Backup")

# --- /ADMIN KOMANDASI ---
@admin_router.message(Command("admin"), F.from_user.id == ADMIN_ID)
async def cmd_admin(msg: types.Message, state: FSMContext):
    await state.clear()
    await msg.answer("🛠 <b>Zenvix Prop — Админ Панел</b>\nКеракли бўлимни танланг:", reply_markup=admin_kb())

# 1. STATISTIKA
@admin_router.callback_query(F.data == "adm_stats", F.from_user.id == ADMIN_ID)
async def adm_stats(cb: types.CallbackQuery):
    with sqlite3.connect(BOT_DB) as conn:
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        orders = conn.execute("SELECT COUNT(*), COALESCE(SUM(final_price), 0) FROM orders WHERE status='approved'").fetchone()
        pending = conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    free_mt5 = 0
    if MT5_DB.exists():
        with sqlite3.connect(MT5_DB) as conn:
            try:
                free_mt5 = conn.execute("SELECT COUNT(*) FROM mt5_accounts WHERE user_id IS NULL OR user_id = 0").fetchone()[0]
            except Exception:
                pass
    text = (
        f"📊 <b>Лойиҳа статистикаси:</b>\n\n"
        f"👥 Жами фойдаланувчилар: <b>{users} та</b>\n"
        f"✅ Тасдиқланган савдолар: <b>{orders[0]} та</b>\n"
        f"💰 Умумий тушум: <b>{orders[1]:,} сўм</b>\n"
        f"⏳ Кутилаётган тўловлар: <b>{pending} та</b>\n"
        f"🔑 Бўш MT5 аккаунтлар: <b>{free_mt5} та</b>"
    )
    await cb.message.edit_text(text, reply_markup=admin_kb())

# 2. RASSILKA (BROADCAST)
@admin_router.callback_query(F.data == "adm_bc", F.from_user.id == ADMIN_ID)
async def adm_bc_start(cb: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdminState.broadcast)
    await cb.message.edit_text("📢 <b>Барча фойдаланувчиларга юбориладиган хабарни ёзинг</b> (расм + матн ҳам юбориш мумкин):\n\n<i>Бекор қилиш учун /admin ёзинг.</i>")

@admin_router.message(AdminState.broadcast, F.from_user.id == ADMIN_ID)
async def adm_bc_send(msg: types.Message, state: FSMContext):
    await state.clear()
    with sqlite3.connect(BOT_DB) as conn:
        uids = [r[0] for r in conn.execute("SELECT user_id FROM users").fetchall()]
    ok, fail = 0, 0
    status_msg = await msg.answer(f"⏳ Хабар юборилмоқда (0/{len(uids)})...")
    for uid in uids:
        try:
            await msg.copy_to(uid)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await status_msg.edit_text(f"✅ <b>Рассилка якунланди!</b>\n\n📨 Етиб борди: <b>{ok} та</b>\n❌ Блоклаган/хато: <b>{fail} та</b>", reply_markup=admin_kb())

# 3. PROMOKOD QO'SHISH
@admin_router.callback_query(F.data == "adm_promo", F.from_user.id == ADMIN_ID)
async def adm_promo_start(cb: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdminState.add_promo)
    await cb.message.edit_text("🎟 <b>Промокод ва чегирма фоизини битта қаторда ёзинг:</b>\n\nМисол: <code>ZENVIX20 20</code>")

@admin_router.message(AdminState.add_promo, F.from_user.id == ADMIN_ID)
async def adm_promo_save(msg: types.Message, state: FSMContext):
    try:
        code, pct = msg.text.strip().split()
        code = code.upper()
        pct = int(pct)
        assert 1 <= pct <= 99
    except Exception:
        return await msg.answer("❌ Формат хато! Мисол: <code>SALE15 15</code>")
    with sqlite3.connect(BOT_DB) as conn:
        conn.execute("INSERT OR REPLACE INTO promo_codes (code, discount_percent) VALUES (?, ?)", (code, pct))
    await state.clear()
    await msg.answer(f"✅ Промокод сақланди: <b>{code}</b> ({pct}% чегирма)", reply_markup=admin_kb())

# 4. MT5 HISOB QO'SHISH
@admin_router.callback_query(F.data == "adm_mt5", F.from_user.id == ADMIN_ID)
async def adm_mt5_start(cb: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdminState.add_mt5)
    await cb.message.edit_text(
        "➕ <b>Янги MT5 аккаунт маълумотларини қуйидаги форматда юборинг:</b>\n\n"
        "<code>тариф login password server</code>\n\n"
        "Мисол: <code>5k 50123456 Pass123! Exness-MT5Trial8</code>\n"
        "<i>(Тарифлар: 5k, 10k, 25k, 50k)</i>"
    )

@admin_router.message(AdminState.add_mt5, F.from_user.id == ADMIN_ID)
async def adm_mt5_save(msg: types.Message, state: FSMContext):
    try:
        key, login, password, server = msg.text.strip().split(maxsplit=3)
        key = key.lower()
        assert key in ["5k", "10k", "25k", "50k"]
    except Exception:
        return await msg.answer("❌ Формат хато! Мисол:\n<code>5k 50123456 Pass123! Exness-MT5Trial8</code>")
    with sqlite3.connect(MT5_DB) as conn:
        conn.execute(
            "INSERT INTO mt5_accounts (challenge_key, login, password, server) VALUES (?, ?, ?, ?)",
            (key, login, password, server)
        )
    await state.clear()
    await send_db_backup(msg.bot, "Янги MT5 қўшилди")
    await msg.answer(f"✅ <b>{key}</b> тарифи учун MT5 аккаунт базага қўшилди!", reply_markup=admin_kb())

# 5. QO'LDA BACKUP OLISH
@admin_router.callback_query(F.data == "adm_backup", F.from_user.id == ADMIN_ID)
async def adm_backup_now(cb: types.CallbackQuery):
    await send_db_backup(cb.bot, "Қўлда олинган Backup")
    await cb.answer("✅ База файллари юборилди!", show_alert=True)

# 6. CHEKNI RAD ETISH
@admin_router.callback_query(F.data.startswith("rej_"), F.from_user.id == ADMIN_ID)
async def reject_order(cb: types.CallbackQuery):
    oid = int(cb.data.split("_")[1])
    with sqlite3.connect(BOT_DB) as conn:
        row = conn.execute("SELECT user_id, status FROM orders WHERE id=?", (oid,)).fetchone()
        if not row or row[1] != "pending":
            return await cb.answer("Бу буюртма аллақачон кўрилган", show_alert=True)
        conn.execute("UPDATE orders SET status='rejected' WHERE id=?", (oid,))
        lang_row = conn.execute("SELECT lang FROM users WHERE user_id=?", (row[0],)).fetchone()
        lang = lang_row[0] if lang_row else "uz"
    msg_txt = (
        "❌ <b>Тўловингиз рад этилди.</b>\nЧек нотўғри ёки маблағ тушмаган. Саволлар бўлса, қўллаб-қувватлаш бўлимига мурожаат қилинг."
        if lang == "uz" else
        "❌ <b>Ваш платеж отклонен.</b>\nЧек некорректен или средства не поступили. По вопросам обратитесь в поддержку."
    )
    try:
        await cb.bot.send_message(row[0], msg_txt)
    except Exception:
        pass
    await cb.message.edit_caption(caption=(cb.message.caption or "") + "\n\n❌ РАД ЭТИЛДИ")
