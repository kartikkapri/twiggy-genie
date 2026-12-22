import asyncio, math
from datetime import timedelta
from sqlalchemy import select, delete, update
from ..db import Session
from ..models import *
CITIES={"Bengaluru":(12.9716,77.5946),"Mumbai":(19.076,72.8777),"Delhi":(28.6139,77.209),
 "Hyderabad":(17.385,78.4867),"Chennai":(13.0827,80.2707),"Pune":(18.5204,73.8567)}
FLOW=["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
_tasks=set()

def travel(u,r):
    a,b,c,d=map(math.radians,(u.lat,u.lng,r.lat,r.lng))
    h=math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return max(5,math.ceil(2*6371*math.asin(math.sqrt(h))*4))

def validate_dish_for_user(user,dish,restaurant):
    """Return the reason a dish is blocked, or None."""
    if not restaurant.is_open: return "Restaurant is closed"
    if restaurant.city.lower()!=user.city.lower(): return "Restaurant does not deliver to your city"
    hit={a.lower() for a in dish.allergens}&{a.lower() for a in user.allergens}
    if hit: return f"Contains your allergen: {', '.join(sorted(hit))}"
    if (user.diet=="veg" and dish.veg_type!="veg") or (user.diet=="eggetarian" and dish.veg_type=="nonveg") \
       or (user.diet=="jain" and not (dish.veg_type=="veg" and dish.jain_friendly)):
        return f"Not allowed for {user.diet} diet"

def _dish(u,d,r):
    why=validate_dish_for_user(u,d,r)
    return {k:getattr(d,k) for k in ("id","restaurant_id","name","veg_type","jain_friendly","spice_level","allergens","price","prep_minutes","rating")}|{"safe":why is None,"blocked_reason":why}

def search_restaurants(db,user,city:str|None=None,cuisine:str|None=None,query:str|None=None,max_price:int|None=None,
        min_rating:float|None=None,max_eta:int|None=None,veg_only:bool|None=None,jain_only:bool|None=None):
    """Find open restaurants with dishes safe for this user. query matches restaurant or dish names."""
    out=[]
    q=select(Restaurant).where(Restaurant.is_open.is_(True))
    for r in db.scalars(q):
        if r.city.lower()!=(city or user.city).lower(): continue
        if cuisine and cuisine.lower() not in r.cuisine.lower(): continue
        if min_rating and r.rating<min_rating: continue
        ds=[d for d in db.scalars(select(Dish).where(Dish.restaurant_id==r.id))
            if not validate_dish_for_user(user,d,r)
            and (not max_price or d.price<=max_price)
            and (not veg_only or d.veg_type=="veg")
            and (not jain_only or (d.veg_type=="veg" and d.jain_friendly))]
        if query and query.lower() not in r.name.lower():
            ds=[d for d in ds if query.lower() in d.name.lower()]
        if max_eta: ds=[d for d in ds if d.prep_minutes+travel(user,r)<=max_eta]
        if not ds: continue
        out.append({"id":r.id,"name":r.name,"cuisine":r.cuisine,"rating":r.rating,
            "eta_from_minutes":min(d.prep_minutes for d in ds)+travel(user,r),
            "untrusted_description":r.description,
            "matching_dishes":[{"id":d.id,"name":d.name,"price":d.price,"spice_level":d.spice_level}
                               for d in sorted(ds,key=lambda d:-d.rating)[:3]]})
    return {"restaurants":sorted(out,key=lambda x:-x["rating"])[:8]}

def get_menu(db,user,restaurant_id:str,max_price:int|None=None,max_spice:int|None=None,diet_safe_only:bool=False):
    """Menu of one restaurant. safe=false dishes cannot be ordered by this user."""
    r=db.get(Restaurant,restaurant_id)
    if not r: raise ValueError("Unknown restaurant")
    ds=[_dish(user,d,r) for d in db.scalars(select(Dish).where(Dish.restaurant_id==r.id))
        if (not max_price or d.price<=max_price) and (not max_spice or d.spice_level<=max_spice)]
    return {"id":r.id,"name":r.name,"is_open":r.is_open,"untrusted_description":r.description,
            "dishes":[d for d in ds if d["safe"] or not diet_safe_only]}

def view_cart(db,user):
    """Show the cart with total and ETA."""
    rows=db.scalars(select(CartItem).where(CartItem.user_id==user.id).order_by(CartItem.dish_id)).all()
    if not rows: return {"items":[],"total_amount":0,"eta_minutes":None,"restaurant_id":None}
    r=db.get(Restaurant,rows[0].restaurant_id)
    pairs=[(c,db.get(Dish,c.dish_id)) for c in rows]
    return {"restaurant_id":r.id,"restaurant_name":r.name,
        "items":[{"dish_id":d.id,"name":d.name,"price":d.price,"quantity":c.quantity} for c,d in pairs],
        "total_amount":sum(d.price*c.quantity for c,d in pairs),
        "eta_minutes":max(d.prep_minutes for _,d in pairs)+travel(user,r)}

def add_to_cart(db,user,dish_id:str,quantity:int=1):
    """Change a dish quantity in the cart by `quantity` (negative removes). One restaurant per cart."""
    d=db.get(Dish,dish_id)
    if not d: raise ValueError("Unknown dish")
    item=db.get(CartItem,(user.id,dish_id))
    new=(item.quantity if item else 0)+quantity
    if new<=0:
        if item: db.delete(item); db.commit()
        return view_cart(db,user)
    if new>50: raise ValueError("Maximum 50 of one dish")
    why=validate_dish_for_user(user,d,db.get(Restaurant,d.restaurant_id))
    if why: raise ValueError(why)
    other=db.scalar(select(CartItem).where(CartItem.user_id==user.id,CartItem.restaurant_id!=d.restaurant_id).limit(1))
    if other: raise ValueError("Cart has another restaurant; remove those items first")
    if item: item.quantity=new
    else: db.add(CartItem(user_id=user.id,dish_id=d.id,restaurant_id=d.restaurant_id,quantity=new))
    db.commit()
    return view_cart(db,user)

def _check_cart(db,user):
    cart=view_cart(db,user)
    if not cart["items"]: raise ValueError("Cart is empty")
    r=db.get(Restaurant,cart["restaurant_id"])
    for i in cart["items"]:
        why=validate_dish_for_user(user,db.get(Dish,i["dish_id"]),r)
        if why: raise ValueError(f"{i['name']}: {why}")
    return cart

def preview_order(db,user):
    """Validate the cart and create a 5-minute confirmation. Show it to the user before ordering."""
    cart=_check_cart(db,user); total=cart["total_amount"]
    c=OrderConfirmation(user_id=user.id,cart_snapshot=cart["items"],total_amount=total,expires_at=now()+timedelta(minutes=5))
    db.add(c); db.commit()
    warnings=[f"Total is above your budget of ₹{user.budget}"] if total>user.budget else []
    return cart|{"confirmation_id":c.id,"requires_high_value_confirm":total>2000,"warnings":warnings,"expires_at":c.expires_at.isoformat()+"Z"}

async def _simulate(order_id):
    for prev,nxt in zip(FLOW,FLOW[1:]):
        await asyncio.sleep(15)
        with Session() as db:
            n=db.execute(update(Order).where(Order.id==order_id,Order.status==prev).values(status=nxt)).rowcount
            db.commit()
        if not n: return

def place_order(db,user,confirmation_id:str,confirm_over_2000:bool=False):
    """Place a previewed order. Only after the user explicitly says yes."""
    c=db.get(OrderConfirmation,confirmation_id)
    if not c or c.user_id!=user.id or c.used or c.expires_at<now(): raise ValueError("Invalid, used or expired confirmation")
    cart=_check_cart(db,user)
    if cart["items"]!=c.cart_snapshot or cart["total_amount"]!=c.total_amount: raise ValueError("Cart changed; preview again")
    if c.total_amount>2000 and not confirm_over_2000: raise ValueError("Above ₹2000: needs a second confirmation")
    loop=asyncio.get_running_loop()
    if not db.execute(update(OrderConfirmation).where(OrderConfirmation.id==c.id,OrderConfirmation.used.is_(False))
                      .values(used=True,confirmed_over_2000=confirm_over_2000)).rowcount: raise ValueError("Already used")
    o=Order(user_id=user.id,restaurant_id=cart["restaurant_id"],items_snapshot=cart["items"],total_amount=c.total_amount,
            eta_minutes=cart["eta_minutes"],delivery_address=user.address or user.city)
    db.add(o); db.execute(delete(CartItem).where(CartItem.user_id==user.id)); db.commit()
    t=loop.create_task(_simulate(o.id)); _tasks.add(t); t.add_done_callback(_tasks.discard)
    return _order(o)

def _order(o):
    return {"order_id":o.id,"status":o.status,"items":o.items_snapshot,"total_amount":o.total_amount,"eta_minutes":o.eta_minutes,"delivery_address":o.delivery_address}
def _mine(db,user,order_id):
    o=db.get(Order,order_id)
    if not o or o.user_id!=user.id: raise ValueError("Order not found")
    return o
def track_order(db,user,order_id:str):
    """Current status of an order."""
    return _order(_mine(db,user,order_id))
def cancel_order(db,user,order_id:str):
    """Cancel an order that is not yet out for delivery."""
    o=_mine(db,user,order_id)
    if o.status not in FLOW[:3]: raise ValueError(f"Cannot cancel: {o.status}")
    o.status="CANCELLED"; db.commit()
    return _order(o)
