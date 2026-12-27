from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DashboardSummary
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord"])


@router.get(
    "/summary",
    response_model=DashboardSummary,
    summary="Indicateurs globaux et alertes de rupture",
)
def dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummary:
    return dashboard_service.get_dashboard_summary(db)
