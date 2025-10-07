# auth_service/main.py
from fastapi import FastAPI, HTTPException, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from schema import Users, UpdateUserSchema
from sqlalchemy.orm import Session
from db import get_db, engine, Base
import models
import jwt
# from crud import (create_user, get_user, authenticate_user, delete_user_soft_,
#                   create_access_token, update_user, get_current_user, delete_user_hard_)
from crud import UserClass
from models import UsersORM
from contextlib import asynccontextmanager

SECRET_KEY = "CHANGE_ME"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup logic ---
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created")

    yield  # 👈 FastAPI runs your app while paused here

    # --- Shutdown logic ---
    print("🛑 Shutting down...")

app = FastAPI(title="Auth Service", lifespan=lifespan)
# app = FastAPI(root_path="/auth")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

runner = UserClass()

@app.post("/api/v1/create_user")
async def insert_user(user: Users,
                      db: Session = Depends(get_db)):
    response = await runner.create_user(user, db)
    return response

@app.get("/api/v1/get_user")
async def find_user(email: str,
                    db: Session = Depends(get_db)):
    response = runner.get_user(email, db)
    return response

@app.post("/api/v1/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(),
                db: Session = Depends(get_db)):
    try:
        user = runner.auth.authenticate_user(form_data.username, form_data.password, db)
        token, exp_time = runner.auth.create_access_token(
            data={"sub": user.username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
            SECRET_KEY = SECRET_KEY,
            ALGORITHM = ALGORITHM
        )
        now_time = int(datetime.now(timezone.utc).timestamp())
        expires_in = exp_time - now_time
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": expires_in,
            "expires_at": datetime.fromtimestamp(exp_time, tz=timezone.utc).isoformat()
            }
    except Exception as e:
        return {
        'error': str(e),
        'details': user
    }

@app.patch("/api/v1/update_user")
async def update(payload: UpdateUserSchema,
                 db: Session = Depends(get_db),
                 token: str = Depends(oauth2_scheme)):
    user_email = runner.get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = runner.update_user(payload, db , user_email)
    return response

@app.delete("/api/v1/delete_user_hard")
def delete_user_hard(db: Session = Depends(get_db),
                    token: str = Depends(oauth2_scheme)):
    user_email = runner.get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = runner.delete_user_hard_(db , user_email)
    return response

@app.delete("/api/v1/delete_user_soft")
def delete_user_soft(db: Session = Depends(get_db),
                    token: str = Depends(oauth2_scheme)):
    user_email = runner.get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = runner.delete_user_soft_(db , user_email)
    return response

@app.get("/api/v1/users/me")
async def read_users_me(token: str = Depends(oauth2_scheme),
                        db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return {
                'statusCode':401,
                'error':'Invalid token',
                'message':'username not found'
            }
        user = db.query(UsersORM).filter(UsersORM.username == username).first()
        return {
            'statusCode':200,
            "username":user.username
            }
    except jwt.PyJWTError:
        return {
            'statusCode':401,
            'error':"Invalid token",
            'user':user
        }

import uvicorn
if __name__ == "__main__":
    config = uvicorn.Config("main:app", host="127.0.0.1", port=8000, workers=4)
    server = uvicorn.Server(config)
    server.run()