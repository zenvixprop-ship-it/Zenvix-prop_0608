import requests
import pandas as pd
import ta

TWELVEDATA_API_KEY = "9f716cdc303c4ff496832a55f3a6ca85"

def get_xauusd_analysis(timeframe: str = "H1") -> str:
    tf_map = {
        "M15": "15min",
        "H1": "1h",
        "H4": "4h"
    }
    interval = tf_map.get(timeframe, "1h")
    
    domain = "twelvedata" + ".com"
    endpoint = "time_" + "series"
    url = f"https://api.{domain}/{endpoint}?symbol=XAU/USD&interval={interval}&outputsize=100&apikey={TWELVEDATA_API_KEY}"

    try:
        response = requests.get(url, timeout=10).json()
        
        if "values" not in response:
            err_msg = response.get("message", "API дан маълумот келмади.")
            return f"⚠️ <b>Хатолик:</b> {err_msg}"

        df = pd.DataFrame(response["values"]).iloc[::-1].reset_index(drop=True)
        for col in ["open", "high", "low", "close"]:
            df[col] = df[col].astype(float)

        close, high, low = df["close"], df["high"], df["low"]
        current_price = round(close.iloc[-1], 2)

        ema_20 = ta.trend.ema_indicator(close, window=20).iloc[-1]
        ema_50 = ta.trend.ema_indicator(close, window=50).iloc[-1]
        rsi = round(ta.momentum.rsi(close, window=14).iloc[-1], 1)
        atr = round(ta.volatility.average_true_range(high, low, close, window=14).iloc[-1], 2)

        if current_price > ema_20 and ema_20 > ema_50 and rsi < 70:
            signal = "🟢 BUY (Сотиб олиш зонаси)"
            entry_zone = f"{round(current_price - (atr * 0.25), 2)} - {current_price}"
            sl = round(current_price - (atr * 1.5), 2)
            tp1 = round(current_price + (atr * 1.5), 2)
            tp2 = round(current_price + (atr * 3.0), 2)
        elif current_price < ema_20 and ema_20 < ema_50 and rsi > 30:
            signal = "🔴 SELL (Сотиш зонаси)"
            entry_zone = f"{current_price} - {round(current_price + (atr * 0.25), 2)}"
            sl = round(current_price + (atr * 1.5), 2)
            tp1 = round(current_price - (atr * 1.5), 2)
            tp2 = round(current_price - (atr * 3.0), 2)
        else:
            signal = "🟡 КУТИШ (Нейтрал / Флэт)"
            entry_zone, sl, tp1, tp2 = "Аниқ кириш зонаси йўқ", "-", "-", "-"

        return (
            f"👑 <b>ZENVIX VIP — XAU/USD RADAR ({timeframe})</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>Спот нарх:</b> <code>{current_price}</code>\n"
            f"📡 <b>Сигнал:</b> {signal}\n"
            f"📈 <b>RSI (14):</b> <code>{rsi}</code> | <b>ATR:</b> <code>{atr}</code>\n\n"
            f"🎯 <b>Савдо зоналари:</b>\n"
            f"🔹 <b>Кириш (Zone):</b> <code>{entry_zone}</code>\n"
            f"🛑 <b>Stop Loss:</b> <code>{sl}</code>\n"
            f"✅ <b>Take Profit 1:</b> <code>{tp1}</code>\n"
            f"✅ <b>Take Profit 2:</b> <code>{tp2}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"⚠️ <i>Эслатма: Бу техник индикатор таҳлили, молиявий маслаҳат эмас.</i>"
        )

    except Exception as e:
        return f"⚠️ Тизимда хатолик: {e}"
