# schema.py
from typing import List, Optional, Dict, Any
from typing_extensions import TypedDict, Annotated
from pydantic import BaseModel, Field
from datetime import datetime
from typing import ClassVar

class Users(BaseModel):
    id: str
    username:str
    email:str
    phone:str
    password_hash:str
    is_active:bool
    is_superuser:bool
    created_at:datetime
    updated_at:datetime

    # Optional extras:
    last_login:Optional[datetime]
    email_verified:Optional[bool]
    email_verified_at:Optional[datetime]
    first_name:str
    last_name:str
    avatar_url:Optional[str]

    _counter: ClassVar[int] = 0  # real class variable, not a model field

    @classmethod
    def generate_id(cls) -> str:
        cls._counter += 1
        return f"{cls._counter:03d}"
    
class UpdateUserSchema(BaseModel):
    email: str
    phone: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile_pic: Optional[str] = None
    password: Optional[str] = None