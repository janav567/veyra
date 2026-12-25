from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.seed import seed_sample_garments


def _seed(engine: Engine) -> None:
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()
    try:
        seed_sample_garments(db)
    finally:
        db.close()


def test_user_own_garment_ranks_alongside_sample_listings(
    client: TestClient,
    test_db_engine: Engine,
) -> None:
    _seed(test_db_engine)
    listings = client.get("/api/listings").json()
    assert len(listings) == 20

    candidates = [
        {
            "id": "user-own-garment",
            "garment": {
                "name": "My Owned Ivory Cotton Shirt",
                "category": "shirt",
                "colour": "ivory",
                "measurements_cm": {
                    "M": {"chest_cm": 106.0, "waist_cm": 92.0, "shoulder_cm": 44.0}
                },
                "stretch": "none",
                "closure_type": "buttons",
                "closure_position": "front",
                "opening_type": "full_front",
                "neckline_type": "collar",
                "user_confirmed": True,
            },
            "listing": {
                "channel": "resale",
                "route": "own",
                "alterations_allowed": True,
                "is_sample": False,
                "purchase_price_inr": "0.00",
                "size_label": "M",
            },
        }
    ] + [
        {
            "id": row["id"],
            "garment": {
                "name": row["garment"]["name"],
                "category": row["garment"]["category"],
                "colour": row["garment"]["colour"],
                "measurements_cm": row["garment"]["measurements_cm"],
                "stretch": row["garment"]["stretch"],
                "closure_type": row["garment"]["closure_type"],
                "closure_position": row["garment"]["closure_position"],
                "opening_type": row["garment"]["opening_type"],
                "neckline_type": row["garment"]["neckline_type"],
            },
            "listing": {
                "channel": row["channel"],
                "route": row["route"],
                "alterations_allowed": row["alterations_allowed"],
                "is_sample": row["is_sample"],
                "purchase_price_inr": row["purchase_price_inr"],
                "rental_price_inr": row["rental_price_inr"],
                "rental_duration_days": row["rental_duration_days"],
                "security_deposit_inr": row["security_deposit_inr"],
                "size_label": row["size_label"],
            },
        }
        for row in listings
    ]

    resp = client.post(
        "/api/recommendations/rank",
        json={
            "profile": {
                "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
                "budget_max_inr": "2500.00",
                "rental_budget_max_inr": "900.00",
                "one_handed_dressing": True,
                "limited_grip": True,
                "limited_overhead_reach": False,
                "implanted_device": "unknown",
            },
            "reference": {
                "category": "shirt",
                "colour": "ivory",
                "neckline_type": "collar",
            },
            "candidates": candidates,
            "limit": 50,
        },
    )
    assert resp.status_code == 200
    ranked = resp.json()
    recs = ranked["recommendations"]
    own_item = next(item for item in recs if item["id"] == "user-own-garment")

    assert own_item["listing"]["is_sample"] is False
    assert own_item["listing"]["route"] == "own"
    assert own_item["style_similarity_score"] == 1.0
    assert own_item["evaluation"]["dressing_status"] == "needs_change"
    assert len(own_item["evaluation"]["suggested_alterations"]) == 1
    assert own_item["total_cost_inr"] == "400.00"
    # Cheapest exact style match (INR 400 alteration on owned INR 0 shirt) ranks #1
    assert recs[0]["id"] == "user-own-garment"
