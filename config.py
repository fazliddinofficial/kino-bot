import os
import re
from dotenv import load_dotenv

# .env faylidan o'qish
load_dotenv()

# ================== ASOSIY SOZLAMALAR ==================
API_TOKEN = os.getenv("API_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))
CHANNEL_LINK = os.getenv("CHANNEL_LINK")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
INSTAGRAM_LINK = os.getenv("INSTAGRAM_LINK")
BOT_USERNAME = os.getenv("BOT_USERNAME")

# ================== SQLITE SOZLAMALARI ==================
SQLITE_DB_NAME = os.getenv("SQLITE_DB_NAME", "movies.db")
SQLITE_TIMEOUT = int(os.getenv("SQLITE_TIMEOUT", "30"))

# ================== XAVFSIZLIK SOZLAMALARI ==================
MAX_WORKERS = 100
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
RATE_LIMIT_PER_USER = 5
MAX_FILE_SIZE_MB = 50
ALLOWED_INPUT_PATTERN = r'^[A-Za-z0-9_\-\.\s]{1,100}$'
BLACKLISTED_WORDS = ["<script>", "javascript:", "onclick", "onload"]

# ================== YO'LLAR ==================
BACKUP_DIR = "backups"
LOG_DIR = "logs"

# ================== FUNKSIYALAR ==================
def sanitize_input(text: str) -> str:
    """Foydalanuvchi kiritgan matnni tozalash"""
    if not text:
        return ""
    
    # HTML teglarini olib tashlash
    text = re.sub(r'<[^>]*>', '', text)
    
    # Maxsus belgilarni encode qilish
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    
    # Qora ro'yxatdagi so'zlarni tekshirish
    for word in BLACKLISTED_WORDS:
        if word.lower() in text.lower():
            text = text.replace(word, '[BLOCKED]')
    
    return text.strip()

def validate_input(text: str, pattern: str = ALLOWED_INPUT_PATTERN) -> bool:
    """Kiritilgan matnni tekshirish"""
    if not text:
        return False
    
    if len(text) > 100:  # Maksimal uzunlik
        return False
    
    return bool(re.match(pattern, text))

def validate_code(code: str) -> bool:
    """Kodni tekshirish"""
    pattern = r'^[A-Za-z0-9]{1,20}$'
    return bool(re.match(pattern, code))

# ================== KONFIGURATSIYANI TEKSHIRISH ==================
def check_config():
    """Konfiguratsiyani tekshirish"""
    required_vars = [
        ("API_TOKEN", API_TOKEN),
        ("CHANNEL_ID", CHANNEL_ID),
        ("CHANNEL_LINK", CHANNEL_LINK),
        ("ADMIN_ID", ADMIN_ID),
        ("INSTAGRAM_LINK", INSTAGRAM_LINK),
        ("BOT_USERNAME", BOT_USERNAME)
    ]
    
    missing_vars = []
    for name, value in required_vars:
        if not value:
            missing_vars.append(name)
    
    if missing_vars:
        raise ValueError(f"❌ .env faylda quyidagi o'zgaruvchilar to'ldirilmagan: {', '.join(missing_vars)}")
    
    # Papkalarni yaratish
    for directory in [BACKUP_DIR, LOG_DIR]:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"📁 {directory} papkasi yaratildi")
    
    print("✅ Konfiguratsiya muvaffaqiyatli yuklandi")

# Dastur ishga tushganda konfiguratsiyani tekshirish
if __name__ != "__main__":
    check_config()