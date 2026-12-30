"""python -m app.create_admin <username>"""
import getpass, sys
from sqlalchemy.orm import Session
from .core.db import engine
from .core.security import hash_password
from .models import User

if len(sys.argv) != 2:
    sys.exit("الاستخدام: python -m app.create_admin <username>")
username = sys.argv[1].strip()
if len(username) < 3:
    sys.exit("اسم المستخدم يجب أن يكون 3 أحرف على الأقل")
password = getpass.getpass("كلمة المرور (8 أحرف على الأقل): ")
if len(password) < 8:
    sys.exit("كلمة المرور قصيرة")
with Session(engine) as db:
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        sys.exit("اسم المستخدم موجود مسبقاً")
    db.add(User(username=username, password_hash=hash_password(password), role="admin"))
    db.commit()
