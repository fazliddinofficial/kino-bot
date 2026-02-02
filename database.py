import sqlite3
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

# Logger sozlash - Unicode uchun tuzatilgan
def setup_logging():
    """Logging tizimini sozlash"""
    # Formatter yaratish (emoji va maxsus belgilarni olib tashlash)
    class SafeFormatter(logging.Formatter):
        def format(self, record):
            # Emoji va maxsus belgilarni olib tashlash yoki almashtirish
            if hasattr(record, 'msg'):
                record.msg = self._clean_text(str(record.msg))
            if hasattr(record, 'args'):
                if isinstance(record.args, dict):
                    record.args = {k: self._clean_text(str(v)) if isinstance(v, str) else v 
                                  for k, v in record.args.items()}
                elif isinstance(record.args, tuple):
                    record.args = tuple(self._clean_text(str(arg)) if isinstance(arg, str) else arg 
                                      for arg in record.args)
            
            return super().format(record)
        
        def _clean_text(self, text):
            """Matndan emoji va muammoli belgilarni olib tashlash"""
            # Emojilarni olib tashlash yoki almashtirish
            replacements = {
                '✅': '[OK]',
                '❌': '[ERROR]',
                '⚠️': '[WARNING]',
                '📁': '[FOLDER]',
                '📊': '[STATS]',
                '🔐': '[LOCK]',
                '📄': '[FILE]',
                '📅': '[DATE]',
                '🗑️': '[DELETE]',
                '🔒': '[LOCKED]',
                '📭': '[EMPTY]',
                '📋': '[LIST]',
                '🤖': '[BOT]',
                '👑': '[ADMIN]',
                '🎬': '[MOVIE]',
                '📺': '[SERIES]',
                '🔢': '[CODE]',
                '📈': '[CHART]',
                '👁': '[VIEW]',
                '👥': '[USERS]',
                '⏳': '[PENDING]',
                '🏆': '[TOP]',
                '📢': '[CHANNEL]',
                '📸': '[INSTA]',
                '🔄': '[REFRESH]',
                '🚪': '[EXIT]',
                '➕': '[ADD]',
                '⬅️': '[BACK]',
                '➡️': '[NEXT]',
                '🎞': '[FILM]',
                '🗂': '[FOLDER2]',
                '🔙': '[BACK2]',
                '🔴': '[RED]',
                '🟢': '[GREEN]',
                '🟡': '[YELLOW]',
                '🔵': '[BLUE]',
                '⚫': '[BLACK]',
                '⚪': '[WHITE]',
                '🟣': '[PURPLE]',
                '🟠': '[ORANGE]',
                '🟤': '[BROWN]',
                '💾': '[SAVE]',
                '📤': '[UPLOAD]',
                '📥': '[DOWNLOAD]',
            }
            
            for emoji, replacement in replacements.items():
                text = text.replace(emoji, replacement)
            
            return text

    logger = logging.getLogger('database')
    logger.setLevel(logging.INFO)
    
    # File handler
    file_handler = logging.FileHandler('logs/database.log', encoding='utf-8')
    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    
    # Console handler (Windows uchun emojisiz)
    console_handler = logging.StreamHandler()
    console_formatter = SafeFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

# Logger yaratish
logger = setup_logging()

# Konfiguratsiyani to'g'ridan-to'g'ri o'qish
import os
from dotenv import load_dotenv
load_dotenv()

SQLITE_DB_NAME = os.getenv("SQLITE_DB_NAME", "movies.db")
SQLITE_TIMEOUT = int(os.getenv("SQLITE_TIMEOUT", "30"))

# Ma'lumotlar bazasini yaratish
def init_db():
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Kinolar jadvali
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            code TEXT PRIMARY KEY,
            name TEXT,
            video_id TEXT,
            views INTEGER DEFAULT 0,
            is_series BOOLEAN DEFAULT 0,
            completed BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Serial qismlari jadvali
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS series_parts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_code TEXT,
            season INTEGER,
            part_number INTEGER,
            video_id TEXT,
            FOREIGN KEY (series_code) REFERENCES movies(code),
            UNIQUE(series_code, season, part_number)
        )
        ''')
        
        # Foydalanuvchilar jadvali
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_active TIMESTAMP
        )
        ''')
        
        # Fasillar ro'yxati uchun indeks
        cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_series_season 
        ON series_parts(series_code, season)
        ''')
        
        # Views indeksi
        cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_movies_views 
        ON movies(views DESC)
        ''')
        
        conn.commit()
        logger.info("[OK] Ma'lumotlar bazasi ishga tayyor")
    except Exception as e:
        logger.error(f"[ERROR] Ma'lumotlar bazasini yaratishda xatolik: {e}")
        raise
    finally:
        conn.close()

# Dastur ishga tushganda ma'lumotlar bazasini yaratish
init_db()

def validate_input(text: str) -> bool:
    """Input validatsiyasi"""
    if not text:
        return False
    if len(text) > 100:
        return False
    # Faqat harflar, raqamlar va bo'sh joy
    import re
    return bool(re.match(r'^[A-Za-z0-9\s\-_.,!?]{1,100}$', text))

def add_movie(code: str, video_id: str, name: str = None, is_series: bool = False) -> bool:
    """
    Kino yoki serial asosini qo'shish
    """
    if not validate_input(code):
        logger.warning(f"[WARNING] Noto'g'ri kod formati: {code}")
        return False
    
    if name and not validate_input(name):
        name = "Nomalum"
    
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        INSERT OR REPLACE INTO movies (code, name, video_id, is_series)
        VALUES (?, ?, ?, ?)
        ''', (code, name or "Nomalum", video_id, is_series))
        
        conn.commit()
        logger.info(f"[OK] Kino qo'shildi: {code} - {name}")
        return True
    except sqlite3.Error as e:
        logger.error(f"[ERROR] Database xatosi: {e}")
        return False
    finally:
        conn.close()

def add_series_part(series_code: str, season: int, part_number: int, video_id: str) -> bool:
    """
    Serialga yangi qism qo'shish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Serial mavjudligini tekshirish
        cursor.execute('SELECT code FROM movies WHERE code = ? AND is_series = 1', (series_code,))
        if not cursor.fetchone():
            logger.warning(f"[WARNING] Serial topilmadi: {series_code}")
            return False
        
        # Qismni qo'shish
        cursor.execute('''
        INSERT OR REPLACE INTO series_parts (series_code, season, part_number, video_id)
        VALUES (?, ?, ?, ?)
        ''', (series_code, season, part_number, video_id))
        
        conn.commit()
        logger.info(f"[OK] Serial qismi qo'shildi: {series_code} - {season}-fasil {part_number}-qism")
        return True
    except Exception as e:
        logger.error(f"[ERROR] Xatolik: {e}")
        return False
    finally:
        conn.close()

def complete_series(series_code: str) -> bool:
    """
    Serialni tugatish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        UPDATE movies 
        SET completed = 1 
        WHERE code = ? AND is_series = 1
        ''', (series_code,))
        
        conn.commit()
        success = cursor.rowcount > 0
        
        if success:
            logger.info(f"[OK] Serial tugatildi: {series_code}")
        else:
            logger.warning(f"[WARNING] Serial topilmadi: {series_code}")
        
        return success
    except Exception as e:
        logger.error(f"[ERROR] Xatolik: {e}")
        return False
    finally:
        conn.close()

def get_movie(code: str) -> Optional[Dict[str, Any]]:
    """
    Kino topish: views avtomatik oshadi
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Kino/serialni olish
        cursor.execute('SELECT * FROM movies WHERE code = ?', (code,))
        movie = cursor.fetchone()
        
        if not movie:
            return None
        
        # Views ni oshirish
        cursor.execute('UPDATE movies SET views = views + 1 WHERE code = ?', (code,))
        
        # Serial bo'lsa qo'shimcha ma'lumotlar
        if movie[4]:  # is_series
            cursor.execute('''
            SELECT COUNT(DISTINCT season) as seasons_count, 
                   COUNT(*) as total_parts 
            FROM series_parts 
            WHERE series_code = ?
            ''', (code,))
            
            series_data = cursor.fetchone()
            seasons_count = series_data[0] if series_data else 0
            total_parts = series_data[1] if series_data else 0
            
            conn.commit()
            
            return {
                "code": movie[0],
                "name": movie[1],
                "video_id": movie[2],
                "views": movie[3] + 1,
                "is_series": True,
                "completed": bool(movie[5]),
                "total_seasons": seasons_count,
                "total_parts": total_parts
            }
        else:
            conn.commit()
            return {
                "code": movie[0],
                "name": movie[1],
                "video_id": movie[2],
                "views": movie[3] + 1,
                "is_series": False
            }
    except Exception as e:
        logger.error(f"[ERROR] Kino olishda xatolik: {e}")
        return None
    finally:
        conn.close()

def get_series_parts(code: str, season: int = 1, page: int = 1, parts_per_page: int = 10) -> Optional[Dict[str, Any]]:
    """
    Serial uchun qismlarni sahifalab olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Serial nomini olish
        cursor.execute('SELECT name, completed FROM movies WHERE code = ? AND is_series = 1', (code,))
        series_info = cursor.fetchone()
        
        if not series_info:
            return None
        
        # Berilgan fasildagi qismlar sonini hisoblash
        cursor.execute('''
        SELECT COUNT(*) 
        FROM series_parts 
        WHERE series_code = ? AND season = ?
        ''', (code, season))
        
        total_parts = cursor.fetchone()[0]
        
        if total_parts == 0:
            # Jami fasillar sonini olish
            cursor.execute('''
            SELECT COUNT(DISTINCT season) 
            FROM series_parts 
            WHERE series_code = ?
            ''', (code,))
            
            total_seasons = cursor.fetchone()[0] or 0
            
            return {
                "name": series_info[0],
                "season": season,
                "parts": [],
                "current_page": 1,
                "total_pages": 1,
                "total_parts": 0,
                "total_seasons": total_seasons,
                "completed": bool(series_info[1])
            }
        
        # Sahifalash
        total_pages = (total_parts + parts_per_page - 1) // parts_per_page
        page = max(1, min(page, total_pages))
        offset = (page - 1) * parts_per_page
        
        # Qismlarni olish
        cursor.execute('''
        SELECT part_number 
        FROM series_parts 
        WHERE series_code = ? AND season = ?
        ORDER BY part_number
        LIMIT ? OFFSET ?
        ''', (code, season, parts_per_page, offset))
        
        parts = [{"number": row[0], "text": f"{row[0]}"} for row in cursor.fetchall()]
        
        # Jami fasillar sonini olish
        cursor.execute('''
        SELECT COUNT(DISTINCT season) 
        FROM series_parts 
        WHERE series_code = ?
        ''', (code,))
        
        total_seasons = cursor.fetchone()[0]
        
        return {
            "name": series_info[0],
            "season": season,
            "parts": parts,
            "current_page": page,
            "total_pages": total_pages,
            "total_parts": total_parts,
            "total_seasons": total_seasons,
            "completed": bool(series_info[1])
        }
    except Exception as e:
        logger.error(f"[ERROR] Serial qismlarini olishda xatolik: {e}")
        return None
    finally:
        conn.close()

def get_series_part_video(series_code: str, season: int, part_number: int) -> Optional[str]:
    """
    Serial qismining video ID sini olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        SELECT video_id 
        FROM series_parts 
        WHERE series_code = ? AND season = ? AND part_number = ?
        ''', (series_code, season, part_number))
        
        result = cursor.fetchone()
        return result[0] if result else None
    except Exception as e:
        logger.error(f"[ERROR] Video ID olishda xatolik: {e}")
        return None
    finally:
        conn.close()

def get_series_seasons(code: str) -> List[int]:
    """
    Serial fasillar ro'yxatini olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        SELECT DISTINCT season 
        FROM series_parts 
        WHERE series_code = ?
        ORDER BY season
        ''', (code,))
        
        return [row[0] for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"[ERROR] Fasillar ro'yxatini olishda xatolik: {e}")
        return []
    finally:
        conn.close()

def delete_movie(code: str) -> Optional[str]:
    """
    Kino yoki serialni o'chirish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Kino/serial turini aniqlash
        cursor.execute('SELECT is_series FROM movies WHERE code = ?', (code,))
        result = cursor.fetchone()
        
        if not result:
            return None
        
        is_series = result[0]
        
        if is_series:
            # Serialni o'chirish
            cursor.execute('DELETE FROM series_parts WHERE series_code = ?', (code,))
            cursor.execute('DELETE FROM movies WHERE code = ?', (code,))
            conn.commit()
            logger.info(f"[OK] Serial o'chirildi: {code}")
            return "serial"
        else:
            # Kinoni o'chirish
            cursor.execute('DELETE FROM movies WHERE code = ?', (code,))
            conn.commit()
            logger.info(f"[OK] Kino o'chirildi: {code}")
            return "kino"
    except Exception as e:
        logger.error(f"[ERROR] O'chirishda xatolik: {e}")
        return None
    finally:
        conn.close()

def get_all_movies() -> List[Dict[str, Any]]:
    """
    Barcha kinolar va seriallar ro'yxati
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        SELECT m.code, m.name, m.views, m.is_series, m.completed,
               COUNT(DISTINCT sp.season) as seasons_count,
               COUNT(sp.id) as total_parts
        FROM movies m
        LEFT JOIN series_parts sp ON m.code = sp.series_code
        GROUP BY m.code, m.name, m.views, m.is_series, m.completed
        ORDER BY m.created_at DESC
        ''')
        
        all_items = []
        for row in cursor.fetchall():
            if row[3]:  # is_series
                all_items.append({
                    "code": row[0],
                    "name": row[1],
                    "type": "serial",
                    "views": row[2],
                    "total_parts": row[6] or 0,
                    "total_seasons": row[5] or 0,
                    "completed": bool(row[4])
                })
            else:
                all_items.append({
                    "code": row[0],
                    "name": row[1],
                    "type": "kino",
                    "views": row[2]
                })
        
        return all_items
    except Exception as e:
        logger.error(f"[ERROR] Kinolar ro'yxatini olishda xatolik: {e}")
        return []
    finally:
        conn.close()

def get_series_info(series_code: str) -> Optional[Dict[str, Any]]:
    """
    Serial ma'lumotlarini olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        SELECT m.name, m.views, m.completed,
               COUNT(DISTINCT sp.season) as seasons_count,
               COUNT(sp.id) as total_parts
        FROM movies m
        LEFT JOIN series_parts sp ON m.code = sp.series_code
        WHERE m.code = ? AND m.is_series = 1
        GROUP BY m.name, m.views, m.completed
        ''', (series_code,))
        
        result = cursor.fetchone()
        if not result:
            return None
        
        # Fasillar ro'yxatini olish
        cursor.execute('''
        SELECT season, GROUP_CONCAT(part_number) 
        FROM series_parts 
        WHERE series_code = ?
        GROUP BY season
        ORDER BY season
        ''', (series_code,))
        
        seasons = {}
        for season_row in cursor.fetchall():
            season = season_row[0]
            part_numbers = list(map(int, season_row[1].split(','))) if season_row[1] else []
            seasons[season] = sorted(part_numbers)
        
        return {
            "name": result[0],
            "views": result[1],
            "completed": bool(result[2]),
            "total_seasons": result[3] or 0,
            "total_parts": result[4] or 0,
            "seasons": seasons
        }
    except Exception as e:
        logger.error(f"[ERROR] Serial ma'lumotlarini olishda xatolik: {e}")
        return None
    finally:
        conn.close()

def get_series_list() -> List[Dict[str, Any]]:
    """
    Faqat seriallar ro'yxatini olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
        SELECT m.code, m.name, m.views, m.completed,
               COUNT(DISTINCT sp.season) as seasons_count,
               COUNT(sp.id) as total_parts
        FROM movies m
        LEFT JOIN series_parts sp ON m.code = sp.series_code
        WHERE m.is_series = 1
        GROUP BY m.code, m.name, m.views, m.completed
        ORDER BY m.created_at DESC
        ''')
        
        series_list = []
        for row in cursor.fetchall():
            series_list.append({
                "code": row[0],
                "name": row[1],
                "views": row[2],
                "completed": bool(row[3]),
                "total_seasons": row[4] or 0,
                "total_parts": row[5] or 0
            })
        
        return series_list
    except Exception as e:
        logger.error(f"[ERROR] Seriallar ro'yxatini olishda xatolik: {e}")
        return []
    finally:
        conn.close()

def add_user(user_id: int, username: str = None, first_name: str = None, last_name: str = None):
    """
    Foydalanuvchini qo'shish yoki yangilash
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
        INSERT OR REPLACE INTO users (user_id, username, first_name, last_name, last_active)
        VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name, current_time))
        
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"[ERROR] Foydalanuvchi qo'shishda xatolik: {e}")
        return False
    finally:
        conn.close()

def update_user_activity(user_id: int):
    """
    Foydalanuvchi faolligini yangilash
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
        UPDATE users 
        SET last_active = ? 
        WHERE user_id = ?
        ''', (current_time, user_id))
        
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        logger.error(f"[ERROR] Faollikni yangilashda xatolik: {e}")
        return False
    finally:
        conn.close()

def get_statistics() -> Dict[str, Any]:
    """
    Bot statistikasini olish
    """
    conn = sqlite3.connect(SQLITE_DB_NAME, timeout=SQLITE_TIMEOUT)
    cursor = conn.cursor()
    
    try:
        # Jami kinolar soni
        cursor.execute('SELECT COUNT(*) FROM movies WHERE is_series = 0')
        total_movies = cursor.fetchone()[0]
        
        # Jami seriallar soni
        cursor.execute('SELECT COUNT(*) FROM movies WHERE is_series = 1')
        total_series = cursor.fetchone()[0]
        
        # Jami qismlar soni
        cursor.execute('SELECT COUNT(*) FROM series_parts')
        total_episodes = cursor.fetchone()[0]
        
        # Jami ko'rishlar soni
        cursor.execute('SELECT SUM(views) FROM movies')
        total_views = cursor.fetchone()[0] or 0
        
        # Tugatilgan va davom etayotgan seriallar
        cursor.execute('SELECT COUNT(*) FROM movies WHERE is_series = 1 AND completed = 1')
        completed_series = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM movies WHERE is_series = 1 AND completed = 0')
        ongoing_series = cursor.fetchone()[0]
        
        # Foydalanuvchilar soni
        cursor.execute('SELECT COUNT(*) FROM users')
        total_users = cursor.fetchone()[0] or 0
        
        # Bugungi faol foydalanuvchilar soni
        try:
            current_date = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('''
            SELECT COUNT(DISTINCT user_id) 
            FROM users 
            WHERE DATE(last_active) = ?
            ''', (current_date,))
            active_users_today = cursor.fetchone()[0] or 0
        except:
            active_users_today = 0
        
        # Eng ko'p ko'rilgan kinolar (top 5)
        cursor.execute('''
        SELECT code, name, views 
        FROM movies 
        WHERE is_series = 0 
        ORDER BY views DESC 
        LIMIT 5
        ''')
        top_movies = [{"code": row[0], "name": row[1], "views": row[2]} for row in cursor.fetchall()]
        
        # Eng ko'p ko'rilgan seriallar (top 5)
        cursor.execute('''
        SELECT m.code, m.name, m.views, m.completed
        FROM movies m
        WHERE m.is_series = 1
        ORDER BY m.views DESC 
        LIMIT 5
        ''')
        top_series = [{"code": row[0], "name": row[1], "views": row[2], "completed": bool(row[3])} for row in cursor.fetchall()]
        
        return {
            "total_movies": total_movies,
            "total_series": total_series,
            "total_episodes": total_episodes,
            "total_views": total_views,
            "total_users": total_users,
            "active_users_today": active_users_today,
            "completed_series": completed_series,
            "ongoing_series": ongoing_series,
            "top_movies": top_movies,
            "top_series": top_series
        }
    except Exception as e:
        logger.error(f"[ERROR] Statistika olishda xatolik: {e}")
        return {}
    finally:
        conn.close()