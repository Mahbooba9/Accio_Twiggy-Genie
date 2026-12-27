"""Restaurant discovery and menu endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.guardrails import GuardrailViolationError
from app.models import Restaurant, User
from app.routers.auth import get_current_user
from app.schemas import MenuResponse, RestaurantOut
from app.services.commerce import get_menu_service, search_restaurants_service


router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("/meta/facets")
def get_facets(db: Session = Depends(get_db)):
    cities = sorted({r[0] for r in db.query(Restaurant.city).distinct().all()})
    cuisines = sorted({r[0] for r in db.query(Restaurant.cuisine).distinct().all()})
    return {
        "cities": cities,
        "cuisines": cuisines,
        "allergens": ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"],
        "diets": ["veg", "jain", "eggetarian", "nonveg"],
    }


@router.get("", response_model=list[RestaurantOut])
def search_restaurants(
    query: str | None = Query(default=None),
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    veg_only: bool | None = Query(default=None),
    max_price: int | None = Query(default=None, ge=1),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1),
    open_only: bool = Query(default=False),
    limit: int = Query(default=40, ge=1, le=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    results = search_restaurants_service(
        db=db,
        user=current_user,
        query=query,
        city=city,
        cuisine=cuisine,
        veg_only=veg_only,
        max_price=max_price,
        min_rating=min_rating,
        max_eta_minutes=max_eta_minutes,
        open_only=open_only,
        limit=limit,
    )
    return [RestaurantOut(**r) for r in results]


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def get_menu(
    restaurant_id: str,
    veg_only: bool | None = Query(default=None),
    jain_only: bool | None = Query(default=None),
    max_price: int | None = Query(default=None, ge=1),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    exclude_unsafe: bool = Query(default=False),
    query: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = get_menu_service(
            db=db,
            user=current_user,
            restaurant_id=restaurant_id,
            veg_only=veg_only,
            jain_only=jain_only,
            max_price=max_price,
            max_spice=max_spice,
            min_spice=min_spice,
            exclude_unsafe=exclude_unsafe,
            query=query,
        )
        return MenuResponse(**data)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})

