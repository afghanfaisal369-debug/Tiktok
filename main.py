from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
import shutil

from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from .database import Base, engine, get_db
from . import models, schemas
from .security import hash_password, verify_password, create_access_token, read_token

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Short Video Social Network API", version="1.0.0",
              description="Backend API for a TikTok-style social application.")
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    user_id = read_token(token)
    user = db.query(models.User).filter(models.User.id == user_id).first() if user_id else None
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired login token")
    return user

def post_dict(post, viewer_id, db):
    return {
        "id": post.id, "user_id": post.user_id, "caption": post.caption,
        "media_url": post.media_url, "media_type": post.media_type,
        "created_at": post.created_at,
        "likes_count": db.query(models.Like).filter_by(post_id=post.id).count(),
        "comments_count": db.query(models.Comment).filter_by(post_id=post.id).count(),
        "shares_count": db.query(models.Share).filter_by(post_id=post.id).count(),
        "liked_by_me": db.query(models.Like).filter_by(post_id=post.id, user_id=viewer_id).first() is not None
    }

@app.get("/")
def home():
    return {"message": "Social Network API is running", "docs": "/docs"}

@app.post("/auth/register", response_model=schemas.UserOut, status_code=201)
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter(or_(models.User.username == data.username,
                                       models.User.email == data.email)).first():
        raise HTTPException(409, "Username or email already exists")
    user = models.User(username=data.username, email=data.email,
                       full_name=data.full_name, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return user

@app.post("/auth/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect username or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}

@app.get("/users/me", response_model=schemas.UserOut)
def my_profile(user=Depends(current_user)):
    return user

@app.patch("/users/me", response_model=schemas.UserOut)
def update_profile(data: schemas.ProfileUpdate, user=Depends(current_user), db: Session = Depends(get_db)):
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    db.commit(); db.refresh(user)
    return user

@app.get("/users/{username}", response_model=schemas.UserOut)
def get_profile(username: str, db: Session = Depends(get_db), viewer=Depends(current_user)):
    user = db.query(models.User).filter_by(username=username).first()
    if not user: raise HTTPException(404, "User not found")
    return user

@app.post("/users/{user_id}/follow")
def follow_user(user_id: int, viewer=Depends(current_user), db: Session = Depends(get_db)):
    if user_id == viewer.id: raise HTTPException(400, "You cannot follow yourself")
    target = db.query(models.User).filter_by(id=user_id).first()
    if not target: raise HTTPException(404, "User not found")
    existing = db.query(models.Follow).filter_by(follower_id=viewer.id, following_id=user_id).first()
    if existing:
        db.delete(existing); db.commit()
        return {"following": False}
    db.add(models.Follow(follower_id=viewer.id, following_id=user_id)); db.commit()
    return {"following": True}

@app.get("/users/{user_id}/counts")
def user_counts(user_id: int, db: Session = Depends(get_db)):
    return {
        "followers": db.query(models.Follow).filter_by(following_id=user_id).count(),
        "following": db.query(models.Follow).filter_by(follower_id=user_id).count(),
        "posts": db.query(models.Post).filter_by(user_id=user_id).count()
    }

@app.post("/upload")
def upload_media(file: UploadFile = File(...), user=Depends(current_user)):
    allowed = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov"}
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in allowed: raise HTTPException(400, "Allowed files: jpg, png, webp, mp4, mov")
    if file.content_type not in {"image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime"}:
        raise HTTPException(400, "Unsupported media type")
    name = f"{uuid4().hex}{suffix}"
    destination = UPLOAD_DIR / name
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"media_url": f"/uploads/{name}", "media_type": "video" if suffix in {".mp4", ".mov"} else "image"}

@app.post("/posts", response_model=schemas.PostOut, status_code=201)
def create_post(media_url: str, caption: str = "", media_type: str = "video",
                user=Depends(current_user), db: Session = Depends(get_db)):
    if media_type not in {"video", "image"}: raise HTTPException(400, "media_type must be video or image")
    post = models.Post(user_id=user.id, media_url=media_url, caption=caption, media_type=media_type)
    db.add(post); db.commit(); db.refresh(post)
    return post_dict(post, user.id, db)

@app.get("/posts/{post_id}")
def get_post(post_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
    post = db.query(models.Post).filter_by(id=post_id).first()
    if not post: raise HTTPException(404, "Post not found")
    return post_dict(post, user.id, db)

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
    post = db.query(models.Post).filter_by(id=post_id).first()
    if not post: raise HTTPException(404, "Post not found")
    if post.user_id != user.id: raise HTTPException(403, "You can delete only your own post")
    db.delete(post); db.commit()
    return {"deleted": True}

@app.get("/feed")
def feed(skip: int = 0, limit: int = 20, user=Depends(current_user), db: Session = Depends(get_db)):
    limit = max(1, min(limit, 50))
    followed_ids = [x.following_id for x in db.query(models.Follow).filter_by(follower_id=user.id).all()]
    ids = followed_ids + [user.id]
    posts = db.query(models.Post).filter(models.Post.user_id.in_(ids)).order_by(
        models.Post.created_at.desc()).offset(skip).limit(limit).all()
    return [post_dict(p, user.id, db) for p in posts]

@app.post("/posts/{post_id}/like")
def toggle_like(post_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
    post = db.query(models.Post).filter_by(id=post_id).first()
    if not post: raise HTTPException(404, "Post not found")
    like = db.query(models.Like).filter_by(post_id=post_id, user_id=user.id).first()
    if like:
        db.delete(like); db.commit()
        return {"liked": False}
    db.add(models.Like(post_id=post_id, user_id=user.id)); db.commit()
    return {"liked": True}

@app.post("/posts/{post_id}/comments", response_model=schemas.CommentOut, status_code=201)
def add_comment(post_id: int, data: schemas.CommentIn, user=Depends(current_user), db: Session = Depends(get_db)):
    if not db.query(models.Post).filter_by(id=post_id).first(): raise HTTPException(404, "Post not found")
    comment = models.Comment(post_id=post_id, user_id=user.id, text=data.text)
    db.add(comment); db.commit(); db.refresh(comment)
    return comment

@app.get("/posts/{post_id}/comments", response_model=list[schemas.CommentOut])
def list_comments(post_id: int, skip: int = 0, limit: int = 50, db: Session = Depends(get_db), user=Depends(current_user)):
    if not db.query(models.Post).filter_by(id=post_id).first(): raise HTTPException(404, "Post not found")
    return db.query(models.Comment).filter_by(post_id=post_id).order_by(
        models.Comment.created_at.desc()).offset(skip).limit(min(limit, 100)).all()

@app.post("/posts/{post_id}/share")
def share_post(post_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
    if not db.query(models.Post).filter_by(id=post_id).first(): raise HTTPException(404, "Post not found")
    db.add(models.Share(post_id=post_id, user_id=user.id)); db.commit()
    return {"shared": True, "post_id": post_id}

@app.post("/stories", response_model=schemas.StoryOut, status_code=201)
def create_story(media_url: str, caption: str = "", media_type: str = "image",
                 user=Depends(current_user), db: Session = Depends(get_db)):
    if media_type not in {"video", "image"}: raise HTTPException(400, "media_type must be video or image")
    now = datetime.utcnow()
    story = models.Story(user_id=user.id, media_url=media_url, caption=caption,
                         media_type=media_type, expires_at=now + timedelta(hours=24))
    db.add(story); db.commit(); db.refresh(story)
    return story

@app.get("/stories", response_model=list[schemas.StoryOut])
def active_stories(user=Depends(current_user), db: Session = Depends(get_db)):
    followed = [x.following_id for x in db.query(models.Follow).filter_by(follower_id=user.id).all()]
    ids = followed + [user.id]
    return db.query(models.Story).filter(models.Story.user_id.in_(ids),
        models.Story.expires_at > datetime.utcnow()).order_by(models.Story.created_at.desc()).all()

@app.delete("/stories/{story_id}")
def delete_story(story_id: int, user=Depends(current_user), db: Session = Depends(get_db)):
    story = db.query(models.Story).filter_by(id=story_id).first()
    if not story: raise HTTPException(404, "Story not found")
    if story.user_id != user.id: raise HTTPException(403, "You can delete only your own story")
    db.delete(story); db.commit()
    return {"deleted": True}
