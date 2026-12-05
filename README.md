# TikTok-style Social Network — Backend

دا د TikTok په څېر د ټولنیزې شبکې لومړنی Backend دی. ټکنالوژي: FastAPI + SQLite + SQLAlchemy.

## شامل امکانات
- د کارن ثبت او Login (JWT token)
- پروفایل او د پروفایل سمون
- Follow / Unfollow
- د عکس او ویډیو اپلوډ
- پوسټ جوړول، Feed او د خپل پوسټ حذف
- Like / Unlike
- Comment او د تبصرو کتنه
- Share شمېرل
- Story جوړول، د ۲۴ ساعتونو وروسته ختمېدل، او حذف

## نصب او چلول

Python 3.10 یا نوی نصب کړئ. په Terminal/CMD کې د پروژې فولډر ته لاړ شئ:

```bash
python -m venv venv
# Windows:
venv\\Scripts\\activate
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

بیا دا پاڼې خلاصې کړئ:
- API: http://127.0.0.1:8000
- د API د ازموینې اسناد: http://127.0.0.1:8000/docs

## د کارولو ترتیب
1. `POST /auth/register` — نوی حساب جوړ کړئ.
2. `POST /auth/login` — username او password ورکړئ؛ `access_token` ترلاسه کړئ.
3. په Swagger کې د **Authorize** تڼۍ کې token ولیکئ (د `Bearer ` له لیکلو پرته).
4. `POST /upload` — عکس یا ویډیو پورته کړئ؛ `media_url` ترلاسه کړئ.
5. `POST /posts` یا `POST /stories` — د ترلاسه شوي `media_url` په کارولو پوسټ/سټوري جوړ کړئ.

## مهم API مسیرونه

| Method | Endpoint | کار |
|---|---|---|
| POST | `/auth/register` | ثبت نام |
| POST | `/auth/login` | Login |
| GET/PATCH | `/users/me` | خپل پروفایل / سمون |
| POST | `/users/{user_id}/follow` | Follow یا Unfollow |
| POST | `/upload` | عکس/ویډیو اپلوډ |
| POST | `/posts` | پوسټ جوړول |
| GET | `/feed` | Feed |
| POST | `/posts/{post_id}/like` | Like / Unlike |
| POST/GET | `/posts/{post_id}/comments` | تبصره / تبصرې |
| POST | `/posts/{post_id}/share` | Share |
| POST/GET | `/stories` | Story جوړول / لیدل |
| DELETE | `/stories/{story_id}` | Story حذف |

## یادونې
- SQLite ډیټابېس په لومړي اجرا کې په اتومات ډول `social_app.db` جوړوي.
- اپلوډ شوي فایلونه په `uploads/` فولډر کې ساتل کېږي.
- دا د زده کړې او لومړني Prototype نسخه ده. د عام استعمال لپاره باید د SECRET_KEY خوندي مدیریت، د فایلونو د اندازې محدودیت، rate limiting، د شخصي حسابونو د لاسرسي قواعد، moderation/reporting، backup او production hosting اضافه شي.
- د Frontend (HTML/CSS/JavaScript) لا نه دی جوړ شوی؛ دا یوازې Backend دی.
