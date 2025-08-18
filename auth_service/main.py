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
from crud import (create_user, get_user, authenticate_user, delete_user_soft_,
                  create_access_token, update_user, get_current_user, delete_user_hard_)
from models import UsersORM

SECRET_KEY = "CHANGE_ME"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

app = FastAPI(title="Auth Service")
# app = FastAPI(root_path="/auth")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

# @app.on_event("shutdown")
# def on_shutdown():

@app.post("/create_user")
async def insert_user(user: Users,
                      db: Session = Depends(get_db)):
    response = await create_user(user, db)
    return response

@app.get("/get_user")
async def find_user(email: str,
                    db: Session = Depends(get_db)):
    response = await get_user(email, db)
    return response

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(),
                db: Session = Depends(get_db)):
    user = authenticate_user(form_data.username, form_data.password, db)
    token, exp_time = create_access_token(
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

@app.patch("/update_user")
async def update(payload: UpdateUserSchema,
                 db: Session = Depends(get_db),
                 token: str = Depends(oauth2_scheme)):
    user_email = get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = update_user(payload, db , user_email)
    return response

@app.delete("/delete_user_hard")
def delete_user_hard(db: Session = Depends(get_db),
                    token: str = Depends(oauth2_scheme)):
    user_email = get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = delete_user_hard_(db , user_email)
    return response

@app.delete("/delete_user_soft")
def delete_user_soft(db: Session = Depends(get_db),
                    token: str = Depends(oauth2_scheme)):
    user_email = get_current_user(token, db, SECRET_KEY=SECRET_KEY, ALGORITHM=ALGORITHM)
    response = delete_user_soft_(db , user_email)
    return response

@app.get("/users/me")
async def read_users_me(token: str = Depends(oauth2_scheme),
                        db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(401, detail="Invalid token")
        user = db.query(UsersORM).filter(UsersORM.username == username).first()
        return {"username": user.username}
    except jwt.PyJWTError:
        raise HTTPException(401, detail="Invalid token")
