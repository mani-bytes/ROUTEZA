import io
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.services.ocr_service import signboard_ocr_service
from app.services.translation_service import translation_service
from app.services.destination_matcher import destination_matcher


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def create_test_image(format="JPEG", width=200, height=80, color=(30, 80, 150)):
    """Generate in-memory test image bytes."""
    img = Image.new("RGB", (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


# ==============================================================================
# OCR & IMAGE VALIDATION TESTS
# ==============================================================================

def test_image_validation_valid_jpeg():
    """Verify valid JPEG passes image validation."""
    img_bytes = create_test_image(format="JPEG")
    valid, err, img = signboard_ocr_service.validate_image_bytes(img_bytes, "image/jpeg")
    assert valid is True
    assert err is None
    assert img is not None


def test_image_validation_valid_png():
    """Verify valid PNG passes image validation."""
    img_bytes = create_test_image(format="PNG")
    valid, err, img = signboard_ocr_service.validate_image_bytes(img_bytes, "image/png")
    assert valid is True
    assert err is None
    assert img is not None


def test_image_validation_empty_bytes():
    """Verify empty image bytes are rejected with informative error."""
    valid, err, _ = signboard_ocr_service.validate_image_bytes(b"", "image/jpeg")
    assert valid is False
    assert "empty" in err.lower()


def test_image_validation_unsupported_mime():
    """Verify unsupported image format is rejected."""
    img_bytes = create_test_image(format="JPEG")
    valid, err, _ = signboard_ocr_service.validate_image_bytes(img_bytes, "application/pdf")
    assert valid is False
    assert "unsupported" in err.lower()


def test_ocr_endpoint_valid_image(client):
    """Test POST /ocr/signboard accepts image upload and returns valid response structure."""
    img_bytes = create_test_image(format="JPEG")
    files = {"file": ("test_board.jpg", img_bytes, "image/jpeg")}
    response = client.post("/ocr/signboard", files=files)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "raw_text" in data
    assert "confidence_score" in data
    assert "clarity" in data
    assert data["requires_user_correction"] is True or data["confidence_score"] >= 0.85


# ==============================================================================
# TRANSLATION & LANGUAGE TESTS
# ==============================================================================

def test_languages_endpoint(client):
    """Verify GET /languages returns all supported Indian languages."""
    response = client.get("/languages")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 5
    codes = [l["code"] for l in data["languages"]]
    assert "en" in codes  # English
    assert "ml" in codes  # Malayalam
    assert "te" in codes  # Telugu
    assert "kn" in codes  # Kannada
    assert "hi" in codes  # Hindi


def test_tamil_translation_multilingual_dictionary():
    """Verify dictionary translation produces correct regional outputs."""
    # Test Madurai in English, Malayalam, Telugu, Kannada, Hindi
    res_en = translation_service.translate_signboard("மதுரை", target_lang="en")
    assert res_en["success"] is True
    assert "Madurai" in res_en["translated_text"]

    res_ml = translation_service.translate_signboard("மதுரை", target_lang="ml")
    assert res_ml["success"] is True
    assert "മധുര" in res_ml["translated_text"]

    res_te = translation_service.translate_signboard("மதுரை", target_lang="te")
    assert res_te["success"] is True
    assert "మధురై" in res_te["translated_text"]

    res_hi = translation_service.translate_signboard("மதுரை", target_lang="hi")
    assert res_hi["success"] is True
    assert "मदुरै" in res_hi["translated_text"]


def test_route_number_preservation_in_translation():
    """Verify route numbers like '77B' and '4A' are strictly preserved in translation."""
    res = translation_service.translate_signboard("77B மதுரை", target_lang="en", route_numbers=["77B"])
    assert res["success"] is True
    assert "77B" in res["translated_text"] or "77B" in res["route_numbers"]

    res_ml = translation_service.translate_signboard("4A மேலூர்", target_lang="ml", route_numbers=["4A"])
    assert res_ml["success"] is True
    assert "4A" in res_ml["translated_text"] or "4A" in res_ml["route_numbers"]


def test_translate_endpoint_api(client):
    """Test POST /translate/signboard HTTP endpoint."""
    payload = {
        "tamil_text": "உசிலம்பட்டி",
        "target_language": "ml",
        "route_numbers": ["12"]
    }
    response = client.post("/translate/signboard", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["target_lang"] == "ml"
    assert "original_text" in data
    assert "translated_text" in data


# ==============================================================================
# DESTINATION MATCHING & JOURNEY CORRELATION TESTS
# ==============================================================================

def test_destination_matcher_exact_tamil():
    """Verify exact Tamil script matches to Madurai Census location."""
    res = destination_matcher.match_signboard_to_network(tamil_text="மதுரை")
    assert res["success"] is True
    assert res["primary_match"] is not None
    assert res["primary_match"]["location_name"] == "Madurai"
    assert res["primary_match"]["confidence"] >= 0.90


def test_destination_matcher_confirmed_match_with_planned_route():
    """Verify destination comparison when signboard matches traveler's planned destination."""
    res = destination_matcher.match_signboard_to_network(
        tamil_text="மதுரை",
        translated_destination="Madurai",
        planned_destination="Madurai (M Corp.)",
        planned_route_path=["Usilampatti", "Madurai"]
    )
    comp = res["comparison_with_planned_journey"]
    assert comp["has_planned_journey"] is True
    assert comp["status"] == "MATCH_CONFIRMED"
    assert comp["is_match"] is True
    assert comp["alert_level"] == "success"


def test_destination_matcher_mismatch_warning():
    """Verify clear warning when signboard destination does NOT match traveler's destination."""
    res = destination_matcher.match_signboard_to_network(
        tamil_text="தேனி",
        translated_destination="Theni",
        planned_destination="Usilampatti",
        planned_route_path=["Vadipatti", "Usilampatti"]
    )
    comp = res["comparison_with_planned_journey"]
    assert comp["has_planned_journey"] is True
    assert comp["status"] == "DESTINATION_MISMATCH"
    assert comp["is_match"] is False
    assert comp["alert_level"] == "warning"
    assert "different" in comp["message"].lower()


def test_destination_matcher_via_intermediate_stop():
    """Verify detection when signboard matches an intermediate transfer stop."""
    res = destination_matcher.match_signboard_to_network(
        tamil_text="வாடிப்பட்டி",
        translated_destination="Vadipatti",
        planned_destination="Usilampatti",
        planned_route_path=["Madurai", "Vadipatti", "Usilampatti"]
    )
    comp = res["comparison_with_planned_journey"]
    assert comp["has_planned_journey"] is True
    assert comp["status"] == "MATCH_CORRIDOR_VIA"
    assert comp["is_match"] is True
    assert comp["alert_level"] == "info"


def test_safety_disclaimer_present():
    """Verify mandatory safety warning is always present."""
    res = destination_matcher.match_signboard_to_network(tamil_text="மதுரை")
    assert "safety_warning" in res
    assert "Never board a bus" in res["safety_warning"]


def test_signboard_samples_endpoint(client):
    """Test GET /signboard/samples returns curated test cases."""
    response = client.get("/signboard/samples")
    assert response.status_code == 200
    data = response.json()
    assert len(data["samples"]) >= 5
    sample_ids = [s["sample_id"] for s in data["samples"]]
    assert "SAMPLE-01" in sample_ids
