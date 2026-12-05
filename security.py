from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext

# Change this secret before deployment. Keep it outside source code in production.
SECRET_KEY = "CHANGE-THIS-TO-A-LONG-RANDOM-SECRET-BEFORE-DEPLOYMENT"
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60 * 24
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)

def create_access_token(user_id: int) -> str:
    expires = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)

def read_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (JWTError, ValueError, KeyError):
        return None
