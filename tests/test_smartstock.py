from fastapi.testclient import TestClient


def _create_sample_category(client: TestClient, name: str = "Boissons") -> dict:
    resp = client.post("/categories", json={"name": name, "description": "Catégorie test"})
    assert resp.status_code == 201
    return resp.json()


def _create_sample_product(
    client: TestClient,
    category_id: int,
    sku: str = "SKU-001",
    name: str = "Eau 1.5L",
    quantity: int = 10,
    alert_threshold: int = 5,
) -> dict:
    resp = client.post(
        "/products",
        json={
            "category_id": category_id,
            "sku": sku,
            "name": name,
            "purchase_price": "250.00",
            "sale_price": "400.00",
            "quantity": quantity,
            "alert_threshold": alert_threshold,
            "is_active": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_create_and_list_categories(client: TestClient) -> None:
    cat = _create_sample_category(client, "Épicerie")
    assert cat["name"] == "Épicerie"

    dup = client.post("/categories", json={"name": "Épicerie"})
    assert dup.status_code == 409

    listing = client.get("/categories")
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_product_crud_put_vs_patch_and_archive(client: TestClient) -> None:
    cat1 = _create_sample_category(client, "Boissons")
    cat2 = _create_sample_category(client, "Snacks")

    prod = _create_sample_product(client, cat1["id"], sku="BOI-100", name="Jus Local", quantity=12)
    assert prod["is_low_stock"] is False

    # SKU unique
    dup = client.post(
        "/products",
        json={
            "category_id": cat1["id"],
            "sku": "BOI-100",
            "name": "Autre",
            "purchase_price": "100.00",
            "sale_price": "200.00",
        },
    )
    assert dup.status_code == 409

    # PATCH : modification partielle (un seul champ)
    patch_resp = client.patch(f"/products/{prod['id']}", json={"sale_price": "450.00"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["sale_price"] == "450.00"
    assert patch_resp.json()["name"] == "Jus Local"

    # PUT : remplacement complet (omettre un champ requis échoue en 422)
    invalid_put = client.put(f"/products/{prod['id']}", json={"name": "Partiel"})
    assert invalid_put.status_code == 422

    valid_put = client.put(
        f"/products/{prod['id']}",
        json={
            "category_id": cat2["id"],
            "sku": "SNK-100",
            "name": "Chips Banane",
            "purchase_price": "300.00",
            "sale_price": "500.00",
            "alert_threshold": 4,
            "is_active": True,
        },
    )
    assert valid_put.status_code == 200
    assert valid_put.json()["category_id"] == cat2["id"]
    assert valid_put.json()["sku"] == "SNK-100"

    # Archivage
    arch = client.post(f"/products/{prod['id']}/archive")
    assert arch.status_code == 200
    assert arch.json()["is_active"] is False


def test_stock_movements_atomic_and_validations(client: TestClient) -> None:
    cat = _create_sample_category(client, "Hygiène")
    prod = _create_sample_product(client, cat["id"], sku="HYG-01", quantity=10, alert_threshold=4)

    # Sortie valide
    out_ok = client.post(
        f"/products/{prod['id']}/movements",
        json={"type": "OUT", "quantity": 7, "note": "Vente comptoir"},
    )
    assert out_ok.status_code == 201
    assert out_ok.json()["current_stock"] == 3

    # Sortie supérieure au stock disponible -> refusée (400)
    out_fail = client.post(
        f"/products/{prod['id']}/movements",
        json={"type": "OUT", "quantity": 5, "note": "Vente excessive"},
    )
    assert out_fail.status_code == 400

    # Vérifier que le stock est resté à 3
    detail = client.get(f"/products/{prod['id']}").json()
    assert detail["quantity"] == 3
    assert detail["is_low_stock"] is True

    # Entrée valide
    in_ok = client.post(
        f"/products/{prod['id']}/movements",
        json={"type": "IN", "quantity": 5, "note": "Réapprovisionnement"},
    )
    assert in_ok.status_code == 201
    assert in_ok.json()["current_stock"] == 8

    # Historique des mouvements (1 initial + 1 OUT + 1 IN = 3)
    history = client.get(f"/products/{prod['id']}/movements").json()
    assert history["total"] == 3

    # Produit archivé : mouvement refusé
    client.patch(f"/products/{prod['id']}", json={"is_active": False})
    archived_move = client.post(
        f"/products/{prod['id']}/movements",
        json={"type": "IN", "quantity": 2},
    )
    assert archived_move.status_code == 400


def test_pagination_filters_search_and_dashboard(client: TestClient) -> None:
    cat = _create_sample_category(client, "Divers")
    _create_sample_product(client, cat["id"], sku="DIV-1", name="Cahier A4", quantity=0, alert_threshold=5)
    _create_sample_product(client, cat["id"], sku="DIV-2", name="Stylo Bleu", quantity=3, alert_threshold=5)
    _create_sample_product(client, cat["id"], sku="DIV-3", name="Gomme", quantity=20, alert_threshold=5)

    # Recherche
    res_search = client.get("/products", params={"search": "Stylo"}).json()
    assert res_search["total"] == 1
    assert res_search["items"][0]["sku"] == "DIV-2"

    # Filtre low_stock
    res_low = client.get("/products", params={"low_stock": True, "sort_by": "quantity", "sort_order": "asc"}).json()
    assert res_low["total"] == 2
    assert [p["sku"] for p in res_low["items"]] == ["DIV-1", "DIV-2"]

    # Dashboard
    summary = client.get("/dashboard/summary").json()
    assert summary["total_categories"] == 1
    assert summary["total_active_products"] == 3
    assert summary["out_of_stock_count"] == 1
    assert summary["low_stock_count"] == 2
    assert summary["total_units_in_stock"] == 23
