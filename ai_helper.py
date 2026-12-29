import os
from io import BytesIO
from PIL import Image
from google import genai
from google.genai import types

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """
Сен Zenvix Prop (проп-трейдинг компанияси) расмий AI ёрдамчисисан.
Вазифанг: мижозларга хушмуомала, қисқа (3-4 гап) ва аниқ жавоб бериш.

Тарифлар ва нархлар:
- $5,000 Challenge — 450,000 сўм
- $10,000 Challenge — 850,000 сўм
- $25,000 Challenge — 1,800,000 сўм
- $50,000 Challenge — 3,200,000 сўм

Қоидалар:
- Кунлик максимал зарар (Daily Drawdown): 5%.
- Умумий максимал зарар (Max Drawdown): 10%.
- Фоиз нисбати (Profit Split): 80% трейдерга, 20% компанияга.
- Тўлов тасдиқлангандан сўнг MT5 логин ва пароллари автоматик берилади.

Муҳим:
1. Мижоз қайси тилда ёзса (ўзбек ёки рус), ўша тилда жавоб бер.
2. Агар молиявий низо бўлса ёки жавобни билмасанг, "💬 Қўллаб-қувватлаш" бўлими орқали Админга ёзишни тавсия қил.
"""

async def ask_ai_support(user_text: str) -> str:
    try:
        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.4,
            ),
        )
        return response.text
    except Exception:
        return "⚠️ Ҳозирча AI ёрдамчи банд. Илтимос, бироздан сўнг уриниб кўринг."

async def analyze_receipt_image(image_bytes: bytes) -> str:
    try:
        image = Image.open(BytesIO(image_bytes))
        prompt = (
            "Ушбу тўлов чеки (скриншот) расмини текшир ва қисқа жавоб бер:\n"
            "1. Ҳолати: Тўлов муваффақиятлими (Успешно / Оплачено)?\n"
            "2. Суммаси: Қанча пул ўтказилган?\n"
            "3. Вақти ва санаси: Қачон ўтказилган?\n"
            "4. Қабул қилувчи карта охирги 4 та рақами (кўринса).\n"
            "Агар расм чекка ўхшамаса, '⚠️ Бу тўлов чеки эмас!' деб ёз."
        )
        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=,
            config=types.GenerateContentConfig(temperature=0.1),
        )
        return response.text
    except Exception as e:
        return f"⚠️ AI чекни ўқий олмади: {str(e)}"
