import asyncio
import logging
import json
import os

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.client.bot import DefaultBotProperties

# ================== CONFIG ==================
load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN .env ichida topilmadi!")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher(storage=MemoryStorage())

# ================== LOAD JSON ==================
def load_data():
    try:
        with open("universities.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            return data["universities"]
    except Exception as e:
        print("JSON xato:", e)
        return []

# ================== FSM ==================
class Form(StatesGroup):
    subject1 = State()
    subject2 = State()
    score = State()

# ================== START ==================
@dp.message(CommandStart())
async def start(message: types.Message, state: FSMContext):

    subjects = ["Matematika", "Fizika", "Biologiya", "Kimyo", "Tarix", "Ingliz tili"]

    kb = ReplyKeyboardBuilder()
    for s in subjects:
        kb.add(types.KeyboardButton(text=s))
    kb.adjust(2)

    await message.answer(
        "🎓 <b>OTM Navigator</b>\n\n"
        "📚 1-fanni tanlang:",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )

    await state.set_state(Form.subject1)

# ================== SUBJECT 1 ==================
@dp.message(Form.subject1)
async def get_sub1(message: types.Message, state: FSMContext):
    await state.update_data(sub1=message.text)
    await message.answer("📚 2-fanni tanlang:")
    await state.set_state(Form.subject2)

# ================== SUBJECT 2 ==================
@dp.message(Form.subject2)
async def get_sub2(message: types.Message, state: FSMContext):
    await state.update_data(sub2=message.text)
    await message.answer("📝 Ballingizni kiriting:")
    await state.set_state(Form.score)

# ================== SCORE ==================
@dp.message(Form.score)
async def show_results(message: types.Message, state: FSMContext):

    try:
        user_score = float(message.text.replace(",", "."))
    except:
        await message.answer("⚠️ Ballni to'g'ri kiriting!")
        return

    data = await state.get_data()
    universities = load_data()

    builder = InlineKeyboardBuilder()
    found = False

    for uni in universities:

        if set([f.lower() for f in uni["fanlar"]]) == set([data["sub1"].lower(), data["sub2"].lower()]):

            if isinstance(uni["grant_ball"], (int, float)) and user_score >= uni["grant_ball"]:
                status = "🟢 Grant"
            elif isinstance(uni["kontrakt_ball"], (int, float)) and user_score >= uni["kontrakt_ball"]:
                status = "🟡 Kontrakt"
            else:
                status = "🔵 Tavsiya"

            builder.button(
                text=f"{uni['nomi']} ({status})",
                callback_data=f"info_{uni['id']}"
            )

            found = True

    builder.adjust(1)

    if found:
        # Natijalar xabarini saqlaymiz
        await state.update_data(score=user_score)
        sent = await message.answer(
            "👇 <b>Mos OTM lar:</b>",
            reply_markup=builder.as_markup()
        )
        # Ro'yxat xabar id sini saqlaymiz
        await state.update_data(list_message_id=sent.message_id)
    else:
        await message.answer("😔 Mos OTM topilmadi.")

    await state.clear()

# ================== INLINE INFO ==================
@dp.callback_query(F.data.startswith("info_"))
async def show_info(call: types.CallbackQuery):

    try:
        uni_id = int(call.data.split("_")[1])
    except:
        await call.answer()
        return

    universities = load_data()
    uni = next((u for u in universities if u["id"] == uni_id), None)

    if not uni:
        await call.answer("Ma'lumot topilmadi")
        return

    text = (
        f"🏛 <b>{uni['nomi']}</b>\n"
        f"📍 Viloyat: {uni['viloyat']}\n"
        f"📚 Fanlar: {', '.join(uni['fanlar'])}\n\n"
        f"🟢 Grant: {uni['grant_ball']}\n"
        f"🟡 Kontrakt: {uni['kontrakt_ball']}\n"
        f"💰 Narx: {uni['kontrakt_narxi']}"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Orqaga", callback_data=f"back_{uni['fanlar'][0].lower()}_{uni['fanlar'][1].lower()}")
    builder.adjust(1)

    await call.message.edit_text(text, reply_markup=builder.as_markup())
    await call.answer()

# ================== BACK TO LIST ==================
@dp.callback_query(F.data.startswith("back_"))
async def back_to_list(call: types.CallbackQuery):

    parts = call.data.split("_", 1)
    fans_raw = parts[1]  # "matematika_fizika"
    fan_list = fans_raw.split("_")

    universities = load_data()
    builder = InlineKeyboardBuilder()
    found = False

    for uni in universities:
        uni_fans = set(f.lower() for f in uni["fanlar"])
        if uni_fans == set(fan_list):
            builder.button(
                text=f"{uni['nomi']}",
                callback_data=f"info_{uni['id']}"
            )
            found = True

    builder.adjust(1)

    if found:
        await call.message.edit_text(
            "👇 <b>Mos OTM lar:</b>",
            reply_markup=builder.as_markup()
        )
    else:
        await call.message.edit_text("😔 Mos OTM topilmadi.")

    await call.answer()

# ================== MAIN ==================
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())