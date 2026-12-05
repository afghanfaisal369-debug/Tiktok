from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=100)

class LoginIn(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    full_name: str
    bio: str
    avatar_url: str
    is_private: bool
    created_at: datetime
    class Config:
        from_attributes = True

class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    bio: str | None = Field(default=None, max_length=300)
    avatar_url: str | None = None
    is_private: bool | None = None

class PostOut(BaseModel):
    id: int
    user_id: int
    caption: str
    media_url: str
    media_type: str
    created_at: datetime
    likes_count: int = 0
    comments_count: int = 0
    shares_count: int = 0
    liked_by_me: bool = False

class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

class CommentOut(BaseModel):
    id: int
    user_id: int
    post_id: int
    text: str
    created_at: datetime
    class Config:
        from_attributes = True

class StoryOut(BaseModel):
    id: int
    user_id: int
    media_url: str
    media_type: str
    caption: str
    created_at: datetime
    expires_at: datetime
    class Config:
        from_attributes = True
