import json
from pathlib import Path
from typing import Any
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Dish, Restaurant


def load_json_file(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def seed_database(db: Session, dataset_dir: Path | None = None) -> dict[str, int]:
    """
    Idempotently seed all 120 restaurants and 3,000 dishes from the preserved dataset.
    Original IDs (R001..R120, D0001..D3000) and descriptions are kept intact.
    """
    settings = get_settings()
    data_path = dataset_dir or settings.resolved_dataset_dir

    restaurants_file = data_path / "restaurants.json"
    dishes_file = data_path / "dishes.json"
    if not restaurants_file.exists() or not dishes_file.exists():
        raise FileNotFoundError(
            f"Dataset files not found in {data_path}. Expected restaurants.json and dishes.json."
        )

    existing_restaurants = db.query(Restaurant).count()
    existing_dishes = db.query(Dish).count()
    if existing_restaurants >= 120 and existing_dishes >= 3000:
        return {"restaurants": existing_restaurants, "dishes": existing_dishes, "seeded": 0}

    restaurants_data = load_json_file(restaurants_file)
    dishes_data = load_json_file(dishes_file)

    existing_r_ids = {row[0] for row in db.query(Restaurant.id).all()}
    new_restaurants = []
    for r in restaurants_data:
        if r["id"] in existing_r_ids:
            continue
        new_restaurants.append(
            Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description", ""),
                lat=float(r["lat"]),
                lng=float(r["lng"]),
                rating=float(r["rating"]),
                open_hours=r.get("open_hours", "10:00-23:00"),
                is_open=bool(r.get("is_open", True)),
                price_band=int(r.get("price_band", 2)),
            )
        )
    if new_restaurants:
        db.add_all(new_restaurants)
        db.commit()

    existing_d_ids = {row[0] for row in db.query(Dish.id).all()}
    new_dishes = []
    for d in dishes_data:
        if d["id"] in existing_d_ids:
            continue
        new_dishes.append(
            Dish(
                id=d["id"],
                restaurant_id=d["restaurant_id"],
                name=d["name"],
                veg_type=d["veg_type"],
                jain_friendly=bool(d.get("jain_friendly", False)),
                spice_level=int(d.get("spice_level", 1)),
                allergens=list(d.get("allergens") or []),
                price=int(d["price"]),
                prep_minutes=int(d.get("prep_minutes", 15)),
                rating=float(d.get("rating", 4.0)),
                is_available=True,
            )
        )
    if new_dishes:
        db.add_all(new_dishes)
        db.commit()

    return {
        "restaurants": db.query(Restaurant).count(),
        "dishes": db.query(Dish).count(),
        "seeded": len(new_restaurants) + len(new_dishes),
    }


if __name__ == "__main__":
    from app.database import SessionLocal, init_db

    init_db()
    with SessionLocal() as session:
        result = seed_database(session)
        print("Seed result:", result)

