import os, jwt, hashlib, hmac, secrets, time
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from .db import Session, get_db
from .models import User
SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me-32-bytes!!")
def make_token(user):
    return jwt.encode({"sub": user.id, "exp": int(time.time())+86400*7}, SECRET, "HS256")
def verify_token(token, db=None):
    try: sub = jwt.decode(token, SECRET, algorithms=["HS256"])["sub"]
    except (jwt.PyJWTError, KeyError): return None
    if db: return db.get(User, sub)
    with Session() as s: return s.get(User, sub)
def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt+"$"+hashlib.scrypt(pw.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()
def check_pw(pw, h): return bool(h) and hmac.compare_digest(hash_pw(pw, h.split("$")[0]), h)
def get_current_user(cred=Depends(HTTPBearer()), db=Depends(get_db)):
    user = verify_token(cred.credentials, db)
    if not user: raise HTTPException(401, "Invalid token")
    return user
