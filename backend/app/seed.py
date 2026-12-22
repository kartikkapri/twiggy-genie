import json
from pathlib import Path
from .db import Base, engine, Session
from .models import Restaurant, Dish
DATA = Path(__file__).resolve().parents[2] / "data"
def seed():
    Base.metadata.create_all(engine)
    with Session() as db:
        for model, f in ((Restaurant,"restaurants.json"),(Dish,"dishes.json")):
            keys = model.__table__.columns.keys()
            for row in json.loads((DATA/f).read_text(encoding="utf-8")):
                db.merge(model(**{k: row[k] for k in keys}))
            db.commit()
if __name__ == "__main__":
    seed(); print("Seeded")
