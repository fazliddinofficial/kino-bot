import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command

# Konfiguratsiyani to'g'ridan-to'g'ri o'qish
import os
from dotenv import load_dotenv
load_dotenv()

API_TOKEN = os.getenv("API_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

# Boshqa modullarni import qilish
from handlers import (
    start_handler,
    admin_command_handler,
    check_subscription_handler,
    admin_add_movie_handler,
    admin_add_series_handler,
    admin_list_movies_handler,
    admin_list_series_handler,
    admin_statistics_handler,
    admin_delete_handler,
    admin_back_to_panel_handler,
    admin_exit_handler,
    admin_cancel_handler,
    admin_add_part_handler,
    admin_complete_handler,
    admin_video_handler,
    admin_text_handler,
    user_code_handler,
    series_page_handler,
    season_handler,
    watch_part_handler,
    no_action_handler
)

async def main():
    # Token tekshirish
    if not API_TOKEN:
        print("❌ API_TOKEN .env faylda topilmadi!")
        return
    
    bot = Bot(token=API_TOKEN)
    dp = Dispatcher(bot=bot)

    # /start komandasi
    dp.message.register(start_handler, Command("start"))
    
    # /admin komandasi
    dp.message.register(admin_command_handler, Command("admin"))

    # 🔴 ADMIN uchun handlerlar
    dp.message.register(admin_video_handler, F.video, F.from_user.id == ADMIN_ID)
    dp.message.register(admin_text_handler, F.text, F.from_user.id == ADMIN_ID)
    
    # 👤 Foydalanuvchi uchun handlerlar
    dp.message.register(user_code_handler, F.text.regexp(r'^[A-Za-z0-9]+$'))  # Faqat kodlar

    # 🔄 Obuna tekshirish tugmasi
    dp.callback_query.register(check_subscription_handler, F.data == "check_sub")
    
    # 📺 Serial sahifa tugmalari
    dp.callback_query.register(series_page_handler, F.data.startswith("series_page:"))
    dp.callback_query.register(season_handler, F.data.startswith("season:"))
    dp.callback_query.register(watch_part_handler, F.data.startswith("watch_part:"))
    dp.callback_query.register(no_action_handler, F.data == "no_action")
    
    # 👑 ADMIN PANEL tugmalari
    dp.callback_query.register(admin_add_movie_handler, F.data == "admin_add_movie")
    dp.callback_query.register(admin_add_series_handler, F.data == "admin_add_series")
    dp.callback_query.register(admin_list_movies_handler, F.data == "admin_list_movies")
    dp.callback_query.register(admin_list_series_handler, F.data == "admin_list_series")
    dp.callback_query.register(admin_statistics_handler, F.data == "admin_statistics")
    dp.callback_query.register(admin_delete_handler, F.data == "admin_delete")
    dp.callback_query.register(admin_back_to_panel_handler, F.data == "admin_back_to_panel")
    dp.callback_query.register(admin_exit_handler, F.data == "admin_exit")
    dp.callback_query.register(admin_cancel_handler, F.data == "admin_cancel")
    dp.callback_query.register(admin_add_part_handler, F.data.startswith("admin_add_part:"))
    dp.callback_query.register(admin_complete_handler, F.data.startswith("admin_complete:"))

    print("🤖 Bot ishga tushmoqda...")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        print(f"❌ Bot ishga tushirishda xatolik: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())