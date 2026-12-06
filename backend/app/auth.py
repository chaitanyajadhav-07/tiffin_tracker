import hashlib, hmac, os, secrets
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .database import BASE_DIR, get_db
from .models import User

ALGO = "HS256"
TOKEN_DAYS = 30  # long-lived so Mom is not logged out constantly
_bearer = HTTPBearer(auto_error=False)


def _load_secret() -> str:
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = os.path.join(BASE_DIR, ".secret_key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


SECRET = _load_secret()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$")
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return hmac.compare_digest(check, digest)


def create_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET, algorithm=ALGO)


def current_user(cred: HTTPAuthorizationCredentials = Depends(_bearer),
                 db: Session = Depends(get_db)) -> User:
    if not cred:
        raise HTTPException(401, "Please log in")
    try:
        payload = jwt.decode(cred.credentials, SECRET, algorithms=[ALGO])
        user = db.get(User, int(payload["sub"]))
    except Exception:
        raise HTTPException(401, "Session expired. Please log in again")
    if not user:
        raise HTTPException(401, "Please log in")
    return user


def seed_default_user(db: Session):
    if db.query(User).count() == 0:
        db.add(User(
            name=os.environ.get("ADMIN_NAME", "Mom"),
            email=os.environ.get("ADMIN_EMAIL", "mom@tiffintrack.local").lower(),
            hashed_password=hash_password(os.environ.get("ADMIN_PASSWORD", "tiffin123")),
        ))
        db.commit()
