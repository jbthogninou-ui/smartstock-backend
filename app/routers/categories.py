from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CategoryCreate, CategoryResponse
from app.services import category_service

router = APIRouter(prefix="/categories", tags=["Catégories"])


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une catégorie",
)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> CategoryResponse:
    category = category_service.create_category(db, payload)
    return CategoryResponse.model_validate(category)


@router.get(
    "",
    response_model=list[CategoryResponse],
    summary="Lister les catégories",
)
def list_categories(db: Session = Depends(get_db)) -> list[CategoryResponse]:
    categories = category_service.list_categories(db)
    return [CategoryResponse.model_validate(c) for c in categories]
