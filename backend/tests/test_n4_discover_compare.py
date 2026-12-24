from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.seed import seed_sample_garments
from app.models import UserProfile


def _seed(engine: Engine) -> None:
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()
    try:
        seed_sample_garments(db)
    finally:
        db.close()


def test_discover_listings_evaluate_and_pass_3_ids_to_compare(
    client: TestClient,
    test_db_engine: Engine,
) -> None:
    _seed(test_db_engine)

    # 1. Fetch real seeded listings from N2 endpoint
    listings_resp = client.get("/api/listings")
    assert listings_resp.status_code == 200
    listings = listings_resp.json()
    assert len(listings) == 20

    # Browser-only profile (matching localStorage contract)
    inline_profile = {
        "measurements_cm": {"chest_cm": 96.0, "waist_cm": 82.0, "shoulder_cm": 42.0},
        "currency": "INR",
        "budget_max_inr": "2500.00",
        "rental_budget_max_inr": "900.00",
        "one_handed_dressing": True,
        "limited_grip": True,
        "limited_overhead_reach": False,
        "implanted_device": "unknown",
    }

    # 2. Evaluate real listings via existing J2 service (/api/evaluate)
    eligible_ids: list[str] = []
    for row in listings[:6]:
        g = row["garment"]
        eval_resp = client.post(
            "/api/evaluate",
            json={
                "profile": inline_profile,
                "garment": {
                    "name": g["name"],
                    "category": g["category"],
                    "colour": g["colour"],
                    "measurements_cm": g["measurements_cm"],
                    "stretch": g["stretch"],
                    "fit_type": g["fit_type"],
                    "closure_type": g["closure_type"],
                    "closure_position": g["closure_position"],
                    "opening_type": g["opening_type"],
                    "neckline_type": g["neckline_type"],
                    "user_confirmed": g["user_confirmed"],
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
            },
        )
        assert eval_resp.status_code == 200
        ev = eval_resp.json()
        if (
            ev["size_status"] != "tight"
            and ev["dressing_status"] != "blocked"
            and ev["budget_status"] != "over"
            and len(eligible_ids) < 3
        ):
            eligible_ids.append(row["id"])

    assert len(eligible_ids) == 3

    # 3. Compare loads those 3 selected IDs via /api/listings/{id} and ranks them
    candidates = []
    for lid in eligible_ids:
        detail_resp = client.get(f"/api/listings/{lid}")
        assert detail_resp.status_code == 200
        row = detail_resp.json()
        g = row["garment"]
        candidates.append(
            {
                "id": row["id"],
                "garment": {
                    "name": g["name"],
                    "category": g["category"],
                    "colour": g["colour"],
                    "measurements_cm": g["measurements_cm"],
                    "stretch": g["stretch"],
                    "closure_type": g["closure_type"],
                    "closure_position": g["closure_position"],
                    "opening_type": g["opening_type"],
                    "neckline_type": g["neckline_type"],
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
        )

    rank_resp = client.post(
        "/api/recommendations/rank",
        json={
            "profile": inline_profile,
            "reference": {"category": "shirt", "colour": "ivory", "neckline_type": "collar"},
            "candidates": candidates,
        },
    )
    assert rank_resp.status_code == 200
    ranked = rank_resp.json()
    assert ranked["using_sample_fixtures"] is False
    assert {item["id"] for item in ranked["recommendations"]} == set(eligible_ids)

    # Verify browser-only profile was NEVER written to SQLite user_profiles table
    Session = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    db = Session()
    try:
        assert db.query(UserProfile).count() == 0
    finally:
        db.close()
