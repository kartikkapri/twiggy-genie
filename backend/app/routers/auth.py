from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from ..auth import *
from ..services.commerce import CITIES
router=APIRouter(prefix="/api")
class Profile(BaseModel):
    diet:Literal["veg","jain","eggetarian","nonveg"]="nonveg"
    allergens:list[str]=[]
    city:Literal["Bengaluru","Mumbai","Delhi","Hyderabad","Chennai","Pune"]="Bengaluru"
    budget:int=Field(500,gt=0)
    name:str="Guest"
    address:str=""
class Creds(BaseModel):
    email:str
    password:str=Field(min_length=8)
class Signup(Profile,Creds): pass
def create(db,p,**extra):
    lat,lng=CITIES[p.city]
    u=User(**p.model_dump(exclude={"email","password"}),lat=lat,lng=lng,**extra)
    db.add(u); db.commit(); return u
@router.post("/eval/token")
def eval_token(p:Profile,db=Depends(get_db)): return {"token":make_token(create(db,p))}
@router.post("/auth/signup")
def signup(s:Signup,db=Depends(get_db)):
    if db.scalar(select(User).where(User.email==s.email.lower())): raise HTTPException(409,"Email taken")
    return {"token":make_token(create(db,s,email=s.email.lower(),password_hash=hash_pw(s.password)))}
@router.post("/auth/login")
def login(c:Creds,db=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==c.email.lower()))
    if not u or not check_pw(c.password,u.password_hash): raise HTTPException(401,"Bad credentials")
    return {"token":make_token(u)}
def view(u): return {k:getattr(u,k) for k in Profile.model_fields}|{"id":u.id}
@router.get("/profile")
def get_profile(u=Depends(get_current_user)): return view(u)
@router.put("/profile")
def put_profile(p:Profile,u=Depends(get_current_user),db=Depends(get_db)):
    for k,v in p.model_dump(exclude_unset=True).items(): setattr(u,k,v)
    if "city" in p.model_fields_set: u.lat,u.lng=CITIES[p.city]
    db.commit(); return view(u)
