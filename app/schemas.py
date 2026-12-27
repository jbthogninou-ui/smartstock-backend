from datetime import datetime
from decimal import Decimal
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import MovementType

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


# --- Categories ---


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, description="Nom unique de la catégorie")
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Le nom de la catégorie ne peut pas être vide.")
        return cleaned


class CategoryResponse(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Products ---


class ProductCreate(BaseModel):
    category_id: int = Field(..., gt=0)
    sku: str = Field(..., min_length=1, max_length=64, description="Référence SKU unique")
    name: str = Field(..., min_length=1, max_length=200)
    purchase_price: Decimal = Field(..., ge=0, decimal_places=2)
    sale_price: Decimal = Field(..., ge=0, decimal_places=2)
    quantity: int = Field(default=0, ge=0, description="Stock initial (>= 0)")
    alert_threshold: int = Field(default=5, ge=0, description="Seuil d'alerte de stock bas")
    is_active: bool = Field(default=True)

    @field_validator("sku", "name")
    @classmethod
    def strip_required_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Ce champ ne peut pas être vide.")
        return cleaned


class ProductPut(BaseModel):
    """Schéma PUT : remplacement complet de la ressource produit (tous les champs obligatoires)."""

    category_id: int = Field(..., gt=0)
    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    purchase_price: Decimal = Field(..., ge=0, decimal_places=2)
    sale_price: Decimal = Field(..., ge=0, decimal_places=2)
    alert_threshold: int = Field(..., ge=0)
    is_active: bool

    @field_validator("sku", "name")
    @classmethod
    def strip_required_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Ce champ ne peut pas être vide.")
        return cleaned


class ProductPatch(BaseModel):
    """Schéma PATCH : mise à jour partielle (seuls les champs fournis sont modifiés)."""

    category_id: int | None = Field(default=None, gt=0)
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    purchase_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    sale_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    alert_threshold: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @field_validator("sku", "name")
    @classmethod
    def strip_optional_text(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Ce champ ne peut pas être vide.")
        return cleaned


class ProductResponse(BaseModel):
    id: int
    category_id: int
    sku: str
    name: str
    purchase_price: Decimal
    sale_price: Decimal
    quantity: int
    alert_threshold: int
    is_active: bool
    is_low_stock: bool
    is_out_of_stock: bool
    created_at: datetime
    updated_at: datetime
    category: CategoryResponse

    model_config = ConfigDict(from_attributes=True)


# --- Stock Movements ---


class StockMovementCreate(BaseModel):
    type: MovementType
    quantity: int = Field(..., gt=0, description="Quantité strictement positive (> 0)")
    note: str | None = Field(default=None, max_length=500)


class StockMovementResponse(BaseModel):
    id: int
    product_id: int
    type: MovementType
    quantity: int
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockMovementWithProductStock(BaseModel):
    movement: StockMovementResponse
    current_stock: int


# --- Dashboard ---


class LowStockProductItem(BaseModel):
    id: int
    sku: str
    name: str
    category_name: str
    quantity: int
    alert_threshold: int
    is_out_of_stock: bool


class DashboardSummary(BaseModel):
    total_categories: int
    total_active_products: int
    total_archived_products: int
    total_units_in_stock: int
    stock_purchase_value: Decimal
    stock_sale_value: Decimal
    out_of_stock_count: int
    low_stock_count: int
    low_stock_products: list[LowStockProductItem]
    recent_movements: list[StockMovementResponse]
