# auth_service/auth_common.py

from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
import jwt

SECRET_KEY = "CHANGE_ME"   # ← same as in main.py
ALGORITHM  = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="http://localhost:8001/login")

def verify_token(token: str = Depends(oauth2_scheme)) -> str:
    """
    Validates the JWT and returns the `sub` (username) claim.
    Raises 401 on failure.
    """
    try:
        payload  = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            raise HTTPException(401, detail="Invalid token payload")
        return username
    except jwt.PyJWTError:
        raise HTTPException(401, detail="Invalid or expired token")
