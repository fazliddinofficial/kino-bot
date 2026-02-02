import re
import hashlib
import secrets
from typing import Optional
from datetime import datetime, timedelta

class SecurityManager:
    def __init__(self):
        self.failed_attempts = {}
        self.locked_users = {}
        self.max_attempts = 5
        self.lock_time = 300  # 5 daqiqa
        
    def sanitize_text(self, text: str) -> str:
        """Matnni xavfsizlashtirish"""
        if not text:
            return ""
        
        # HTML/CSS/JS injectionlaridan himoya
        dangerous_patterns = [
            r'<script.*?>.*?</script>',
            r'javascript:',
            r'on\w+=\".*?\"',
            r'expression\(.*?\)',
            r'url\(.*?\)'
        ]
        
        for pattern in dangerous_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Maxsus belgilarni encode qilish
        replacements = {
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;',
            '&': '&amp;'
        }
        
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        
        return text.strip()
    
    def validate_code(self, code: str) -> bool:
        """Kodni tekshirish"""
        pattern = r'^[A-Za-z0-9]{1,20}$'
        return bool(re.match(pattern, code))
    
    def validate_name(self, name: str) -> bool:
        """Nomni tekshirish"""
        pattern = r'^[A-Za-z0-9\s\-.,!?]{1,100}$'
        return bool(re.match(pattern, name))
    
    def check_rate_limit(self, user_id: int) -> bool:
        """Foydalanuvchi so'rovlar sonini cheklash"""
        current_time = datetime.now()
        
        # Bloklanganligini tekshirish
        if user_id in self.locked_users:
            lock_expiry = self.locked_users[user_id]
            if current_time < lock_expiry:
                return False
            else:
                del self.locked_users[user_id]
                del self.failed_attempts[user_id]
        
        # So'rovlar sonini hisoblash
        if user_id not in self.failed_attempts:
            self.failed_attempts[user_id] = {'count': 0, 'last_request': current_time}
        
        user_data = self.failed_attempts[user_id]
        
        # 1 daqiqada 5 ta so'rovdan oshmasligi kerak
        if (current_time - user_data['last_request']).seconds < 60:
            user_data['count'] += 1
            if user_data['count'] > self.max_attempts:
                # Bloklash
                self.locked_users[user_id] = current_time + timedelta(seconds=self.lock_time)
                return False
        else:
            # Hisobni yangilash
            user_data['count'] = 1
            user_data['last_request'] = current_time
        
        return True
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Xavfsiz token yaratish"""
        return secrets.token_urlsafe(length)
    
    def hash_password(self, password: str) -> str:
        """Parolni hash qilish"""
        salt = secrets.token_bytes(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
        return salt.hex() + hashed.hex()
    
    def verify_password(self, password: str, stored_hash: str) -> bool:
        """Parolni tekshirish"""
        try:
            salt = bytes.fromhex(stored_hash[:32])
            stored_password = stored_hash[32:]
            hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
            return hashed.hex() == stored_password
        except:
            return False

# Global security manager
security = SecurityManager()