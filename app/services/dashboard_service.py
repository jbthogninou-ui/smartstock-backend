from decimal import Decimal

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Category, Product, StockMovement
from app.schemas import DashboardSummary, LowStockProductItem, StockMovementResponse


def get_dashboard_summary(db: Session) -> DashboardSummary:
    total_categories = db.scalar(select(func.count(Category.id))) or 0
    total_active_products = (
        db.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True))) or 0
    )
    total_archived_products = (
        db.scalar(select(func.count(Product.id)).where(Product.is_active.is_(False))) or 0
    )

    agg_row = db.execute(
        select(
            func.coalesce(func.sum(Product.quantity), 0),
            func.coalesce(func.sum(Product.quantity * Product.purchase_price), 0),
            func.coalesce(func.sum(Product.quantity * Product.sale_price), 0),
        ).where(Product.is_active.is_(True))
    ).one()

    total_units_in_stock = int(agg_row[0])
    stock_purchase_value = Decimal(agg_row[1]).quantize(Decimal("0.01"))
    stock_sale_value = Decimal(agg_row[2]).quantize(Decimal("0.01"))

    out_of_stock_count = (
        db.scalar(
            select(func.count(Product.id)).where(
                Product.is_active.is_(True),
                Product.quantity == 0,
            )
        )
        or 0
    )

    low_stock_products_orm = list(
        db.scalars(
            select(Product)
            .options(joinedload(Product.category))
            .where(
                Product.is_active.is_(True),
                Product.quantity <= Product.alert_threshold,
            )
            .order_by(Product.quantity.asc(), Product.name.asc())
        ).all()
    )

    low_stock_items = [
        LowStockProductItem(
            id=p.id,
            sku=p.sku,
            name=p.name,
            category_name=p.category.name,
            quantity=p.quantity,
            alert_threshold=p.alert_threshold,
            is_out_of_stock=p.quantity == 0,
        )
        for p in low_stock_products_orm
    ]

    recent_movements_orm = list(
        db.scalars(
            select(StockMovement)
            .order_by(desc(StockMovement.created_at), desc(StockMovement.id))
            .limit(10)
        ).all()
    )

    return DashboardSummary(
        total_categories=total_categories,
        total_active_products=total_active_products,
        total_archived_products=total_archived_products,
        total_units_in_stock=total_units_in_stock,
        stock_purchase_value=stock_purchase_value,
        stock_sale_value=stock_sale_value,
        out_of_stock_count=out_of_stock_count,
        low_stock_count=len(low_stock_items),
        low_stock_products=low_stock_items,
        recent_movements=[StockMovementResponse.model_validate(m) for m in recent_movements_orm],
    )
