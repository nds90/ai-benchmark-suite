from cryptography.fernet import Fernet
import base64
import hashlib
from app.core.config import get_settings


def _get_fernet_key() -> bytes:
    settings = get_settings()
    key = hashlib.sha256(settings.ENCRYPTION_KEY.encode()).digest()
    return base64.urlsafe_b64encode(key)


def encrypt_value(plain_text: str) -> str:
    f = Fernet(_get_fernet_key())
    return f.encrypt(plain_text.encode()).decode()


def decrypt_value(encrypted_text: str) -> str:
    f = Fernet(_get_fernet_key())
    return f.decrypt(encrypted_text.encode()).decode()
