from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.seed import seed_sample_garments
from app.features.marketplace import list_listings
from app.models.enums import GarmentCategory, ListingRoute


def _seed_test_db(engine: Engine) -> None:
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()
    try:
        seed_sample_garments(db)
    finally:
        db.close()


def test_listings_empty_db_returns_empty_list(client: TestClient) -> None:
    resp = client.get("/api/listings")
    assert resp.status_code == 200
    assert resp.json() == []


def test_listings_filters_and_service_function(
    client: TestClient,
    test_db_engine: Engine,
) -> None:
    _seed_test_db(test_db_engine)

    # Unfiltered returns all 20 seeded listings with garment data & images
    all_resp = client.get("/api/listings")
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert len(all_data) == 20
    assert all("garment" in item and item["garment"]["images"] for item in all_data)

    # Filter by route
    for route, expected_count in (
        ("own", 5),
        ("preowned", 5),
        ("rental", 5),
        ("new", 5),
    ):
        r = client.get("/api/listings", params={"route": route})
        assert r.status_code == 200
        rows = r.json()
        assert len(rows) == expected_count
        assert all(item["route"] == route for item in rows)

    # Filter by category
    shirts = client.get("/api/listings", params={"category": "shirt"}).json()
    kurtas = client.get("/api/listings", params={"category": "ethnic_wear"}).json()
    jackets = client.get("/api/listings", params={"category": "jacket"}).json()
    assert len(shirts) == 7
    assert len(kurtas) == 7
    assert len(jackets) == 6

    # Filter by max_price_inr (applies to purchase_price_inr or rental_price_inr)
    under_900 = client.get("/api/listings", params={"max_price_inr": "900"}).json()
    assert len(under_900) > 0
    for item in under_900:
        effective = (
            Decimal(item["rental_price_inr"])
            if item["channel"] == "rental"
            else Decimal(item["purchase_price_inr"])
        )
        assert effective <= Decimal("900.00")

    # Combined filter
    rental_kurtas = client.get(
        "/api/listings",
        params={"route": "rental", "category": "ethnic_wear", "max_price_inr": "760"},
    ).json()
    assert len(rental_kurtas) == 1
    assert rental_kurtas[0]["garment"]["category"] == "ethnic_wear"
    assert rental_kurtas[0]["alterations_allowed"] is False
    assert rental_kurtas[0]["security_deposit_inr"] == "600.00"

    # Empty result when no rows match filter
    empty = client.get(
        "/api/listings",
        params={"route": "new", "max_price_inr": "1"},
    )
    assert empty.status_code == 200
    assert empty.json() == []

    # Direct service call for recommendation engine
    Session = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    db = Session()
    try:
        svc_rows = list_listings(
            db,
            route=ListingRoute.PREOWNED,
            category=GarmentCategory.SHIRT,
            max_price_inr=Decimal("1500.00"),
        )
        assert len(svc_rows) == 2
        assert all(row.garment.category == GarmentCategory.SHIRT for row in svc_rows)
    finally:
        db.close()


def test_get_listing_by_id_and_invalid_ids(
    client: TestClient,
    test_db_engine: Engine,
) -> None:
    _seed_test_db(test_db_engine)

    ok = client.get("/api/listings/seed-listing-03")
    assert ok.status_code == 200
    data = ok.json()
    assert data["id"] == "seed-listing-03"
    assert data["route"] == "rental"
    assert data["alterations_allowed"] is False
    assert data["security_deposit_inr"] == "500.00"
    assert data["garment"]["name"] == "Sage Linen Front-Open Rental Shirt"
    assert data["garment"]["images"] == ["sample-images/shirt-placeholder.svg"]

    # Non-existent ID -> 404
    missing = client.get("/api/listings/does-not-exist")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "listing_not_found"

    # Invalid ID characters -> 400
    bad_id = client.get("/api/listings/bad$id!")
    assert bad_id.status_code == 400
    assert bad_id.json()["error"]["code"] == "invalid_listing_id"

    # Invalid query params -> 422
    bad_query = client.get("/api/listings", params={"route": "not_a_route"})
    assert bad_query.status_code == 422
    assert bad_query.json()["error"]["code"] == "validation_error"

    neg_price = client.get("/api/listings", params={"max_price_inr": "-10"})
    assert neg_price.status_code == 422
    assert neg_price.json()["error"]["code"] == "validation_error"


def test_sample_image_serving_and_validation(client: TestClient) -> None:
    for name in (
        "shirt-placeholder.svg",
        "kurta-placeholder.svg",
        "jacket-placeholder.svg",
    ):
        resp = client.get(f"/api/sample-images/{name}")
        assert resp.status_code == 200
        assert "image/svg+xml" in resp.headers["content-type"]
        assert "<svg" in resp.text

    # Non-existent image -> 404
    assert client.get("/api/sample-images/missing.png").status_code == 404

    # Unsupported extension (README.md) -> 400
    bad_ext = client.get("/api/sample-images/README.md")
    assert bad_ext.status_code == 400
    assert bad_ext.json()["error"]["code"] == "unsupported_image_type"
