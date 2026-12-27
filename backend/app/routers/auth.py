"""Authentication helpers and FastAPI routers for auth + POST /api/eval/token."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.eta import default_coords_for_city
from app.models import Address, User
from app.schemas import (
    AuthResponse,
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    RegisterRequest,
    UserOut,
)
from app.security import create_access_token, decode_access_token, hash_password, verify_password


router = APIRouter(tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate a request using Authorization: Bearer <JWT>."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization bearer token.",
        )
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )
    user_id = payload.get("sub")
    user = (
        db.query(User)
        .options(joinedload(User.addresses))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
        )
    return user


@router.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=body.email,
        name=body.name.strip(),
        password_hash=hash_password(body.password),
        diet=body.diet,
        allergens=body.allergens,
        default_budget=body.default_budget,
        default_city=body.default_city.strip(),
        is_eval_user=False,
    )
    db.add(user)
    db.flush()

    lat, lng = default_coords_for_city(body.default_city)
    db.add(
        Address(
            user_id=user.id,
            label="Home",
            line1=f"Central Area, {body.default_city.strip()}",
            city=body.default_city.strip(),
            lat=lat,
            lng=lng,
            is_default=True,
        )
    )
    db.commit()
    user = (
        db.query(User)
        .options(joinedload(User.addresses))
        .filter(User.id == user.id)
        .first()
    )
    token = create_access_token(user.id, user.email, is_eval_user=False)
    return AuthResponse(token=token, user=UserOut.model_validate(user))


@router.post("/api/auth/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.addresses))
        .filter(User.email == body.email)
        .first()
    )
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    token = create_access_token(user.id, user.email, is_eval_user=user.is_eval_user)
    return AuthResponse(token=token, user=UserOut.model_validate(user))


@router.get("/api/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/api/eval/token", response_model=EvalTokenResponse)
def create_eval_token(body: EvalTokenRequest, db: Session = Depends(get_db)):
    """
    Required India AI Open evaluation contract:
    Accepts {"diet", "allergens", "city", "budget"}, creates a fresh isolated user
    with that profile, and returns {"token": "..."} usable as the MCP bearer token.
    """
    tag = uuid.uuid4().hex[:10]
    email = f"eval-{tag}@twiggy.local"
    random_pw = uuid.uuid4().hex

    user = User(
        email=email,
        name=f"Eval User {tag[:6]}",
        password_hash=hash_password(random_pw),
        diet=body.diet,
        allergens=body.allergens,
        default_budget=body.budget,
        default_city=body.city,
        is_eval_user=True,
    )
    db.add(user)
    db.flush()

    lat, lng = default_coords_for_city(body.city)
    db.add(
        Address(
            user_id=user.id,
            label="Default",
            line1=f"City Center, {body.city}",
            city=body.city,
            lat=lat,
            lng=lng,
            is_default=True,
        )
    )
    db.commit()

    token = create_access_token(user.id, user.email, is_eval_user=True)
    return EvalTokenResponse(token=token)

