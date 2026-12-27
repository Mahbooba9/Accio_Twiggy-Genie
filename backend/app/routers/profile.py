"""User profile and delivery address management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.eta import default_coords_for_city
from app.models import Address, User
from app.routers.auth import get_current_user
from app.schemas import AddressCreate, AddressOut, ProfileUpdate, UserOut


router = APIRouter(prefix="/api", tags=["Profile & Addresses"])


@router.get("/profile", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    body: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.name is not None:
        current_user.name = body.name.strip()
    if body.diet is not None:
        current_user.diet = body.diet
    if body.allergens is not None:
        current_user.allergens = body.allergens
    if body.default_budget is not None:
        current_user.default_budget = body.default_budget
    if body.default_city is not None:
        current_user.default_city = body.default_city.strip()
    db.commit()

    refreshed = (
        db.query(User)
        .options(joinedload(User.addresses))
        .filter(User.id == current_user.id)
        .first()
    )
    return UserOut.model_validate(refreshed)


@router.get("/addresses", response_model=list[AddressOut])
def list_addresses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Address)
        .filter(Address.user_id == current_user.id)
        .order_by(Address.is_default.desc(), Address.created_at.asc())
        .all()
    )
    return [AddressOut.model_validate(r) for r in rows]


@router.post("/addresses", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def add_address(
    body: AddressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lat, lng = (body.lat, body.lng)
    if lat is None or lng is None:
        lat, lng = default_coords_for_city(body.city)

    if body.is_default:
        db.query(Address).filter(Address.user_id == current_user.id).update({"is_default": False})

    has_any = db.query(Address).filter(Address.user_id == current_user.id).count() > 0
    addr = Address(
        user_id=current_user.id,
        label=body.label.strip(),
        line1=body.line1.strip(),
        city=body.city.strip(),
        lat=lat,
        lng=lng,
        is_default=body.is_default or not has_any,
    )
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return AddressOut.model_validate(addr)


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(
    address_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    addr = (
        db.query(Address)
        .filter(Address.id == address_id, Address.user_id == current_user.id)
        .first()
    )
    if not addr:
        raise HTTPException(status_code=404, detail="Address not found.")
    was_default = addr.is_default
    db.delete(addr)
    db.flush()
    if was_default:
        next_addr = (
            db.query(Address)
            .filter(Address.user_id == current_user.id)
            .order_by(Address.created_at.asc())
            .first()
        )
        if next_addr:
            next_addr.is_default = True
    db.commit()

