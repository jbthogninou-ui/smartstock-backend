import math
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import Category, MovementType, Product, StockMovement
from app.schemas import PaginatedResponse, ProductCreate, ProductPatch, ProductPut, ProductResponse


def _ensure_category_exists(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Catégorie {category_id} introuvable.",
        )
    return category


def _ensure_unique_sku(db: Session, sku: str, exclude_product_id: int | None = None) -> None:
    stmt = select(Product).where(Product.sku == sku)
    if exclude_product_id is not None:
        stmt = stmt.where(Product.id != exclude_product_id)
    if db.scalar(stmt):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Un produit avec le SKU '{sku}' existe déjà.",
        )


def create_product(db: Session, payload: ProductCreate) -> Product:
    _ensure_category_exists(db, payload.category_id)
    _ensure_unique_sku(db, payload.sku)

    product = Product(
        category_id=payload.category_id,
        sku=payload.sku,
        name=payload.name,
        purchase_price=payload.purchase_price,
        sale_price=payload.sale_price,
        quantity=payload.quantity,
        alert_threshold=payload.alert_threshold,
        is_active=payload.is_active,
    )
    db.add(product)
    db.flush()

    if payload.quantity > 0:
        initial_movement = StockMovement(
            product_id=product.id,
            type=MovementType.IN,
            quantity=payload.quantity,
            note="Stock initial à la création du produit",
        )
        db.add(initial_movement)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Un produit avec le SKU '{payload.sku}' existe déjà.",
        )

    return get_product_by_id(db, product.id)


def get_product_by_id(db: Session, product_id: int) -> Product:
    stmt = (
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.id == product_id)
    )
    product = db.scalar(stmt)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Produit {product_id} introuvable.",
        )
    return product


def list_products(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    category_id: int | None = None,
    is_active: bool | None = None,
    low_stock: bool | None = None,
    sort_by: Literal["name", "quantity", "sale_price", "created_at", "sku"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> PaginatedResponse[ProductResponse]:
    stmt = select(Product).options(joinedload(Product.category))
    count_stmt = select(func.count(Product.id))

    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if is_active is not None:
        filters.append(Product.is_active == is_active)
    if low_stock is True:
        filters.append(Product.quantity <= Product.alert_threshold)
    elif low_stock is False:
        filters.append(Product.quantity > Product.alert_threshold)

    if filters:
        stmt = stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

    total = db.scalar(count_stmt) or 0

    sort_column_map = {
        "name": Product.name,
        "quantity": Product.quantity,
        "sale_price": Product.sale_price,
        "created_at": Product.created_at,
        "sku": Product.sku,
    }
    sort_col = sort_column_map[sort_by]
    order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)

    offset = (page - 1) * page_size
    items = list(db.scalars(stmt.order_by(order_expr, Product.id.desc()).offset(offset).limit(page_size)).all())
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    return PaginatedResponse[ProductResponse](
        items=[ProductResponse.model_validate(p) for p in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def put_product(db: Session, product_id: int, payload: ProductPut) -> Product:
    """Remplacement complet (PUT) : tous les attributs métier doivent être fournis.
    Note : le champ `quantity` n'est pas modifiable directement ici ; il passe par les mouvements de stock.
    """
    product = get_product_by_id(db, product_id)
    _ensure_category_exists(db, payload.category_id)
    _ensure_unique_sku(db, payload.sku, exclude_product_id=product_id)

    product.category_id = payload.category_id
    product.sku = payload.sku
    product.name = payload.name
    product.purchase_price = payload.purchase_price
    product.sale_price = payload.sale_price
    product.alert_threshold = payload.alert_threshold
    product.is_active = payload.is_active

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Conflit de données lors de la mise à jour du SKU '{payload.sku}'.",
        )
    return get_product_by_id(db, product_id)


def patch_product(db: Session, product_id: int, payload: ProductPatch) -> Product:
    """Mise à jour partielle (PATCH) : seuls les champs explicitement envoyés sont modifiés."""
    product = get_product_by_id(db, product_id)
    updates = payload.model_dump(exclude_unset=True)

    if "category_id" in updates:
        _ensure_category_exists(db, updates["category_id"])
    if "sku" in updates:
        _ensure_unique_sku(db, updates["sku"], exclude_product_id=product_id)

    for field, value in updates.items():
        setattr(product, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Conflit d'unicité lors de la mise à jour du produit.",
        )
    return get_product_by_id(db, product_id)


def archive_product(db: Session, product_id: int) -> Product:
    """Archivage doux (soft delete) : passe `is_active` à False sans perdre l'historique."""
    product = get_product_by_id(db, product_id)
    product.is_active = False
    db.commit()
    return get_product_by_id(db, product_id)
