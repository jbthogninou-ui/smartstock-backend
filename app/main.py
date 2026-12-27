from fastapi import FastAPI

from app.routers import categories, dashboard, movements, products

app = FastAPI(
    title="SmartStock API",
    description=(
        "Backend MVP de gestion de stock pour petite boutique : "
        "produits, catégories, mouvements atomiques et alertes de rupture."
    ),
    version="1.0.0",
)

app.include_router(categories.router)
app.include_router(products.router)
app.include_router(movements.router)
app.include_router(dashboard.router)


@app.get("/health", tags=["Santé"])
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
