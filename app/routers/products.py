from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    PaginatedResponse,
    ProductCreate,
    ProductPatch,
    ProductPut,
    ProductResponse,
)
from app.services import product_service

router = APIRouter(prefix="/products", tags=["Produits"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un produit",
)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> ProductResponse:
    product = product_service.create_product(db, payload)
    return ProductResponse.model_validate(product)


@router.get(
    "",
    response_model=PaginatedResponse[ProductResponse],
    summary="Lister les produits avec pagination, filtres, tri et recherche",
)
def list_products(
    page: int = Query(default=1, ge=1, description="Numéro de page (1-indexé)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Taille de la page"),
    search: str | None = Query(default=None, description="Recherche par nom ou SKU"),
    category_id: int | None = Query(default=None, gt=0, description="Filtrer par catégorie"),
    is_active: bool | None = Query(default=None, description="Filtrer par statut actif/archivé"),
    low_stock: bool | None = Query(
        default=None,
        description="Si true, retourne uniquement les produits sous ou au seuil d'alerte",
    ),
    sort_by: Literal["name", "quantity", "sale_price", "created_at", "sku"] = Query(
        default="created_at",
        description="Champ de tri",
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc", description="Ordre de tri"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductResponse]:
    return product_service.list_products(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        is_active=is_active,
        low_stock=low_stock,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Détail d'un produit",
)
def get_product(product_id: int, db: Session = Depends(get_db)) -> ProductResponse:
    product = product_service.get_product_by_id(db, product_id)
    return ProductResponse.model_validate(product)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Remplacer un produit (PUT : tous les champs requis)",
)
def put_product(
    product_id: int,
    payload: ProductPut,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = product_service.put_product(db, product_id, payload)
    return ProductResponse.model_validate(product)


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Modifier certains champs d'un produit (PATCH)",
)
def patch_product(
    product_id: int,
    payload: ProductPatch,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = product_service.patch_product(db, product_id, payload)
    return ProductResponse.model_validate(product)


@router.post(
    "/{product_id}/archive",
    response_model=ProductResponse,
    summary="Archiver un produit (soft delete)",
)
def archive_product(product_id: int, db: Session = Depends(get_db)) -> ProductResponse:
    product = product_service.archive_product(db, product_id)
    return ProductResponse.model_validate(product)
