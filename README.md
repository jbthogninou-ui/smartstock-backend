# SmartStock — Backend API (FastAPI + PostgreSQL)

Backend complet de gestion de stock pour petite boutique : gestion des catégories, produits, mouvements de stock atomiques et tableau de bord des alertes de rupture.

## 1. Architecture du projet

```text
smartstock-backend/
├── alembic/                 # Migrations SQL (tables, FK, contraintes CHECK)
├── app/
│   ├── main.py              # Application FastAPI
│   ├── config.py            # Configuration (.env)
│   ├── database.py          # Connexion SQLAlchemy 2.0
│   ├── models.py            # Modèles ORM (Category, Product, StockMovement)
│   ├── schemas.py           # Validation Pydantic v2 (Create, Put, Patch, Response)
│   ├── routers/             # Endpoints REST
│   └── services/            # Logique métier et transactions atomiques
├── scripts/seed.py          # Jeu de données initial
├── tests/                   # Suite de tests Pytest
├── docker-compose.yml       # PostgreSQL 16 + API
└── Dockerfile
```

## 2. Démarrage rapide

### Avec Docker Compose (recommandé)
```bash
cp .env.example .env
docker compose up --build
```
- API disponible sur : `http://localhost:8000`
- Documentation interactive Swagger : `http://localhost:8000/docs`
- Peupler la base avec des données de test :
```bash
docker compose exec api python -m scripts.seed
```

### En local (sans Docker)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

### Lancer les tests
```bash
pytest -v
```
Par défaut les tests utilisent SQLite en mémoire ; pour tester directement sur PostgreSQL :
```bash
TEST_DATABASE_URL="postgresql+psycopg://smartstock:smartstock@localhost:5432/smartstock" pytest -v
```

## 3. Notions clés implémentées

- **Relations PostgreSQL** : `categories` (1) → (N) `products` (1) → (N) `stock_movements`, avec `ON DELETE RESTRICT`.
- **Contraintes `CHECK` en base** :
  - `products.purchase_price >= 0` et `products.sale_price >= 0`
  - `products.quantity >= 0` et `products.alert_threshold >= 0`
  - `stock_movements.quantity > 0`
- **Transactions atomiques & concurrence** : `POST /products/{id}/movements` utilise `SELECT ... FOR UPDATE` (`with_for_update()`) dans une transaction unique pour verrouiller la ligne du produit, vérifier qu'il est actif et que le stock suffit en cas de `OUT`, mettre à jour `products.quantity` et insérer le `StockMovement` atomiquement.
- **PUT vs PATCH** :
  - `PUT /products/{id}` (`ProductPut`) exige **tous** les champs de la ressource (remplacement complet).
  - `PATCH /products/{id}` (`ProductPatch`) utilise `model_dump(exclude_unset=True)` pour ne modifier que les champs envoyés.

## 4. Routes API

| Méthode + Route | Rôle |
|---|---|
| `POST /categories` | Créer une catégorie (`name` unique) |
| `GET /categories` | Lister les catégories |
| `POST /products` | Créer un produit (`sku` unique, stock initial) |
| `GET /products` | Lister avec `page`, `page_size`, `search`, `category_id`, `is_active`, `low_stock`, `sort_by`, `sort_order` |
| `GET /products/{id}` | Détail d'un produit |
| `PUT /products/{id}` | Remplacement complet du produit |
| `PATCH /products/{id}` | Mise à jour partielle (dont archivage `is_active: false`) |
| `POST /products/{id}/archive` | Archiver un produit (soft delete) |
| `POST /products/{id}/movements` | Enregistrer une entrée (`IN`) ou sortie (`OUT`) |
| `GET /products/{id}/movements` | Historique paginé des mouvements du produit |
| `GET /dashboard/summary` | Indicateurs globaux, valeur du stock, ruptures et produits sous seuil |
