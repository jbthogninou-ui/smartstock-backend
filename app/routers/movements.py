from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MovementType
from app.schemas import (
    PaginatedResponse,
    StockMovementCreate,
    StockMovementResponse,
    StockMovementWithProductStock,
)
from app.services import movement_service

router = APIRouter(prefix="/products", tags=["Mouvements de stock"])


@router.post(
    "/{product_id}/movements",
    response_model=StockMovementWithProductStock,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer une entrée (IN) ou sortie (OUT) de stock",
)
def create_movement(
    product_id: int,
    payload: StockMovementCreate,
    db: Session = Depends(get_db),
) -> StockMovementWithProductStock:
    return movement_service.create_stock_movement(db, product_id, payload)


@router.get(
    "/{product_id}/movements",
    response_model=PaginatedResponse[StockMovementResponse],
    summary="Consulter l'historique des mouvements d'un produit",
)
def list_movements(
    product_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    type: MovementType | None = Query(default=None, description="Filtrer par IN ou OUT"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[StockMovementResponse]:
    return movement_service.list_product_movements(
        db=db,
        product_id=product_id,
        page=page,
        page_size=page_size,
        movement_type=type,
    )
