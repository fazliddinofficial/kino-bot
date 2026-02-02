from aiogram import Bot, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from config import CHANNEL_ID, CHANNEL_LINK, ADMIN_ID, INSTAGRAM_LINK, BOT_USERNAME
from database import (
    add_movie, get_movie, get_series_parts, get_series_part_video,
    add_series_part, complete_series, delete_movie, get_all_movies,
    get_series_info, get_series_seasons, get_series_list, get_statistics,
    add_user, update_user_activity
)

# ================== OBUNA TUGMALARI ==================
def subscribe_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="1 - kanal", url=CHANNEL_LINK)],
            [InlineKeyboardButton(text="2 - kanal", url=INSTAGRAM_LINK)],
            [InlineKeyboardButton(text="🔄 Tekshirish", callback_data="check_sub")]
        ]
    )

# ================== ADMIN PANEL TUGMALARI ==================
def admin_panel_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Kino qo'shish", callback_data="admin_add_movie")],
            [InlineKeyboardButton(text="📺 Serial qo'shish", callback_data="admin_add_series")],
            [InlineKeyboardButton(text="📋 Kinolar ro'yxati", callback_data="admin_list_movies")],
            [InlineKeyboardButton(text="📺 Seriallar ro'yxati", callback_data="admin_list_series")],
            [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_statistics")],
            [InlineKeyboardButton(text="❌ Kino/Serial o'chirish", callback_data="admin_delete")],
            [InlineKeyboardButton(text="🚪 Chiqish", callback_data="admin_exit")]
        ]
    )

def admin_cancel_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_cancel")]
        ]
    )

def admin_series_part_keyboard(series_code, next_part=1):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"➕ {next_part}-qism qo'shish", callback_data=f"admin_add_part:{series_code}")],
            [InlineKeyboardButton(text="✅ Serialni tugatish", callback_data=f"admin_complete:{series_code}")],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_back_to_panel")]
        ]
    )

# ================== YANGI: QISMLAR TUGMALARI (5x2 FORMAT) ==================
def part_selection_keyboard(series_code, season, parts, page=1):
    keyboard = []
    
    # Har 5 ta qism uchun bir qator
    for i in range(0, len(parts), 5):
        row = []
        for j in range(5):
            if i + j < len(parts):
                part_num = parts[i + j]["number"]
                # Faqat raqamni ko'rsatamiz
                row.append(InlineKeyboardButton(
                    text=f"{part_num}", 
                    callback_data=f"watch_part:{series_code}:{season}:{part_num}"
                ))
        
        if row:  # Agar qator bo'sh bo'lmasa
            keyboard.append(row)
    
    return keyboard

# ================== FOYDALANUVCHI QO'SHISH VA YANGILASH ==================
async def add_or_update_user(message: types.Message):
    """Foydalanuvchini qo'shish yoki yangilash"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    
    add_user(user_id, username, first_name, last_name)

# ================== OBUNANI TEKSHIRISH ==================
async def is_subscribed(bot: Bot, user_id: int):
    if user_id == ADMIN_ID:
        return True
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# ================== /start ==================
async def start_handler(message: types.Message, bot: Bot):
    # Foydalanuvchini qo'shish/yangilash
    await add_or_update_user(message)
    
    if message.from_user.id == ADMIN_ID:
        await message.answer("👑 Admin panelga xush kelibsiz!", reply_markup=admin_panel_keyboard())
        return
    
    if await is_subscribed(bot, message.from_user.id):
        await message.answer("👋 Assalomu alaykum botimizga xush kelibsiz.\n\n✍🏻 Kino kodini yuboring.")
    else:
        await message.answer(
            "❌ Kechirasiz botimizdan foydalanishdan oldin ushbu kanallarga a'zo bo'lishingiz kerak.",
            reply_markup=subscribe_keyboard()
        )

# ================== /admin ==================
async def admin_command_handler(message: types.Message):
    if message.from_user.id == ADMIN_ID:
        await message.answer("👑 Admin panelga xush kelibsiz!", reply_markup=admin_panel_keyboard())
    else:
        await message.answer("❌ Siz admin emassiz!")

# ================== TEKSHIRISH TUGMASI ==================
async def check_subscription_handler(callback: types.CallbackQuery, bot: Bot):
    # Foydalanuvchi faolligini yangilash
    update_user_activity(callback.from_user.id)
    
    if await is_subscribed(bot, callback.from_user.id):
        await callback.message.delete()
        await bot.send_message(
            callback.from_user.id,
            "👋 Assalomu alaykum botimizga xush kelibsiz.\n\n✍🏻 Kino kodini yuboring."
        )
    else:
        await callback.answer(
            "❌ Avval ko'rsatilgan sahifalarga obuna bo'ling!",
            show_alert=True
        )

# ================== ADMIN PANEL HANDLERLARI ==================

# Admin holatlari saqlash
admin_states = {}

# Admin panelga qaytish
async def admin_back_to_panel_handler(callback: types.CallbackQuery):
    admin_states.pop(callback.from_user.id, None)
    await callback.message.edit_text("👑 Admin panelga xush kelibsiz!", reply_markup=admin_panel_keyboard())
    await callback.answer()

# Admin chiqish
async def admin_exit_handler(callback: types.CallbackQuery):
    admin_states.pop(callback.from_user.id, None)
    await callback.message.delete()
    await callback.answer("Admin panel yopildi")

# Admin bekor qilish
async def admin_cancel_handler(callback: types.CallbackQuery, bot: Bot):
    admin_states.pop(callback.from_user.id, None)
    await callback.message.delete()
    await bot.send_message(callback.from_user.id, "❌ Amal bekor qilindi.", reply_markup=admin_panel_keyboard())
    await callback.answer()

# 1. Kino qo'shish boshlash
async def admin_add_movie_handler(callback: types.CallbackQuery):
    admin_states[callback.from_user.id] = "waiting_movie_video"
    await callback.message.edit_text(
        "🎬 Kino qo'shish:\n\n"
        "1. Avval kino videosini yuboring\n"
        "2. Keyin kino kodi va nomini yuboring (masalan: 101 Interstellar)",
        reply_markup=admin_cancel_keyboard()
    )
    await callback.answer()

# 2. Serial qo'shish boshlash
async def admin_add_series_handler(callback: types.CallbackQuery):
    admin_states[callback.from_user.id] = "waiting_series_info"
    await callback.message.edit_text(
        "📺 Serial qo'shish:\n\n"
        "Avval serial kodi va nomini yuboring (masalan: 201 Dekster Laboratoriyasi)",
        reply_markup=admin_cancel_keyboard()
    )
    await callback.answer()

# 3. Kinolar ro'yxati
async def admin_list_movies_handler(callback: types.CallbackQuery):
    all_movies = get_all_movies()
    
    if not all_movies:
        await callback.message.edit_text("📭 Hozircha hech qanday kino/serial mavjud emas.", reply_markup=admin_panel_keyboard())
        await callback.answer()
        return
    
    text = "📋 Barcha kinolar va seriallar:\n\n"
    
    for i, item in enumerate(all_movies, 1):
        if item["type"] == "kino":
            text += f"{i}. 🎬 {item['name']}\n   Kod: {item['code']} | Yuklash:  {item['views']}\n\n"
        else:
            status = "✅ Tugatilgan" if item["completed"] else "⏳ Davom etmoqda"
            text += f"{i}. 📺 {item['name']}\n   Kod: {item['code']} | Fasillar: {item['total_seasons']} | Qismlar: {item['total_parts']} | {status} |  Yuklash:  {item['views']}\n\n"
    
    await callback.message.edit_text(text, reply_markup=admin_panel_keyboard())
    await callback.answer()

# 4. Seriallar ro'yxati
async def admin_list_series_handler(callback: types.CallbackQuery):
    series_list = get_series_list()
    
    if not series_list:
        await callback.message.edit_text("📭 Hozircha hech qanday serial mavjud emas.", reply_markup=admin_panel_keyboard())
        await callback.answer()
        return
    
    text = "📺 Barcha seriallar:\n\n"
    
    for i, series in enumerate(series_list, 1):
        status = "✅ Tugatilgan" if series["completed"] else "⏳ Davom etmoqda"
        text += f"{i}. {series['name']}\n"
        text += f"   Kod: {series['code']}\n"
        text += f"   Fasillar: {series['total_seasons']}\n"
        text += f"   Qismlar: {series['total_parts']}\n"
        text += f"   Yuklash:  {series['views']}\n"
        text += f"   Holati: {status}\n\n"
    
    await callback.message.edit_text(text, reply_markup=admin_panel_keyboard())
    await callback.answer()

# 5. Statistika
async def admin_statistics_handler(callback: types.CallbackQuery):
    try:
        stats = get_statistics()
        
        if not stats or len(stats) == 0:
            await callback.message.edit_text(
                "📊 Bot statistikasi:\n\n"
                "Hozircha hech qanday ma'lumot mavjud emas.\n"
                "Statistika to'planishi uchun vaqt kerak.",
                reply_markup=admin_panel_keyboard()
            )
            await callback.answer()
            return
        
        text = "📊 Bot statistikasi:\n\n"
        text += f"👥 Jami foydalanuvchilar: {stats.get('total_users', 0)} ta\n"
        text += f"📈 Bugungi faol foydalanuvchilar: {stats.get('active_users_today', 0)} ta\n"
        text += f"🎬 Jami kinolar: {stats.get('total_movies', 0)} ta\n"
        text += f"📺 Jami seriallar: {stats.get('total_series', 0)} ta\n"
        text += f"📈 Jami qismlar: {stats.get('total_episodes', 0)} ta\n"
        text += f"👁 Jami ko'rishlar: {stats.get('total_views', 0)} ta\n"
        text += f"✅ Tugatilgan seriallar: {stats.get('completed_series', 0)} ta\n"
        text += f"⏳ Davom etayotgan seriallar: {stats.get('ongoing_series', 0)} ta\n\n"
        
        # Eng ko'p ko'rilgan kinolar
        if stats.get('top_movies'):
            text += "🏆 Eng ko'p ko'rilgan kinolar:\n"
            for i, movie in enumerate(stats['top_movies'][:5], 1):
                movie_name = movie.get('name', 'Nomalum')
                text += f"{i}. {movie_name} - {movie.get('views', 0)} marta\n"
            text += "\n"
        
        # Eng ko'p ko'rilgan seriallar
        if stats.get('top_series'):
            text += "🏆 Eng ko'p ko'rilgan seriallar:\n"
            for i, series in enumerate(stats['top_series'][:5], 1):
                status = "✅" if series.get('completed') else "⏳"
                series_name = series.get('name', 'Nomalum')
                text += f"{i}. {series_name} - {series.get('views', 0)} marta {status}\n"
        
        await callback.message.edit_text(text, reply_markup=admin_panel_keyboard())
    except Exception as e:
        print(f"Statistika xatosi: {e}")
        await callback.message.edit_text(
            "📊 Bot statistikasi:\n\n"
            "Statistika yuklanayotganda xatolik yuz berdi.\n"
            "Iltimos, keyinroq urinib ko'ring.",
            reply_markup=admin_panel_keyboard()
        )
    
    await callback.answer()

# 6. O'chirish
async def admin_delete_handler(callback: types.CallbackQuery):
    admin_states[callback.from_user.id] = "waiting_delete_code"
    await callback.message.edit_text(
        "❌ Kino/Serial o'chirish:\n\n"
        "O'chirmoqchi bo'lgan kino/serial kodingizni yuboring:",
        reply_markup=admin_cancel_keyboard()
    )
    await callback.answer()

# 7. Video qabul qilish (admin uchun)
async def admin_video_handler(message: types.Message, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        return
    
    user_id = message.from_user.id
    
    if user_id in admin_states:
        state = admin_states[user_id]
        
        if state == "waiting_movie_video":
            admin_states[user_id] = {"state": "waiting_movie_info", "video_id": message.video.file_id}
            await message.answer("✅ Video qabul qilindi. Endi kino kodi va nomini yuboring (masalan: 101 Interstellar):", reply_markup=admin_cancel_keyboard())
        
        elif isinstance(state, dict) and state.get("state") == "waiting_series_part":
            series_code = state["series_code"]
            season = state.get("season", 1)
            part_number = state.get("part_number", 1)
            video_id = message.video.file_id
            
            # Serial qismini qo'shish
            if add_series_part(series_code, season, part_number, video_id):
                series_info = get_series_info(series_code)
                
                # Keyingi qismga o'tish
                next_part = part_number + 1
                admin_states[user_id] = {
                    "state": "adding_series_parts",
                    "series_code": series_code,
                    "season": season,
                    "next_part": next_part
                }
                
                keyboard = admin_series_part_keyboard(series_code, next_part)
                
                await message.answer(
                    f"✅ {season}-fasil {part_number}-qism qo'shildi!\n\n"
                    f"Serial: {series_info['name']}\n"
                    f"Fasil: {season}\n"
                    f"Jami qismlar: {series_info['total_parts']}\n\n"
                    f"Keyingi qism raqami: {next_part}",
                    reply_markup=keyboard
                )
            else:
                await message.answer("❌ Xatolik: Serial topilmadi.", reply_markup=admin_panel_keyboard())
    
    else:
        await message.answer("❌ Avval admin panelidan amalni tanlang.", reply_markup=admin_panel_keyboard())

# 8. Matn qabul qilish (admin uchun)
async def admin_text_handler(message: types.Message, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        return
    
    user_id = message.from_user.id
    
    if user_id in admin_states:
        state = admin_states[user_id]
        
        # Kino ma'lumotlari
        if isinstance(state, dict) and state.get("state") == "waiting_movie_info":
            try:
                parts = message.text.split(" ", 1)
                if len(parts) < 2:
                    await message.answer("❌ Format: KOD NOM (masalan: 101 Interstellar)", reply_markup=admin_cancel_keyboard())
                    return
                
                code, name = parts[0], parts[1]
                video_id = state["video_id"]
                
                add_movie(code, video_id, name=name, is_series=False)
                del admin_states[user_id]
                
                await message.answer(f"✅ Kino muvaffaqiyatli qo'shildi!\n🎬 Kod: {code}\n🎞 Nom: {name}", reply_markup=admin_panel_keyboard())
            
            except Exception as e:
                await message.answer(f"❌ Xatolik: {str(e)}", reply_markup=admin_panel_keyboard())
        
        # Serial ma'lumotlari
        elif state == "waiting_series_info":
            try:
                parts = message.text.split(" ", 1)
                if len(parts) < 2:
                    await message.answer("❌ Format: KOD NOM (masalan: 201 Dekster Laboratoriyasi)", reply_markup=admin_cancel_keyboard())
                    return
                
                code, name = parts[0], parts[1]
                
                # Serial asosini yaratish
                add_movie(code, "", name=name, is_series=True)
                
                # Avval fasil va qism raqamini so'rash
                admin_states[user_id] = {
                    "state": "waiting_series_season_part",
                    "series_code": code,
                    "name": name
                }
                
                await message.answer(
                    f"✅ Serial asosi yaratildi!\n📺 Kod: {code}\n🎬 Nom: {name}\n\n"
                    f"Endi fasil va qism raqamini kiriting:\n"
                    f"Format: FASIL QISM\n"
                    f"Masalan: 1 1 (1-fasil 1-qism)",
                    reply_markup=admin_cancel_keyboard()
                )
            
            except Exception as e:
                await message.answer(f"❌ Xatolik: {str(e)}", reply_markup=admin_panel_keyboard())
        
        # Serial fasil va qism raqami
        elif isinstance(state, dict) and state.get("state") == "waiting_series_season_part":
            try:
                parts = message.text.split()
                if len(parts) < 2:
                    await message.answer("❌ Format: FASIL QISM (masalan: 1 1)", reply_markup=admin_cancel_keyboard())
                    return
                
                season = int(parts[0])
                part_number = int(parts[1])
                series_code = state["series_code"]
                name = state["name"]
                
                # Qism qo'shish holatiga o'tish
                admin_states[user_id] = {
                    "state": "waiting_series_part",
                    "series_code": series_code,
                    "season": season,
                    "part_number": part_number
                }
                
                await message.answer(
                    f"✅ Ma'lumotlar qabul qilindi!\n\n"
                    f"Serial: {name}\n"
                    f"Fasil: {season}\n"
                    f"Qism: {part_number}\n\n"
                    f"Endi {season}-fasil {part_number}-qism videosini yuboring:",
                    reply_markup=admin_cancel_keyboard()
                )
            
            except ValueError:
                await message.answer("❌ Iltimos, faqat raqam kiriting (masalan: 1 1)", reply_markup=admin_cancel_keyboard())
            except Exception as e:
                await message.answer(f"❌ Xatolik: {str(e)}", reply_markup=admin_panel_keyboard())
        
        # O'chirish kodi
        elif state == "waiting_delete_code":
            code = message.text.strip()
            result = delete_movie(code)
            
            del admin_states[user_id]
            
            if result == "kino":
                await message.answer(f"✅ Kino o'chirildi: {code}", reply_markup=admin_panel_keyboard())
            elif result == "serial":
                await message.answer(f"✅ Serial o'chirildi: {code}", reply_markup=admin_panel_keyboard())
            else:
                await message.answer(f"❌ {code} kodli kino/serial topilmadi.", reply_markup=admin_panel_keyboard())
    
    else:
        await message.answer("❌ Avval admin panelidan amalni tanlang.", reply_markup=admin_panel_keyboard())

# 9. Serial qismi qo'shish boshlash
async def admin_add_part_handler(callback: types.CallbackQuery, bot: Bot):
    _, series_code = callback.data.split(":")
    user_id = callback.from_user.id
    
    # Serial mavjudligini tekshirish
    series_info = get_series_info(series_code)
    if not series_info:
        await callback.answer("❌ Serial topilmadi!", show_alert=True)
        return
    
    # Admin holatini o'rnatish
    if user_id in admin_states and isinstance(admin_states[user_id], dict):
        current_state = admin_states[user_id]
        if current_state.get("series_code") == series_code:
            season = current_state.get("season", 1)
            next_part = current_state.get("next_part", 1)
            
            # Avval fasil va qism raqamini so'rash
            admin_states[user_id] = {
                "state": "waiting_series_season_part",
                "series_code": series_code,
                "name": series_info["name"]
            }
            
            await callback.message.edit_text(
                f"➕ Yangi qism qo'shish:\n\n"
                f"Serial: {series_info['name']}\n\n"
                f"Fasil va qism raqamini kiriting:\n"
                f"Format: FASIL QISM\n"
                f"Masalan: {season} {next_part} ({season}-fasil {next_part}-qism)",
                reply_markup=admin_cancel_keyboard()
            )
    
    else:
        # Agar admin holati yo'q bo'lsa, yangi holat yaratish
        admin_states[user_id] = {
            "state": "waiting_series_season_part",
            "series_code": series_code,
            "name": series_info["name"]
        }
        
        await callback.message.edit_text(
            f"➕ Yangi qism qo'shish:\n\n"
            f"Serial: {series_info['name']}\n\n"
            f"Fasil va qism raqamini kiriting:\n"
            f"Format: FASIL QISM\n"
            f"Masalan: 1 1 (1-fasil 1-qism)",
            reply_markup=admin_cancel_keyboard()
        )
    
    await callback.answer()

# 10. Serialni tugatish
async def admin_complete_handler(callback: types.CallbackQuery):
    _, series_code = callback.data.split(":")
    
    if complete_series(series_code):
        series_info = get_series_info(series_code)
        
        # Admin holatini tozalash
        if callback.from_user.id in admin_states:
            del admin_states[callback.from_user.id]
        
        await callback.message.edit_text(
            f"✅ Serial tugatildi!\n\n"
            f"📺 Serial: {series_info['name']}\n"
            f"🔢 Kod: {series_code}\n"
            f"📈 Fasillar: {len(series_info['seasons'])}\n"
            f"🎬 Jami qismlar: {series_info['total_parts']}",
            reply_markup=admin_panel_keyboard()
        )
    else:
        await callback.answer("❌ Serial topilmadi!", show_alert=True)
    
    await callback.answer()

# ================== FOYDALANUVCHI HANDLERLARI ==================

# Serial sahifasi
async def series_page_handler(callback: types.CallbackQuery, bot: Bot):
    # Foydalanuvchi faolligini yangilash
    update_user_activity(callback.from_user.id)
    
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("❌ Noto'g'ri format!", show_alert=True)
        return
    
    _, series_code, season_str, page_str = parts
    season = int(season_str)
    page = int(page_str)
    
    series_data = get_series_parts(series_code, season, page)
    
    if not series_data:
        await callback.answer("❌ Serial topilmadi!", show_alert=True)
        return
    
    # Qismlarni formatlash (faqat raqamlar)
    if series_data["parts"]:
        # Faqat raqamlarni chiqaramiz
        part_numbers = [f"{part['number']}" for part in series_data["parts"]]
        # 5 ta qatorda 2 qator formatda
        if len(part_numbers) <= 5:
            parts_text = "  ".join(part_numbers)
        else:
            first_row = "  ".join(part_numbers[:5])
            second_row = "  ".join(part_numbers[5:10]) if len(part_numbers) > 5 else ""
            parts_text = f"{first_row}\n{second_row}"
    else:
        parts_text = "Hozircha hech qanday qism mavjud emas"
    
    message_text = (
        f"🎬 {series_data['name']}\n"
        f"📺 {season}-fasil | Jami qismlar: {series_data['total_parts']} ta\n"
        f"📄 Sahifa: {series_data['current_page']}/{series_data['total_pages']}\n"
        f"🔢 Kod: {series_code}\n\n"
        f"📋 Qismlar ro'yxati:\n"
        f"{parts_text}"
    )
    
    # Tugmalarni yaratish
    keyboard = []
    
    # Qismlarni tanlash tugmalari (5x2 formatda)
    parts_keyboard = part_selection_keyboard(series_code, season, series_data["parts"], page)
    
    # Sahifa navigatsiyasi
    if series_data["total_pages"] > 1:
        nav_buttons = []
        if series_data["current_page"] > 1:
            nav_buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"series_page:{series_code}:{season}:{series_data['current_page']-1}"))
        
        nav_buttons.append(InlineKeyboardButton(text=f"{series_data['current_page']}/{series_data['total_pages']}", callback_data="no_action"))
        
        if series_data["current_page"] < series_data["total_pages"]:
            nav_buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"series_page:{series_code}:{season}:{series_data['current_page']+1}"))
        
        keyboard.append(nav_buttons)
    
    # Fasillar tugmalari
    seasons = get_series_seasons(series_code)
    if len(seasons) > 1:
        season_buttons = []
        for s in seasons:
            if s == season:
                season_buttons.append(InlineKeyboardButton(text=f"📺 {s}-fasil ✓", callback_data="no_action"))
            else:
                season_buttons.append(InlineKeyboardButton(text=f"📺 {s}-fasil", callback_data=f"series_page:{series_code}:{s}:1"))
        
        # Har bir qatorda 3 ta fasil
        for i in range(0, len(season_buttons), 3):
            keyboard.append(season_buttons[i:i+3])
    
    # Barcha tugmalarni birlashtirish
    final_keyboard = InlineKeyboardMarkup(inline_keyboard=parts_keyboard + keyboard)
    
    await callback.message.edit_text(message_text, reply_markup=final_keyboard)
    await callback.answer()

# Fasil tanlash (eski versiya - yangi versiyada series_page direkt ishlaydi)
async def season_handler(callback: types.CallbackQuery, bot: Bot):
    # Foydalanuvchi faolligini yangilash
    update_user_activity(callback.from_user.id)
    
    try:
        parts = callback.data.split(":")
        if len(parts) >= 3:
            series_code = parts[1]
            season = int(parts[2])
            page = int(parts[3]) if len(parts) > 3 else 1
            
            callback.data = f"series_page:{series_code}:{season}:{page}"
            await series_page_handler(callback, bot)
    except Exception as e:
        await callback.answer(f"❌ Xatolik: {str(e)}", show_alert=True)

# Qismni ko'rish
async def watch_part_handler(callback: types.CallbackQuery, bot: Bot):
    # Foydalanuvchi faolligini yangilash
    update_user_activity(callback.from_user.id)
    
    try:
        parts = callback.data.split(":")
        if len(parts) != 4:
            await callback.answer("❌ Noto'g'ri format!", show_alert=True)
            return
        
        _, series_code, season_str, part_str = parts
        season = int(season_str)
        part_number = int(part_str)
        
        # Video ID ni olish
        video_id = get_series_part_video(series_code, season, part_number)
        
        if video_id:
            series_info = get_series_info(series_code)
            
            await bot.send_video(
                chat_id=callback.from_user.id,
                video=video_id,
                caption=f"🎬 {series_info['name']}\n📺 {season}-fasil {part_number}-qism\n🗂 Yuklash:  {series_info['views']}\n\n 🤖 Bizning bot: @{BOT_USERNAME}"
            )
            
            await callback.answer(f"{part_number}-qism yuklandi!")
        else:
            await callback.answer("❌ Video topilmadi!", show_alert=True)
    except Exception as e:
        await callback.answer(f"❌ Xatolik: {str(e)}", show_alert=True)

# ================== NO ACTION TUGMASI ==================
async def no_action_handler(callback: types.CallbackQuery):
    await callback.answer()

# ================== FOYDALANUVCHI KOD QABUL QILISH ==================
async def user_code_handler(message: types.Message, bot: Bot):
    # Foydalanuvchini qo'shish/yangilash
    await add_or_update_user(message)
    update_user_activity(message.from_user.id)
    
    # Admin emasligini tekshirish
    if message.from_user.id == ADMIN_ID:
        # Admin bo'lsa, kod yuborsa ham admin panelga yo'naltirish
        await admin_command_handler(message)
        return
    
    # Obunani tekshirish
    if not await is_subscribed(bot, message.from_user.id):
        await message.answer(
            "⚠️ Botdan foydalanish uchun obuna bo'lishingiz shart!",
            reply_markup=subscribe_keyboard()
        )
        return
    
    # Kino yoki serial topish
    movie = get_movie(message.text)
    
    if movie:
        if movie.get("is_series", False):
            # Serial bo'lsa, fasillar ro'yxatini ko'rsatish
            seasons = get_series_seasons(message.text)
            
            if seasons:
                series_info = get_series_info(message.text)
                
                # Birinchi fasilni avtomatik tanlash
                first_season = seasons[0]
                series_data = get_series_parts(message.text, first_season, 1)
                
                if not series_data:
                    await message.answer("❌ Bu serial hali hech qanday qismga ega emas.")
                    return
                
                # Qismlarni formatlash (faqat raqamlar)
                if series_data["parts"]:
                    # Faqat raqamlarni chiqaramiz
                    part_numbers = [f"{part['number']}" for part in series_data["parts"]]
                    # 5 ta qatorda 2 qator formatda
                    if len(part_numbers) <= 5:
                        parts_text = "  ".join(part_numbers)
                    else:
                        first_row = "  ".join(part_numbers[:5])
                        second_row = "  ".join(part_numbers[5:10]) if len(part_numbers) > 5 else ""
                        parts_text = f"{first_row}\n{second_row}"
                else:
                    parts_text = "Hozircha hech qanday qism mavjud emas"
                
                message_text = (
                    f"🎬 {series_info['name']}\n"
                    f"📺 {first_season}-fasil | Jami qismlar: {series_data['total_parts']} ta\n"
                    f"📄 Sahifa: {series_data['current_page']}/{series_data['total_pages']}\n"
                    f"🔢 Kod: {message.text}\n\n"
                    f"📋 Qismlar ro'yxati:\n"
                    f"{parts_text}"
                )
                
                # Tugmalarni yaratish
                keyboard = []
                
                # Qismlarni tanlash tugmalari (5x2 formatda)
                parts_keyboard = part_selection_keyboard(message.text, first_season, series_data["parts"], 1)
                
                # Sahifa navigatsiyasi
                if series_data["total_pages"] > 1:
                    nav_buttons = []
                    if series_data["current_page"] > 1:
                        nav_buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"series_page:{message.text}:{first_season}:{series_data['current_page']-1}"))
                    
                    nav_buttons.append(InlineKeyboardButton(text=f"{series_data['current_page']}/{series_data['total_pages']}", callback_data="no_action"))
                    
                    if series_data["current_page"] < series_data["total_pages"]:
                        nav_buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"series_page:{message.text}:{first_season}:{series_data['current_page']+1}"))
                    
                    keyboard.append(nav_buttons)
                
                # Fasillar tugmalari
                if len(seasons) > 1:
                    season_buttons = []
                    for s in seasons:
                        if s == first_season:
                            season_buttons.append(InlineKeyboardButton(text=f"📺 {s}-fasil ✓", callback_data="no_action"))
                        else:
                            season_buttons.append(InlineKeyboardButton(text=f"📺 {s}-fasil", callback_data=f"series_page:{message.text}:{s}:1"))
                    
                    # Har bir qatorda 3 ta fasil
                    for i in range(0, len(season_buttons), 3):
                        keyboard.append(season_buttons[i:i+3])
                
                # Barcha tugmalarni birlashtirish
                final_keyboard = InlineKeyboardMarkup(inline_keyboard=parts_keyboard + keyboard)
                
                await message.answer(message_text, reply_markup=final_keyboard)
            else:
                await message.answer("❌ Bu serial hali hech qanday qismga ega emas.")
        else:
            # Oddiy kino bo'lsa
            await message.answer_video(
                movie["video_id"],
                caption=(
                    f"🎬 {movie['name']}\n"
                    f"🗂 Yuklash:  {movie['views']}\n\n"
                    f"🤖 Bizning bot: @{BOT_USERNAME}"
                )
            )
    else:
        await message.answer("❌ Bunday kod topilmadi.")