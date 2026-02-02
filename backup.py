import sqlite3
import shutil
import os
import hashlib
import json
from datetime import datetime

# Konfiguratsiyani to'g'ridan-to'g'ri o'qish
import os
from dotenv import load_dotenv
load_dotenv()

SQLITE_DB_NAME = os.getenv("SQLITE_DB_NAME", "movies.db")
BACKUP_DIR = "backups"

def print_safe(message):
    """Windows terminalida xavfsiz chop etish"""
    # Emojilarni olib tashlash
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
    }
    
    for emoji, replacement in replacements.items():
        message = message.replace(emoji, replacement)
    
    print(message)

class BackupManager:
    def __init__(self):
        self.backup_dir = BACKUP_DIR
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
    
    def create_backup(self, use_encryption=False, password=None):
        """
        Database backup yaratish
        use_encryption: True bo'lsa, shifrlaydi
        password: shifrlash uchun parol
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if use_encryption and password:
                return self._create_encrypted_backup(timestamp, password)
            else:
                return self._create_simple_backup(timestamp)
                
        except Exception as e:
            print_safe(f"[ERROR] Backup yaratishda xatolik: {e}")
            return None
    
    def _create_simple_backup(self, timestamp):
        """Oddiy backup yaratish (shifrlashsiz)"""
        backup_name = f"kinobot_backup_{timestamp}.db"
        backup_path = os.path.join(self.backup_dir, backup_name)
        
        # Database nusxasini olish
        shutil.copy2(SQLITE_DB_NAME, backup_path)
        
        print_safe(f"[OK] Backup yaratildi: {backup_name}")
        print_safe(f"[FOLDER] Joylashuv: {os.path.abspath(backup_path)}")
        print_safe(f"[STATS] Hajmi: {os.path.getsize(backup_path) / 1024 / 1024:.2f} MB")
        
        return backup_path
    
    def _create_encrypted_backup(self, timestamp, password):
        """Shifrlangan backup yaratish"""
        # Avval oddiy backup yaratamiz
        temp_backup = f"temp_backup_{timestamp}.db"
        shutil.copy2(SQLITE_DB_NAME, temp_backup)
        
        # Shifrlash
        backup_name = f"kinobot_backup_{timestamp}.db.enc"
        backup_path = os.path.join(self.backup_dir, backup_name)
        
        # Faylni o'qish
        with open(temp_backup, 'rb') as f:
            data = f.read()
        
        # SHA256 yordamida kalit yaratish
        key = hashlib.sha256(password.encode()).digest()[:32]
        
        # Oddiy XOR shifrlash
        encrypted = bytearray()
        for i, byte in enumerate(data):
            key_byte = key[i % len(key)]
            encrypted.append(byte ^ key_byte)
        
        # Shifrlangan ma'lumotni saqlash
        with open(backup_path, 'wb') as f:
            f.write(bytes(encrypted))
        
        # Metadata saqlash
        metadata = {
            "timestamp": timestamp,
            "encrypted": True,
            "algorithm": "XOR-SHA256",
            "original_size": len(data)
        }
        
        metadata_path = backup_path + ".meta"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        # Vaqtinchalik faylni o'chirish
        os.remove(temp_backup)
        
        print_safe(f"[OK] Shifrlangan backup yaratildi: {backup_name}")
        print_safe(f"[LOCK] Shifrlash: XOR-SHA256")
        print_safe(f"[FOLDER] Joylashuv: {os.path.abspath(backup_path)}")
        print_safe(f"[STATS] Hajmi: {os.path.getsize(backup_path) / 1024 / 1024:.2f} MB")
        print_safe(f"[WARNING] Eslatma: Parolingizni unutmang!")
        
        return backup_path
    
    def restore_backup(self, backup_file, password=None):
        """Backup faylidan tiklash"""
        try:
            if backup_file.endswith('.enc'):
                # Shifrlangan backup
                if not password:
                    print_safe("[ERROR] Shifrlangan backup uchun parol kerak!")
                    return False
                
                return self._restore_encrypted_backup(backup_file, password)
            else:
                # Oddiy backup
                return self._restore_simple_backup(backup_file)
                
        except Exception as e:
            print_safe(f"[ERROR] Tiklashda xatolik: {e}")
            return False
    
    def _restore_simple_backup(self, backup_file):
        """Oddiy backup dan tiklash"""
        if not os.path.exists(backup_file):
            print_safe(f"[ERROR] Backup fayli topilmadi: {backup_file}")
            return False
        
        # Asl database ni backup qilish (xavfsizlik uchun)
        if os.path.exists(SQLITE_DB_NAME):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safety_backup = f"safety_backup_{timestamp}.db"
            shutil.copy2(SQLITE_DB_NAME, safety_backup)
            print_safe(f"[LOCKED] Asl database backup qilindi: {safety_backup}")
        
        # Tiklash
        shutil.copy2(backup_file, SQLITE_DB_NAME)
        
        print_safe(f"[OK] Database tiklandi: {backup_file}")
        return True
    
    def _restore_encrypted_backup(self, backup_file, password):
        """Shifrlangan backup dan tiklash"""
        if not os.path.exists(backup_file):
            print_safe(f"[ERROR] Backup fayli topilmadi: {backup_file}")
            return False
        
        # Shifrlangan faylni o'qish
        with open(backup_file, 'rb') as f:
            encrypted_data = f.read()
        
        # SHA256 yordamida kalit yaratish
        key = hashlib.sha256(password.encode()).digest()[:32]
        
        # Deshifrlash (XOR uchun bir xil)
        decrypted = bytearray()
        for i, byte in enumerate(encrypted_data):
            key_byte = key[i % len(key)]
            decrypted.append(byte ^ key_byte)
        
        # Vaqtinchalik faylga yozish
        temp_file = "temp_restore.db"
        with open(temp_file, 'wb') as f:
            f.write(bytes(decrypted))
        
        # Asl database ni backup qilish (xavfsizlik uchun)
        if os.path.exists(SQLITE_DB_NAME):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safety_backup = f"safety_backup_{timestamp}.db"
            shutil.copy2(SQLITE_DB_NAME, safety_backup)
            print_safe(f"[LOCKED] Asl database backup qilindi: {safety_backup}")
        
        # Database ga yozish
        shutil.copy2(temp_file, SQLITE_DB_NAME)
        
        # Vaqtinchalik faylni o'chirish
        os.remove(temp_file)
        
        print_safe(f"[OK] Shifrlangan database tiklandi: {backup_file}")
        return True
    
    def list_backups(self):
        """Mavjud backup larni ko'rish"""
        if not os.path.exists(self.backup_dir):
            print_safe("[EMPTY] Backup papkasi mavjud emas")
            return []
        
        backups = []
        for file in os.listdir(self.backup_dir):
            if file.endswith(('.db', '.db.enc')):
                file_path = os.path.join(self.backup_dir, file)
                file_size = os.path.getsize(file_path)
                file_time = os.path.getmtime(file_path)
                
                backups.append({
                    'name': file,
                    'path': file_path,
                    'size': file_size,
                    'time': datetime.fromtimestamp(file_time),
                    'encrypted': file.endswith('.enc')
                })
        
        # Vaqt bo'yicha saralash (eng yangisi birinchi)
        backups.sort(key=lambda x: x['time'], reverse=True)
        
        print_safe(f"[LIST] Mavjud backup lar ({len(backups)} ta):")
        print_safe("-" * 50)
        
        for i, backup in enumerate(backups, 1):
            encrypted = "[LOCK]" if backup['encrypted'] else "[FILE]"
            size_mb = backup['size'] / 1024 / 1024
            time_str = backup['time'].strftime('%Y-%m-%d %H:%M:%S')
            
            print_safe(f"{i}. {encrypted} {backup['name']}")
            print_safe(f"   [DATE] {time_str} | [STATS] {size_mb:.2f} MB")
            print_safe("")
        
        return backups
    
    def delete_old_backups(self, keep_last=5):
        """Eski backup larni o'chirish"""
        backups = self.list_backups()
        
        if len(backups) <= keep_last:
            print_safe(f"[OK] Faqat {len(backups)} ta backup mavjud, hech narsa o'chirilmaydi")
            return
        
        to_delete = backups[keep_last:]
        
        print_safe(f"[DELETE] {len(to_delete)} ta eski backup o'chirilmoqda...")
        
        for backup in to_delete:
            try:
                os.remove(backup['path'])
                
                # Metadata faylini ham o'chirish
                meta_file = backup['path'] + ".meta"
                if os.path.exists(meta_file):
                    os.remove(meta_file)
                
                print_safe(f"   [OK] O'chirildi: {backup['name']}")
            except Exception as e:
                print_safe(f"   [ERROR] {backup['name']} o'chirishda xatolik: {e}")
        
        print_safe(f"[OK] {len(to_delete)} ta backup o'chirildi")

# Global backup manager
backup_manager = BackupManager()

# Eskifunksiyalar (oldingi kod bilan muvofiqlik uchun)
def backup_database():
    """Eski formatdagi backup funksiyasi"""
    return backup_manager.create_backup(use_encryption=False)

def restore_database(backup_file):
    """Eski formatdagi restore funksiyasi"""
    return backup_manager.restore_backup(backup_file)

if __name__ == "__main__":
    # Test uchun oddiy backup yaratish
    backup_database()