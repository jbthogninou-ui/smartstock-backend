import math

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models import MovementType, Product, StockMovement
from app.schemas import (
    PaginatedResponse,
    StockMovementCreate,
    StockMovementResponse,
    StockMovementWithProductStock,
)


def create_stock_movement(
    db: Session,
    product_id: int,
    payload: StockMovementCreate,
) -> StockMovementWithProductStock:
    """Enregistre une entrée ou une sortie de stock de façon atomique avec verrouillage ligne."""
    # Verrouillage pessimiste (SELECT ... FOR UPDATE) pour éviter les conditions de concurrence
    # (ex: deux caisses qui sortent du stock au même moment).
    stmt = select(Product).where(Product.id == product_id).with_for_update()
    product = db.scalar(stmt)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Produit {product_id} introuvable.",
        )

    if not product.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Impossible d'enregistrer un mouvement : le produit '{product.name}' est archivé.",
        )

    if payload.type == MovementType.OUT and product.quantity < payload.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Stock insuffisant pour '{product.name}' : "
                f"disponible {product.quantity}, demandé {payload.quantity}."
            ),
        )

    if payload.type == MovementType.IN:
        product.quantity += payload.quantity
    else:
        product.quantity -= payload.quantity

    movement = StockMovement(
        product_id=product.id,
        type=payload.type,
        quantity=payload.quantity,
        note=payload.note,
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)
    db.refresh(product)

    return StockMovementWithProductStock(
        movement=StockMovementResponse.model_validate(movement),
        current_stock=product.quantity,
    )


def list_product_movements(
    db: Session,
    product_id: int,
    page: int = 1,
    page_size: int = 20,
    movement_type: MovementType | None = None,
) -> PaginatedResponse[StockMovementResponse]:
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Produit {product_id} introuvable.",
        )

    stmt = select(StockMovement).where(StockMovement.product_id == product_id)
    count_stmt = select(func.count(StockMovement.id)).where(StockMovement.product_id == product_id)

    if movement_type is not None:
        stmt = stmt.where(StockMovement.type == movement_type)
        count_stmt = count_stmt.where(StockMovement.type == movement_type)

    total = db.scalar(count_stmt) or 0
    offset = (page - 1) * page_size
    items = list(
        db.scalars(
            stmt.order_by(desc(StockMovement.created_at), desc(StockMovement.id))
            .offset(offset)
            .limit(page_size)
        ).all()
    )
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    return PaginatedResponse[StockMovementResponse](
        items=[StockMovementResponse.model_validate(m) for m in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
