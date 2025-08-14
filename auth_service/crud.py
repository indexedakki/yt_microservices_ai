# crud.py
from fastapi import HTTPException, status
from datetime import datetime
import bcrypt
import uuid
import datetime
import time
import os
from models import UsersORM
from schema import Users, UpdateUserSchema
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from typing import Optional
from datetime import datetime, timedelta, timezone
import jwt

from logger_setup import setup_logger
logger = setup_logger(__name__, "logs/app.log")

RETRYABLE_ERRORS = {'08S01', 'HYT00', '08001', '40001'}

def with_retry(func, *args, retries=3, delay=2, **kwargs):
    for attempt in range(retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if e.args[0] in RETRYABLE_ERRORS and attempt < retries - 1:
                logger.warning(f"Retrying due to transient error {e.args[0]}: {e}. Attempt {attempt+1}/{retries}")
                time.sleep(delay)
            else:
                raise

# configure password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
# Login user
def authenticate_user(username: str, password: str, db: Session) -> Optional[UsersORM]:
    """
    Authenticate a user by username and password.
    Returns:
        UsersORM if authentication is successful and user is active, otherwise None.
    """
    user: Optional[UsersORM] = db.query(UsersORM).filter(UsersORM.username == username).first()
    if not user:
        raise HTTPException(404, detail="No User Found")
    # verify password
    if not verify_password(password, user.password_hash):
        raise HTTPException(401, detail="Invalid password")
    # optional: check if account is active
    if not user.is_active:
        raise HTTPException(402, detail="Account is disabled")
    return user

# Verify password
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if plain_password matches hashed_password."""
    if not plain_password or not hashed_password:
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # in case of malformed hash or unsupported algorithm
        return False
    
# Create access token
def create_access_token(data: dict, expires_delta: timedelta, SECRET_KEY, ALGORITHM):
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM), int(expire.timestamp())

# Generate Hash password
def hash_password(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt)

# Create user
async def create_user(user: Users, db: Session):
    try:
        orm_obj = UsersORM(
        id               = user.id,
        username         = user.username,
        email            = user.email,
        phone            = user.phone,
        password_hash    = hash_password(user.password_hash),
        is_active        = user.is_active,
        is_superuser     = user.is_superuser,
        created_at       = user.created_at,
        updated_at       = user.updated_at,

        # Optional extras:
        last_login       = user.last_login,
        email_verified   = user.email_verified,
        email_verified_at= user.email_verified_at,
        first_name       = user.first_name,
        last_name        = user.last_name,
        avatar_url       = user.avatar_url
        )
        db.add(orm_obj)
        db.commit()
        db.refresh(orm_obj)
        logger.info(f"User created successfully with email: {user.email}")
        return {"message": f"User '{user.username}' created successfully"}
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return {"message": f"Failed to create user '{user.username}'"}

# READ - Get User by Email
def get_user(email: str, db: Session):
    try:
        user = db.query(UsersORM).filter(UsersORM.email == email).first()
        if user:
            logger.info(f"User found with email: {email}")
            return user
        else:
            logger.warning(f"User not found with email: {email}")
            return None
    except Exception as e:
        logger.error(f"Error fetching user: {e}")
        return None
    finally:
        db.close()

# Get current user for updates
def get_current_user(token: str, db: Session, SECRET_KEY, ALGORITHM):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = db.query(UsersORM).filter(UsersORM.username == username).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return user.email

# Update user
def update_user(payload: UpdateUserSchema, db: Session, email: str) -> Optional[UsersORM]:
    logger.info(f"Reqeusted Payload: {payload}")

    field_map = {"profile_pic": "avatar_url"}

    user = db.query(UsersORM).filter(UsersORM.email == email).first()
    if not user:
        return None
    
    updates = {}
    if payload.first_name != "":
        updates["first_name"] = payload.first_name
    if payload.last_name != "":
        updates["last_name"] = payload.last_name
    if payload.profile_pic != "":
        updates[field_map["profile_pic"]] = payload.profile_pic
    if payload.phone != "":
        updates["phone"] = payload.phone
    if payload.password != "":
        updates["password_hash"] = hash_password(payload.password)
        logger.info(f"User with {email} updated password: {payload.password}")

    if not updates:
        return user

    for k, v in updates.items():
        if hasattr(user, k):
            setattr(user, k, v)

    if hasattr(user, "updated_at"):
        user.updated_at = datetime.now(timezone.utc)

    db.add(user)
    db.commit()
    db.refresh(user)
    return user

# Hard Delete
def delete_user_hard_(db: Session, email: str) -> Optional[UsersORM]:
    """
    Hard-delete using an existing Session. Returns the deleted UsersORM instance
    (detached) or None if not found.
    """
    user = db.query(UsersORM).filter(UsersORM.email == email).first()
    if not user:
        return None
    try:
        # make a copy to return after deletion if you want the data
        deleted = UsersORM(**{c.name: getattr(user, c.name) for c in user.__table__.columns})
        db.delete(user)
        db.commit()
        return deleted
    except Exception:
        db.rollback()
        raise

# Soft delete
def delete_user_soft_(db: Session, email: str) -> Optional[UsersORM]:
    user = db.query(UsersORM).filter(UsersORM.email == email).first()
    if not user:
        return None
    user.is_active = False
    if hasattr(user, "updated_at"):
        user.updated_at = datetime.now(timezone.utc)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
