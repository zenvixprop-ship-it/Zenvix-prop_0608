import logging
import sqlite3
from pathlib import Path
from typing import Optional

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).with_name("zenvix_mt5.db")
mt5_router = Router(name="mt5_router")


class AddMT5State(StatesGroup):
    waiting_for_accounts = State()


def init_mt5_db(db_path: Path = DB_PATH) -> None:
    """Тайёр MT5 аккаунтлар базасини яратади."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS mt5_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                challenge_key TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                server TEXT NOT NULL,
                is_used INTEGER DEFAULT 0,
                user_id INTEGER DEFAULT NULL
            )
            """
        )
        conn.commit()


@mt5_router.message(Command("add_mt5"))
async def cmd_add_mt5(message: types.Message, state: FSMContext, admin_ids: list[int] = None) -> None:
    if not message.from_user:
        return
    if not admin_ids or message.from_user.id not in admin_ids:
        await message.answer(f"⛔ Сизда рухсат йўқ. Сизнинг ID: <code>{message.from_user.id}</code>", parse_mode="HTML")
        return

    await message.answer(
        "📥 <b>Янги MT5 аккаунтларни юклаш</b>\n\n"
        "Ҳар бир аккаунтни янги қатордан юборинг:\n"
        "<code>Тариф | Логин | Парол | Сервер</code>",
        parse_mode="HTML",
    )
    await state.set_state(AddMT5State.waiting_for_accounts)

@mt5_router.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Бекор қилинди.")


@mt5_router.message(AddMT5State.waiting_for_accounts)
async def process_mt5_list(message: types.Message, state: FSMContext) -> None:
    if not message.text:
        return

    init_mt5_db()
    lines = message.text.strip().split("\n")
    added = 0
    errors = []

    with sqlite3.connect(DB_PATH) as conn:
        for idx, line in enumerate(lines, start=1):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) != 4:
                errors.append(f"{idx}-қатор: формат нотўғри")
                continue

            challenge_key, login, password, server = parts
            try:
                conn.execute(
                    "INSERT INTO mt5_accounts (challenge_key, login, password, server) VALUES (?, ?, ?, ?)",
                    (challenge_key, login, password, server),
                )
                added += 1
            except sqlite3.IntegrityError:
                errors.append(f"{idx}-қатор: {login} аллақачон базада бор")
        conn.commit()

    await state.clear()
    report = f"✅ <b>{added} та</b> MT5 аккаунт қўшилди!"
    if errors:
        report += "\n\n⚠️ <b>Хатолар:</b>\n" + "\n".join(errors)
    await message.answer(report, parse_mode="HTML")


def assign_mt5_account(
    user_id: int,
    challenge_key: str,
    db_path: Path = DB_PATH,
) -> Optional[dict]:
    """Базадан 1 та бўш тайёр аккаунтни олиб мижозга бириктиради."""
    init_mt5_db(db_path)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, login, password, server
            FROM mt5_accounts
            WHERE challenge_key = ? AND is_used = 0
            LIMIT 1
            """,
            (str(challenge_key),),
        ).fetchone()

        if not row:
            return None

        acc_id, login, password, server = row
        conn.execute(
            "UPDATE mt5_accounts SET is_used = 1, user_id = ? WHERE id = ?",
            (user_id, acc_id),
        )
        conn.commit()

    logger.info("MT5 аккаунт бириктирилди: user_id=%s, login=%s", user_id, login)
    return {
        "user_id": user_id,
        "challenge_key": challenge_key,
        "login": login,
        "password": password,
        "server": server,
        "status": "assigned",
    }


@mt5_router.message(Command("mt5"))
async def cmd_mt5_status(message: types.Message) -> None:
    """Мижоз ўзининг MT5 аккаунтини кўриши учун."""
    if not message.from_user:
        return

    init_mt5_db()
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            """
            SELECT challenge_key, login, password, server
            FROM mt5_accounts
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (message.from_user.id,),
        ).fetchone()

    if not row:
        await message.answer("Сизга ҳали MT5 аккаунт бириктирилмаган.")
        return

    challenge_key, login, password, server = row
    await message.answer(
        f"<b>Сизнинг MT5 аккаунтингиз:</b>\n"
        f"Тариф: <code>{challenge_key}</code>\n"
        f"Login: <code>{login}</code>\n"
        f"Password: <code>{password}</code>\n"
        f"Server: <code>{server}</code>",
        parse_mode="HTML",
    )
