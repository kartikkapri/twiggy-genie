import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped as M, mapped_column as col
from .db import Base
def now(): return datetime.now(timezone.utc).replace(tzinfo=None)
def uid(): return str(uuid.uuid4())
class User(Base):
    __tablename__="users"
    id:M[str]=col(primary_key=True,default=uid); email:M[str|None]=col(unique=True); password_hash:M[str|None]
    name:M[str]=col(default="Guest"); address:M[str]=col(default=""); city:M[str]; lat:M[float]; lng:M[float]
    diet:M[str]=col(default="nonveg"); allergens:M[list]=col(JSON,default=list); budget:M[int]=col(default=500)
    created_at:M[datetime]=col(default=now)
class Restaurant(Base):
    __tablename__="restaurants"
    id:M[str]=col(primary_key=True); name:M[str]; city:M[str]; cuisine:M[str]; description:M[str]
    lat:M[float]; lng:M[float]; rating:M[float]; is_open:M[bool]; price_band:M[int]
class Dish(Base):
    __tablename__="dishes"
    id:M[str]=col(primary_key=True); restaurant_id:M[str]=col(ForeignKey("restaurants.id"),index=True)
    name:M[str]; veg_type:M[str]; jain_friendly:M[bool]; spice_level:M[int]; allergens:M[list]=col(JSON)
    price:M[int]; prep_minutes:M[int]; rating:M[float]
class CartItem(Base):
    __tablename__="cart_items"
    user_id:M[str]=col(primary_key=True); dish_id:M[str]=col(primary_key=True)
    restaurant_id:M[str]; quantity:M[int]
class OrderConfirmation(Base):
    __tablename__="confirmations"
    id:M[str]=col(primary_key=True,default=uid); user_id:M[str]; cart_snapshot:M[list]=col(JSON)
    total_amount:M[int]; expires_at:M[datetime]; used:M[bool]=col(default=False); confirmed_over_2000:M[bool]=col(default=False)
class Order(Base):
    __tablename__="orders"
    id:M[str]=col(primary_key=True,default=uid); user_id:M[str]=col(index=True); restaurant_id:M[str]
    items_snapshot:M[list]=col(JSON); total_amount:M[int]; status:M[str]=col(default="PLACED")
    eta_minutes:M[int]; delivery_address:M[str]
    created_at:M[datetime]=col(default=now); updated_at:M[datetime]=col(default=now,onupdate=now)
