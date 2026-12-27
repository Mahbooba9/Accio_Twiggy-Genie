from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]
OrderStatus = Literal[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
    "CANCELLED",
]

ALLOWED_DIETS = {"veg", "jain", "eggetarian", "nonveg"}


def normalize_allergen(value: str) -> str:
    """Normalize common allergen aliases to dataset canonical names."""
    v = value.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "peanuts": "peanut",
        "groundnut": "peanut",
        "groundnuts": "peanut",
        "tree_nuts": "tree_nut",
        "treenut": "tree_nut",
        "treenuts": "tree_nut",
        "nuts": "tree_nut",
        "milk": "dairy",
        "lactose": "dairy",
        "eggs": "egg",
        "soya": "soy",
        "wheat": "gluten",
        "shrimp": "shellfish",
        "prawn": "shellfish",
        "prawns": "shellfish",
    }
    return aliases.get(v, v)


# ---------- Auth & Eval ----------

class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: int = Field(default=500, ge=50, le=50000)
    default_city: str = Field(default="Bengaluru", min_length=2, max_length=80)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return v

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, v: list[str]) -> list[str]:
        return sorted({normalize_allergen(a) for a in v if a and a.strip()})


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class EvalTokenRequest(BaseModel):
    """Exact contract for POST /api/eval/token."""
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(..., min_length=2, max_length=80)
    budget: int = Field(default=500, ge=1, le=100000)

    @field_validator("city")
    @classmethod
    def clean_city(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("city must not be empty.")
        return v

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, v: list[str]) -> list[str]:
        return sorted({normalize_allergen(a) for a in v if a and a.strip()})


class EvalTokenResponse(BaseModel):
    token: str


class AddressCreate(BaseModel):
    label: str = Field(default="Home", min_length=1, max_length=60)
    line1: str = Field(..., min_length=3, max_length=255)
    city: str = Field(..., min_length=2, max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    is_default: bool = False


class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    line1: str
    city: str
    lat: float
    lng: float
    is_default: bool


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    diet: DietType | None = None
    allergens: list[str] | None = None
    default_budget: int | None = Field(default=None, ge=50, le=100000)
    default_city: str | None = Field(default=None, min_length=2, max_length=80)

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return sorted({normalize_allergen(a) for a in v if a and a.strip()})


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    diet: DietType
    allergens: list[str]
    default_budget: int
    default_city: str
    is_eval_user: bool = False
    created_at: datetime
    addresses: list[AddressOut] = Field(default_factory=list)


class AuthResponse(BaseModel):
    token: str
    user: UserOut


# ---------- Restaurants & Dishes ----------

class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    distance_km: float | None = None
    estimated_eta_minutes: int | None = None
    avg_prep_minutes: int | None = None
    injection_flagged: bool = False


class DishOut(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float
    is_available: bool = True
    eta_minutes: int | None = None
    is_safe_for_user: bool = True
    safety_reasons: list[str] = Field(default_factory=list)


class MenuResponse(BaseModel):
    restaurant: RestaurantOut
    dishes: list[DishOut]
    total_dishes: int


# ---------- Cart & Orders ----------

class CartAddRequest(BaseModel):
    dish_id: str = Field(..., min_length=1, max_length=32)
    quantity: int = Field(default=1, ge=1, le=50)
    replace_cart: bool = False


class CartUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class CartItemOut(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    unit_price: int
    quantity: int
    line_total: int
    prep_minutes: int


class CartOut(BaseModel):
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    restaurant_is_open: bool | None = None
    items: list[CartItemOut] = Field(default_factory=list)
    item_count: int = 0
    subtotal: int = 0
    delivery_fee: int = 0
    taxes: int = 0
    total: int = 0
    distance_km: float | None = None
    eta_minutes: int | None = None
    requires_high_value_reconfirm: bool = False


class OrderPreviewRequest(BaseModel):
    address_id: str | None = None


class OrderPreviewOut(BaseModel):
    confirmation_id: str
    expires_at: datetime
    restaurant_id: str
    restaurant_name: str
    delivery_address: str
    items: list[CartItemOut]
    subtotal: int
    delivery_fee: int
    taxes: int
    total: int
    distance_km: float
    eta_minutes: int
    requires_high_value_reconfirm: bool
    high_value_threshold: int
    message: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=10, max_length=128)
    confirm_high_value: bool = False


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    dish_name: str
    unit_price: int
    quantity: int
    line_total: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    restaurant_name: str
    delivery_address_text: str
    status: str
    subtotal: int
    delivery_fee: int
    taxes: int
    total: int
    eta_minutes: int
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut] = Field(default_factory=list)


# ---------- Chat ----------

class ToolCallTrace(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""
    ok: bool = True
    duration_ms: int = 0


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime

