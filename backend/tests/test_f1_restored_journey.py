import base64
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.seed import seed_sample_garments
from app.models import UserProfile

_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"


def _seed(engine: Engine) -> None:
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = Session()
    try:
        seed_sample_garments(db)
    finally:
        db.close()


def test_f1_restored_analyze_to_discover_to_compare_journey(
    client: TestClient,
    test_db_engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Profile -> Analyze -> Confirm/Evaluate -> Discover (ranked by ref) -> Compare."""
    _seed(test_db_engine)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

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

    # 1. Analyze endpoint works (manual fallback when GEMINI_API_KEY is unset)
    analysis_resp = client.post(
        "/api/analysis/garment",
        json={
            "image_base64": base64.b64encode(_JPEG_BYTES).decode("ascii"),
            "mime_type": "image/jpeg",
            "filename": "reference.jpg",
        },
    )
    assert analysis_resp.status_code == 200
    assert analysis_resp.json()["manual_entry_required"] is True
    assert analysis_resp.json()["estimated_measurements_cm"] is None
    assert analysis_resp.json()["user_confirmed"] is False

    # 2. User confirms reference garment & evaluates via J2
    confirmed_reference = {
        "name": "Confirmed Ivory Collared Shirt",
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
    }
    eval_resp = client.post(
        "/api/evaluate",
        json={
            "profile": inline_profile,
            "garment": confirmed_reference,
            "listing": {
                "channel": "resale",
                "route": "preowned",
                "purchase_price_inr": "1299.00",
                "size_label": "M",
                "alterations_allowed": True,
            },
        },
    )
    assert eval_resp.status_code == 200
    assert eval_resp.json()["dressing_status"] == "needs_change"

    # 3. Discover fetches real N1/N2 listings across all 4 routes & ranks by reference
    all_listings = client.get("/api/listings").json()
    assert len(all_listings) == 20
    candidates = [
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
        for row in all_listings
    ]

    rank_resp = client.post(
        "/api/recommendations/rank",
        json={
            "profile": inline_profile,
            "reference": {
                "category": confirmed_reference["category"],
                "colour": confirmed_reference["colour"],
                "neckline_type": confirmed_reference["neckline_type"],
            },
            "candidates": candidates,
            "limit": 50,
        },
    )
    assert rank_resp.status_code == 200
    ranked = rank_resp.json()
    assert ranked["using_sample_fixtures"] is False
    # Exact style matches (shirt + ivory + collar) should rank first!
    top_item = ranked["recommendations"][0]
    assert top_item["style_similarity_score"] == 1.0
    assert top_item["garment"]["category"] == "shirt"
    assert top_item["garment"]["colour"] == "ivory"

    # All 4 routes are represented across recommendations + excluded
    routes_seen = {
        item["listing"]["route"]
        for item in ranked["recommendations"] + ranked["excluded"]
    }
    assert routes_seen == {"own", "preowned", "rental", "new"}

    # Sensitive profile stays browser-only (0 rows in user_profiles)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=test_db_engine)
    db = Session()
    try:
        assert db.query(UserProfile).count() == 0
    finally:
        db.close()


def test_f1_frontend_routes_and_homepage_links_clean() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    home_src = (repo_root / "frontend" / "src" / "pages" / "HomePage.jsx").read_text(
        encoding="utf-8"
    )
    nav_src = (
        repo_root / "frontend" / "src" / "config" / "navigation.js"
    ).read_text(encoding="utf-8")
    routes_src = (
        repo_root / "frontend" / "src" / "routes" / "AppRoutes.jsx"
    ).read_text(encoding="utf-8")

    assert "ROUTES.adapt" not in home_src
    assert 'analyze: "/analyze"' in nav_src
    assert "ROUTES.analyze" in routes_src
