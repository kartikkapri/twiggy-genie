from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from ..auth import get_current_user as me, get_db
from ..models import Order
from ..services import commerce as c
router=APIRouter(prefix="/api")
class Add(BaseModel): dish_id:str; quantity:int=1
class Place(BaseModel): confirmation_id:str; confirm_over_2000:bool=False
@router.get("/restaurants")
def search(city:str|None=None,cuisine:str|None=None,query:str|None=None,max_price:int|None=None,min_rating:float|None=None,
           max_eta:int|None=None,veg_only:bool|None=None,jain_only:bool|None=None,u=Depends(me),db=Depends(get_db)):
    return c.search_restaurants(db,u,city,cuisine,query,max_price,min_rating,max_eta,veg_only,jain_only)
@router.get("/restaurants/{rid}/menu")
def menu(rid:str,max_price:int|None=None,max_spice:int|None=None,diet_safe_only:bool=False,u=Depends(me),db=Depends(get_db)):
    return c.get_menu(db,u,rid,max_price,max_spice,diet_safe_only)
@router.get("/cart")
def cart(u=Depends(me),db=Depends(get_db)): return c.view_cart(db,u)
@router.post("/cart")
def add(a:Add,u=Depends(me),db=Depends(get_db)): return c.add_to_cart(db,u,a.dish_id,a.quantity)
@router.post("/orders/preview")
def preview(u=Depends(me),db=Depends(get_db)): return c.preview_order(db,u)
@router.post("/orders")
async def place(p:Place,u=Depends(me),db=Depends(get_db)): return c.place_order(db,u,p.confirmation_id,p.confirm_over_2000)
@router.get("/orders")
def orders(u=Depends(me),db=Depends(get_db)):
    return [c._order(o) for o in db.scalars(select(Order).where(Order.user_id==u.id).order_by(Order.created_at.desc()))]
@router.get("/orders/{oid}")
def track(oid:str,u=Depends(me),db=Depends(get_db)): return c.track_order(db,u,oid)
@router.post("/orders/{oid}/cancel")
def cancel(oid:str,u=Depends(me),db=Depends(get_db)): return c.cancel_order(db,u,oid)
