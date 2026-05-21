"""
Encrypted JSON Database untuk keamanan bot.
- Credentials dienkripsi dengan Fernet (AES-128-CBC)
- Session management (auto-expire)
- Audit log (semua aksi tercatat)
- Rate limiting (anti-abuse)
- 2FA TOTP support
"""
import json
import os
import time
import hashlib
import secrets
from datetime import datetime
from pathlib import Path
from cryptography.fernet import Fernet

DB_DIR = Path(os.environ.get("DB_PATH", "./data"))
DB_DIR.mkdir(parents=True, exist_ok=True)

# Encryption key - generate once, store in env
_KEY = os.environ.get("DB_ENCRYPTION_KEY", "")
if not _KEY:
    _KEY = Fernet.generate_key().decode()
    print(f"⚠️  Generated new DB_ENCRYPTION_KEY: {_KEY}")
    print("   Set this in your .env to persist data between restarts!")

_fernet = Fernet(_KEY.encode() if isinstance(_KEY, str) else _KEY)


def _encrypt(data: str) -> str:
    return _fernet.encrypt(data.encode()).decode()


def _decrypt(data: str) -> str:
    return _fernet.decrypt(data.encode()).decode()


def _load_json(filename: str) -> dict:
    path = DB_DIR / filename
    if not path.exists():
        return {}
    with open(path, "r") as f:
        return json.load(f)


def _save_json(filename: str, data: dict):
    path = DB_DIR / filename
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


# ═══════════════════════════════════════════
# CREDENTIALS STORE (encrypted)
# ═══════════════════════════════════════════
class CredentialStore:
    """Simpan credentials cloud provider terenkripsi per-user"""
    FILE = "credentials.json"

    @staticmethod
    def save_credentials(user_id: int, provider: str, creds: dict):
        db = _load_json(CredentialStore.FILE)
        uid = str(user_id)
        if uid not in db:
            db[uid] = {}
        # Encrypt each credential value
        encrypted = {k: _encrypt(v) for k, v in creds.items() if v}
        db[uid][provider] = encrypted
        _save_json(CredentialStore.FILE, db)
        AuditLog.log(user_id, "credentials_saved", f"Provider: {provider}")

    @staticmethod
    def get_credentials(user_id: int, provider: str) -> dict:
        db = _load_json(CredentialStore.FILE)
        uid = str(user_id)
        if uid not in db or provider not in db[uid]:
            return {}
        encrypted = db[uid][provider]
        return {k: _decrypt(v) for k, v in encrypted.items()}

    @staticmethod
    def delete_credentials(user_id: int, provider: str):
        db = _load_json(CredentialStore.FILE)
        uid = str(user_id)
        if uid in db and provider in db[uid]:
            del db[uid][provider]
            _save_json(CredentialStore.FILE, db)
            AuditLog.log(user_id, "credentials_deleted", f"Provider: {provider}")

    @staticmethod
    def list_providers(user_id: int) -> list:
        db = _load_json(CredentialStore.FILE)
        uid = str(user_id)
        return list(db.get(uid, {}).keys())


# ═══════════════════════════════════════════
# SESSION MANAGEMENT
# ═══════════════════════════════════════════
class SessionManager:
    """Session dengan auto-expire, max concurrent sessions"""
    FILE = "sessions.json"
    SESSION_TIMEOUT = int(os.environ.get("SESSION_TIMEOUT", 3600))  # 1 hour default
    MAX_SESSIONS = 3

    @staticmethod
    def create_session(user_id: int) -> str:
        db = _load_json(SessionManager.FILE)
        uid = str(user_id)
        token = secrets.token_hex(32)
        now = time.time()

        if uid not in db:
            db[uid] = []

        # Remove expired sessions
        db[uid] = [s for s in db[uid] if s["expires"] > now]

        # Limit concurrent sessions
        if len(db[uid]) >= SessionManager.MAX_SESSIONS:
            db[uid] = db[uid][-(SessionManager.MAX_SESSIONS - 1):]

        db[uid].append({
            "token": hashlib.sha256(token.encode()).hexdigest(),
            "created": now,
            "expires": now + SessionManager.SESSION_TIMEOUT,
            "ip": "",
        })
        _save_json(SessionManager.FILE, db)
        AuditLog.log(user_id, "session_created", "New session")
        return token

    @staticmethod
    def validate_session(user_id: int, token: str) -> bool:
        db = _load_json(SessionManager.FILE)
        uid = str(user_id)
        if uid not in db:
            return False
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        now = time.time()
        for session in db[uid]:
            if session["token"] == token_hash and session["expires"] > now:
                return True
        return False

    @staticmethod
    def revoke_session(user_id: int, token: str):
        db = _load_json(SessionManager.FILE)
        uid = str(user_id)
        if uid not in db:
            return
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        db[uid] = [s for s in db[uid] if s["token"] != token_hash]
        _save_json(SessionManager.FILE, db)
        AuditLog.log(user_id, "session_revoked", "")

    @staticmethod
    def revoke_all(user_id: int):
        db = _load_json(SessionManager.FILE)
        uid = str(user_id)
        db[uid] = []
        _save_json(SessionManager.FILE, db)
        AuditLog.log(user_id, "all_sessions_revoked", "")

    @staticmethod
    def cleanup_expired():
        db = _load_json(SessionManager.FILE)
        now = time.time()
        for uid in db:
            db[uid] = [s for s in db[uid] if s["expires"] > now]
        _save_json(SessionManager.FILE, db)


# ═══════════════════════════════════════════
# AUDIT LOG
# ═══════════════════════════════════════════
class AuditLog:
    """Log semua aksi user - siapa, kapan, apa"""
    FILE = "audit_log.json"
    MAX_ENTRIES = 1000

    @staticmethod
    def log(user_id: int, action: str, detail: str = ""):
        db = _load_json(AuditLog.FILE)
        if "logs" not in db:
            db["logs"] = []

        db["logs"].append({
            "user_id": user_id,
            "action": action,
            "detail": detail,
            "timestamp": datetime.utcnow().isoformat(),
            "ts": time.time(),
        })

        # Keep only last N entries
        if len(db["logs"]) > AuditLog.MAX_ENTRIES:
            db["logs"] = db["logs"][-AuditLog.MAX_ENTRIES:]

        _save_json(AuditLog.FILE, db)

    @staticmethod
    def get_logs(user_id: int = None, limit: int = 20) -> list:
        db = _load_json(AuditLog.FILE)
        logs = db.get("logs", [])
        if user_id:
            logs = [l for l in logs if l["user_id"] == user_id]
        return logs[-limit:]

    @staticmethod
    def get_suspicious_activity(threshold: int = 50) -> list:
        """Detect users with unusually high activity in last hour"""
        db = _load_json(AuditLog.FILE)
        logs = db.get("logs", [])
        one_hour_ago = time.time() - 3600
        recent = [l for l in logs if l["ts"] > one_hour_ago]

        user_counts = {}
        for l in recent:
            uid = l["user_id"]
            user_counts[uid] = user_counts.get(uid, 0) + 1

        return [{"user_id": uid, "count": count}
                for uid, count in user_counts.items() if count > threshold]


# ═══════════════════════════════════════════
# RATE LIMITER
# ═══════════════════════════════════════════
class RateLimiter:
    """Rate limiting per-user untuk anti-abuse"""
    FILE = "rate_limits.json"
    # Default: 30 requests per minute, 200 per hour
    LIMITS = {
        "per_minute": int(os.environ.get("RATE_LIMIT_PER_MIN", 30)),
        "per_hour": int(os.environ.get("RATE_LIMIT_PER_HOUR", 200)),
    }

    @staticmethod
    def check(user_id: int) -> tuple[bool, str]:
        """Returns (allowed, reason)"""
        db = _load_json(RateLimiter.FILE)
        uid = str(user_id)
        now = time.time()

        if uid not in db:
            db[uid] = {"requests": []}

        # Clean old entries (keep last hour only)
        db[uid]["requests"] = [t for t in db[uid]["requests"] if t > now - 3600]

        requests = db[uid]["requests"]
        one_min_ago = now - 60

        # Check per-minute limit
        recent_min = len([t for t in requests if t > one_min_ago])
        if recent_min >= RateLimiter.LIMITS["per_minute"]:
            AuditLog.log(user_id, "rate_limited", "per_minute exceeded")
            return False, f"⚠️ Rate limit: max {RateLimiter.LIMITS['per_minute']}/menit. Tunggu sebentar."

        # Check per-hour limit
        if len(requests) >= RateLimiter.LIMITS["per_hour"]:
            AuditLog.log(user_id, "rate_limited", "per_hour exceeded")
            return False, f"⚠️ Rate limit: max {RateLimiter.LIMITS['per_hour']}/jam. Coba lagi nanti."

        # Record request
        db[uid]["requests"].append(now)
        _save_json(RateLimiter.FILE, db)
        return True, ""

    @staticmethod
    def reset(user_id: int):
        db = _load_json(RateLimiter.FILE)
        uid = str(user_id)
        db[uid] = {"requests": []}
        _save_json(RateLimiter.FILE, db)


# ═══════════════════════════════════════════
# 2FA (TOTP)
# ═══════════════════════════════════════════
class TwoFactorAuth:
    """TOTP-based 2FA menggunakan pyotp"""
    FILE = "2fa.json"

    @staticmethod
    def setup(user_id: int) -> str:
        """Generate TOTP secret untuk user, return secret untuk QR code"""
        import pyotp
        secret = pyotp.random_base32()
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        db[uid] = {
            "secret": _encrypt(secret),
            "enabled": False,
            "backup_codes": [secrets.token_hex(4) for _ in range(5)],
        }
        _save_json(TwoFactorAuth.FILE, db)
        AuditLog.log(user_id, "2fa_setup", "Secret generated")
        return secret

    @staticmethod
    def enable(user_id: int, code: str) -> bool:
        """Verify code and enable 2FA"""
        import pyotp
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        if uid not in db:
            return False
        secret = _decrypt(db[uid]["secret"])
        totp = pyotp.TOTP(secret)
        if totp.verify(code):
            db[uid]["enabled"] = True
            _save_json(TwoFactorAuth.FILE, db)
            AuditLog.log(user_id, "2fa_enabled", "")
            return True
        return False

    @staticmethod
    def verify(user_id: int, code: str) -> bool:
        """Verify TOTP code or backup code"""
        import pyotp
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        if uid not in db or not db[uid]["enabled"]:
            return True  # 2FA not enabled, pass through

        # Check backup codes
        if code in db[uid].get("backup_codes", []):
            db[uid]["backup_codes"].remove(code)
            _save_json(TwoFactorAuth.FILE, db)
            AuditLog.log(user_id, "2fa_backup_used", f"Remaining: {len(db[uid]['backup_codes'])}")
            return True

        secret = _decrypt(db[uid]["secret"])
        totp = pyotp.TOTP(secret)
        if totp.verify(code):
            AuditLog.log(user_id, "2fa_verified", "")
            return True

        AuditLog.log(user_id, "2fa_failed", "Invalid code")
        return False

    @staticmethod
    def is_enabled(user_id: int) -> bool:
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        return db.get(uid, {}).get("enabled", False)

    @staticmethod
    def disable(user_id: int):
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        if uid in db:
            db[uid]["enabled"] = False
            _save_json(TwoFactorAuth.FILE, db)
            AuditLog.log(user_id, "2fa_disabled", "")

    @staticmethod
    def get_backup_codes(user_id: int) -> list:
        db = _load_json(TwoFactorAuth.FILE)
        uid = str(user_id)
        return db.get(uid, {}).get("backup_codes", [])


# ═══════════════════════════════════════════
# USER MANAGEMENT
# ═══════════════════════════════════════════
class UserDB:
    """User database dengan role-based access"""
    FILE = "users.json"
    ROLES = ["owner", "admin", "user", "readonly"]

    @staticmethod
    def add_user(user_id: int, username: str = "", role: str = "user"):
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        db[uid] = {
            "username": username,
            "role": role,
            "created": datetime.utcnow().isoformat(),
            "last_active": datetime.utcnow().isoformat(),
            "blocked": False,
        }
        _save_json(UserDB.FILE, db)
        AuditLog.log(user_id, "user_added", f"Role: {role}")

    @staticmethod
    def get_user(user_id: int) -> dict:
        db = _load_json(UserDB.FILE)
        return db.get(str(user_id), {})

    @staticmethod
    def update_activity(user_id: int):
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        if uid in db:
            db[uid]["last_active"] = datetime.utcnow().isoformat()
            _save_json(UserDB.FILE, db)

    @staticmethod
    def block_user(user_id: int):
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        if uid in db:
            db[uid]["blocked"] = True
            _save_json(UserDB.FILE, db)
            AuditLog.log(user_id, "user_blocked", "")

    @staticmethod
    def unblock_user(user_id: int):
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        if uid in db:
            db[uid]["blocked"] = False
            _save_json(UserDB.FILE, db)
            AuditLog.log(user_id, "user_unblocked", "")

    @staticmethod
    def is_blocked(user_id: int) -> bool:
        db = _load_json(UserDB.FILE)
        return db.get(str(user_id), {}).get("blocked", False)

    @staticmethod
    def has_permission(user_id: int, required_role: str) -> bool:
        """Check if user has required role or higher"""
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        if uid not in db:
            return False
        user_role = db[uid].get("role", "user")
        role_hierarchy = {"owner": 0, "admin": 1, "user": 2, "readonly": 3}
        return role_hierarchy.get(user_role, 99) <= role_hierarchy.get(required_role, 99)

    @staticmethod
    def list_users() -> list:
        db = _load_json(UserDB.FILE)
        return [{"id": uid, **data} for uid, data in db.items()]

    @staticmethod
    def set_role(user_id: int, role: str):
        db = _load_json(UserDB.FILE)
        uid = str(user_id)
        if uid in db and role in UserDB.ROLES:
            db[uid]["role"] = role
            _save_json(UserDB.FILE, db)
            AuditLog.log(user_id, "role_changed", f"New role: {role}")
