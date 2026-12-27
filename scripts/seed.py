"""Script de peuplement initial pour tester rapidement SmartStock."""
from decimal import Decimal

from app.database import SessionLocal
from app.models import Category, MovementType, Product, StockMovement


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(Category).count() > 0:
            print("La base contient déjà des données. Seed ignoré.")
            return

        boissons = Category(name="Boissons", description="Eau, jus, sodas")
        epicerie = Category(name="Épicerie", description="Riz, huile, conserves")
        hygiene = Category(name="Hygiène", description="Savons, dentifrices")
        db.add_all([boissons, epicerie, hygiene])
        db.flush()

        produits = [
            Product(
                category_id=boissons.id,
                sku="BOI-001",
                name="Eau minérale 1.5L",
                purchase_price=Decimal("250.00"),
                sale_price=Decimal("400.00"),
                quantity=24,
                alert_threshold=10,
            ),
            Product(
                category_id=boissons.id,
                sku="BOI-002",
                name="Jus d'ananas 1L",
                purchase_price=Decimal("600.00"),
                sale_price=Decimal("900.00"),
                quantity=4,
                alert_threshold=5,
            ),
            Product(
                category_id=epicerie.id,
                sku="EPI-001",
                name="Riz parfumé 5kg",
                purchase_price=Decimal("3200.00"),
                sale_price=Decimal("4000.00"),
                quantity=0,
                alert_threshold=3,
            ),
            Product(
                category_id=hygiene.id,
                sku="HYG-001",
                name="Savon de toilette",
                purchase_price=Decimal("200.00"),
                sale_price=Decimal("350.00"),
                quantity=15,
                alert_threshold=5,
            ),
        ]
        db.add_all(produits)
        db.flush()

        for p in produits:
            if p.quantity > 0:
                db.add(
                    StockMovement(
                        product_id=p.id,
                        type=MovementType.IN,
                        quantity=p.quantity,
                        note="Stock initial (seed)",
                    )
                )

        db.commit()
        print("Données de démonstration insérées avec succès.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
