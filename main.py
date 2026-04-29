import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

from utils import get_movies_by_genre, search_actor_movies, get_ai_recommendation

# Load environment variables
load_dotenv()

# Bot token
BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBAPP_HOST = os.getenv("WEBAPP_HOST", "0.0.0.0")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8000"))

# Setup logging
logging.basicConfig(level=logging.INFO)

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Categories mapping for UI
CATEGORIES = {
    "drama": "Drama 🎭",
    "ko'cha janjal": "Jangari (Ko'cha janjal) 👊",
    "sevgi": "Sevgi (Romance) ❤️",
    "qo'rqinchli": "Qo'rqinchli 👻",
    "komediya": "Komediya 😂"
}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = ReplyKeyboardBuilder()
    builder.button(text="Kategoriyalar 📂")
    builder.button(text="Aktyor bo'yicha qidirish 🔍")
    builder.button(text="AI Tavsiya 🤖")
    builder.adjust(2, 1)
    
    await message.answer(
        "Salom! Men kino tavsiya qiluvchi botman.\n\n"
        "Kategoriyani tanlang, aktyor ismini yozing yoki AI dan so'rang.",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )

@dp.message(F.text == "Kategoriyalar 📂")
async def show_categories(message: types.Message):
    builder = InlineKeyboardBuilder()
    for key, value in CATEGORIES.items():
        builder.button(text=value, callback_data=f"genre_{key}")
    builder.adjust(1)
    
    await message.answer("Janrni tanlang:", reply_markup=builder.as_markup())

@dp.callback_query(F.data.startswith("genre_"))
async def process_genre(callback: types.CallbackQuery):
    genre_key = callback.data.split("_", 1)[1]
    genre_name = CATEGORIES.get(genre_key, genre_key)
    
    await callback.message.edit_text(f"🔍 {genre_name} bo'yicha kinolarni qidiryapman...")
    
    movies = await asyncio.to_thread(get_movies_by_genre, genre_key)
    
    if not movies:
        await callback.message.edit_text("Afsuski, hech narsa topilmadi.")
        return
    
    response = f"🎬 *{genre_name} bo'yicha kinolar ro'yxati:*\n\n"
    for title in movies:
        response += f"🔹 {title}\n"
    
    await callback.message.edit_text(response, parse_mode="Markdown")

@dp.message(F.text == "Aktyor bo'yicha qidirish 🔍")
async def search_actor_prompt(message: types.Message):
    await message.answer("Aktyor ismini yozing (masalan: Will Smith):")

@dp.message(F.text == "AI Tavsiya 🤖")
async def ai_recommendation_prompt(message: types.Message):
    await message.answer("Qanday janr yoki mavzudagi kino qidiryapsiz? Batafsil yozsangiz, AI sizga mosini topib beradi.")

@dp.message()
async def handle_text_queries(message: types.Message):
    if message.text.startswith("/") or message.text in ["Kategoriyalar 📂", "Aktyor bo'yicha qidirish 🔍", "AI Tavsiya 🤖"]:
        return

    # Check if user is asking for AI recommendation or searching actor
    # For now, let's use Gemini for any general text that doesn't look like a simple command
    
    wait_msg = await message.answer("🔍 Qidiryapman...")
    
    # Simple heuristic: if it's more than 2 words, use Gemini, otherwise try Actor Search first
    words = message.text.split()
    
    if len(words) > 2:
        # Use Gemini
        result = await asyncio.to_thread(get_ai_recommendation, message.text)
        await wait_msg.edit_text(result)
    else:
        # Try actor search first
        result = await asyncio.to_thread(search_actor_movies, message.text)
        
        if result and result['movies']:
            response = f"🎭 *{result['name']}* ishtirokidagi kinolar:\n\n"
            for title in result['movies']:
                response += f"🎬 {title}\n"
            
            if len(response) > 4000:
                response = response[:4000] + "\n... va boshqalar."
            await wait_msg.edit_text(response, parse_mode="Markdown")
        else:
            # If actor not found, try Gemini anyway
            result = await asyncio.to_thread(get_ai_recommendation, message.text)
            await wait_msg.edit_text(result)

async def on_startup(bot: Bot):
    if WEBHOOK_URL:
        await bot.set_webhook(f"{WEBHOOK_URL}/webhook", drop_pending_updates=True)
        logging.info(f"Webhook set to: {WEBHOOK_URL}/webhook")

def main():
    if WEBHOOK_URL:
        dp.startup.register(on_startup)
        app = web.Application()
        
        webhook_requests_handler = SimpleRequestHandler(
            dispatcher=dp,
            bot=bot,
        )
        # Register webhook handler on application
        webhook_requests_handler.register(app, path="/webhook")
        
        # Mount dispatcher startup and shutdown hooks to aiohttp app
        setup_application(app, dp, bot=bot)
        
        # Start aiohttp server
        logging.info(f"Starting web app on {WEBAPP_HOST}:{WEBAPP_PORT}")
        web.run_app(app, host=WEBAPP_HOST, port=WEBAPP_PORT)
    else:
        # Fallback to polling
        async def run_polling():
            await bot.delete_webhook(drop_pending_updates=True)
            logging.info("Starting polling...")
            await dp.start_polling(bot)
            
        asyncio.run(run_polling())

if __name__ == "__main__":
    main()
