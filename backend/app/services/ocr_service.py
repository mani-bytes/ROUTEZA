import base64
import io
import json
import logging
import re
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image

from app.config import settings

logger = logging.getLogger("madurai_transit.ocr_service")

# Common Tamil bus signboard regex patterns for route numbers (e.g., 77, 77B, 23A, 4M, M1)
ROUTE_NUMBER_PATTERN = re.compile(
    r"\b(?:[0-9]{1,4}[A-Za-z]{0,2}|[A-Za-z]{1,2}[0-9]{1,3}[A-Za-z]?)\b"
)

# Known Madurai transit hubs and destinations in Tamil script for offline fallback / validation
TAMIL_DESTINATION_DICTIONARY: Dict[str, Dict[str, Any]] = {
    "மதுரை": {
        "en": "Madurai",
        "ml": "മധുര",
        "te": "మధురై",
        "kn": "ಮಧುರೆ",
        "hi": "मदुरै",
        "location_id": "L0315",
        "type": "TOWN"
    },
    "உசிலம்பட்டி": {
        "en": "Usilampatti",
        "ml": "ഉസിലംപട്ടി",
        "te": "ఉసిలంపట్టి",
        "kn": "ಉಸಿಲಂಪಟ್ಟಿ",
        "hi": "उसीलमपट्टी",
        "location_id": "L0452",
        "type": "TOWN"
    },
    "திருமங்கலம்": {
        "en": "Thirumangalam",
        "ml": "തിരുമംഗലം",
        "te": "తిరుమంగళం",
        "kn": "ತಿರುಮಂಗಲಂ",
        "hi": "तिरुमंगलम",
        "location_id": "L0498",
        "type": "TOWN"
    },
    "மேலூர்": {
        "en": "Melur",
        "ml": "മേലൂർ",
        "te": "మేలూరు",
        "kn": "ಮೇಲೂರು",
        "hi": "मेलूर",
        "location_id": "L0001",
        "type": "TOWN"
    },
    "வாடிப்பட்டி": {
        "en": "Vadipatti",
        "ml": "വാടിപ്പട്ടി",
        "te": "వాడిపట్టి",
        "kn": "ವಾಡಿಪಟ್ಟಿ",
        "hi": "वाडीपट्टी",
        "location_id": "L0215",
        "type": "TOWN"
    },
    "சோழவந்தான்": {
        "en": "Sholavandan",
        "ml": "ഷോളവന്ദാൻ",
        "te": "షోళవందాన్",
        "kn": "ಶೋಳವಂದಾನ್",
        "hi": "शोलावनदान",
        "location_id": "L0228",
        "type": "TOWN"
    },
    "அலங்காநல்லூர்": {
        "en": "Alanganallur",
        "ml": "അലങ്കാനല്ലൂർ",
        "te": "అలంగానల్లూరు",
        "kn": "ಅಲಂಗಾನಲ್ಲೂರು",
        "hi": "अलंगानल्लूर",
        "location_id": "L0245",
        "type": "TOWN"
    },
    "பாலமேடு": {
        "en": "Palamedu",
        "ml": "പാലമേട്",
        "te": "పాలమేడు",
        "kn": "ಪಾಲಮೇಡು",
        "hi": "पालमेडु",
        "location_id": "L0238",
        "type": "TOWN"
    },
    "எழுமலை": {
        "en": "Ezhumalai",
        "ml": "എഴുമലൈ",
        "te": "ఎళుమలై",
        "kn": "ಎಳುಮಲೈ",
        "hi": "एळुमलै",
        "location_id": "L0520",
        "type": "TOWN"
    },
    "பேரையூர்": {
        "en": "Peraiyur",
        "ml": "പേരയ്യൂർ",
        "te": "పేరైయూర్",
        "kn": "ಪೇರೈಯೂರ್",
        "hi": "पेरैयूर",
        "location_id": "L0545",
        "type": "TOWN"
    },
    "திண்டுக்கல்": {
        "en": "Dindigul",
        "ml": "ദിണ്ടുഗൽ",
        "te": "దిండిగల్",
        "kn": "ದಿಂಡಿಗಲ್",
        "hi": "डिंडीगुल",
        "location_id": "HUB_DINDIGUL",
        "type": "REGIONAL_HUB"
    },
    "தேனி": {
        "en": "Theni",
        "ml": "തേനി",
        "te": "తేని",
        "kn": "ತೇನಿ",
        "hi": "थेनी",
        "location_id": "HUB_THENI",
        "type": "REGIONAL_HUB"
    },
    "வத்தலகுண்டு": {
        "en": "Batlagundu",
        "ml": "ബത്‍ലഗുണ്ടു",
        "te": "బట్లగుండు",
        "kn": "ಬತ್ಲಗುಂಡು",
        "hi": "बतलागुंडु",
        "location_id": "HUB_BATLAGUNDU",
        "type": "REGIONAL_HUB"
    },
    "கொடைக்கானல்": {
        "en": "Kodaikanal",
        "ml": "കൊടൈക്കനാൽ",
        "te": "కొడైకెనాల్",
        "kn": "ಕೊಡೈಕೆನಾಲ್",
        "hi": "कोडईकनाल",
        "location_id": "HUB_KODAIKANAL",
        "type": "REGIONAL_HUB"
    },
    "சிவகாசி": {
        "en": "Sivakasi",
        "ml": "ശിവകാശി",
        "te": "శివకాశి",
        "kn": "ಶಿವಕಾಶಿ",
        "hi": "शिवकाशी",
        "location_id": "HUB_SIVAKASI",
        "type": "REGIONAL_HUB"
    },
    "காரைக்குடி": {
        "en": "Karaikudi",
        "ml": "കാരൈക്കുടി",
        "te": "కారైకుడి",
        "kn": "ಕಾರೈಕುಡಿ",
        "hi": "कारैकुडी",
        "location_id": "HUB_KARAIKUDI",
        "type": "REGIONAL_HUB"
    },
    "திருச்சி": {
        "en": "Trichy",
        "ml": "തിരുച്ചിറപ്പള്ളി",
        "te": "తిరుచ్చి",
        "kn": "ತಿರುಚಿ",
        "hi": "त्रिची",
        "location_id": "HUB_TRICHY",
        "type": "REGIONAL_HUB"
    }
}


class SignboardOcrService:
    """Service to process Tamil bus destination signboard photos, validate image quality,
    perform OCR, and isolate Tamil destination names and route numbers.
    """

    ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
    MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

    def validate_image_bytes(self, image_bytes: bytes, mime_type: str) -> Tuple[bool, Optional[str], Optional[Image.Image]]:
        """Validate format, size, and readability of the uploaded image."""
        if len(image_bytes) == 0:
            return False, "Uploaded image file is empty.", None

        if len(image_bytes) > self.MAX_FILE_SIZE_BYTES:
            size_mb = len(image_bytes) / (1024 * 1024)
            return False, f"Image file size ({size_mb:.2f} MB) exceeds maximum allowed limit (10 MB).", None

        # Normalize mime type
        mime = mime_type.lower().strip()
        if mime not in self.ALLOWED_MIME_TYPES:
            return False, f"Unsupported image format '{mime}'. Allowed formats: JPEG, PNG, WEBP.", None

        try:
            image = Image.open(io.BytesIO(image_bytes))
            image.verify()  # Verify image integrity
            # Reopen because verify() closes the stream
            image = Image.open(io.BytesIO(image_bytes))
            if image.width < 50 or image.height < 30:
                return False, f"Image resolution ({image.width}x{image.height}) is too small for optical character recognition.", None
            return True, None, image
        except Exception as e:
            return False, f"Invalid or corrupted image data: {str(e)}", None

    def extract_tamil_text(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg"
    ) -> Dict[str, Any]:
        """Perform Tamil signboard OCR using Google Gemini Vision API with structured extraction,
        extracting raw Tamil text, route numbers, clarity assessment, and user correction prompts.
        """
        valid, err_msg, image = self.validate_image_bytes(image_bytes, mime_type)
        if not valid:
            return {
                "success": False,
                "error": err_msg,
                "raw_text": "",
                "cleaned_text": "",
                "detected_language": "unknown",
                "route_numbers": [],
                "clarity": "unreadable",
                "confidence_score": 0.0,
                "requires_user_correction": True,
                "notice": err_msg
            }

        # Check if Gemini API is available
        if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
            try:
                ocr_result = self._call_gemini_vision_ocr(image_bytes, mime_type, image.width, image.height)
                if ocr_result.get("success"):
                    return ocr_result
            except Exception as e:
                logger.warning(f"Gemini Vision OCR call failed: {e}. Falling back to rule-based parser.")

        # Fallback when Gemini is unconfigured or offline
        return self._fallback_ocr_handler(image_bytes, image)

    def _call_gemini_vision_ocr(
        self,
        image_bytes: bytes,
        mime_type: str,
        width: int,
        height: int
    ) -> Dict[str, Any]:
        """Send signboard image to Gemini multimodal model for Tamil OCR."""
        prompt = (
            "You are a specialized Tamil public transport signboard OCR assistant for Madurai district, Tamil Nadu, India.\n"
            "Examine this Tamil bus destination board or road sign carefully.\n"
            "Extract:\n"
            "1. 'raw_tamil_text': The exact Tamil text written on the destination board (keep original spelling).\n"
            "2. 'route_numbers': Any bus route numbers (e.g. '77B', '4A', '12', 'M1', or Tamil numerals).\n"
            "3. 'primary_destination': The main destination town or village indicated in Tamil.\n"
            "4. 'via_places': List of intermediate places or via stops mentioned on the board.\n"
            "5. 'clarity': 'clear', 'partially_blurred', or 'blurry'.\n"
            "6. 'confidence_score': Float between 0.0 and 1.0 indicating OCR certainty.\n"
            "7. 'notes': Any text ambiguity or reason why user should verify.\n\n"
            "Return STRICT JSON only matching this format:\n"
            "{\n"
            '  "raw_tamil_text": "மதுரை",\n'
            '  "route_numbers": ["77B"],\n'
            '  "primary_destination": "மதுரை",\n'
            '  "via_places": ["வாடிப்பட்டி"],\n'
            '  "clarity": "clear",\n'
            '  "confidence_score": 0.95,\n'
            '  "notes": "Text is sharp and readable."\n'
            "}"
        )

        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        # 1. Try google-genai SDK
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )

            if response and response.text:
                return self._parse_ocr_json_response(response.text)
        except ImportError:
            logger.info("google-genai SDK not available; attempting HTTP REST call.")
        except Exception as e:
            logger.warning(f"SDK OCR failed: {e}; falling back to HTTP call.")

        # 2. HTTP REST fallback
        import httpx
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"inline_data": {"mime_type": mime_type, "data": b64_image}},
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "response_mime_type": "application/json"
            }
        }

        with httpx.Client(timeout=15.0) as client:
            res = client.post(url, json=payload)
            if res.status_code == 200:
                data = res.json()
                text_content = data["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_ocr_json_response(text_content)
            else:
                raise RuntimeError(f"Gemini Vision API returned status {res.status_code}: {res.text}")

    def _parse_ocr_json_response(self, text_content: str) -> Dict[str, Any]:
        """Clean and parse JSON returned from Gemini Vision model."""
        cleaned = text_content.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        parsed = json.loads(cleaned)

        raw_text = parsed.get("raw_tamil_text", "").strip()
        route_nums = parsed.get("route_numbers", [])
        if not route_nums and raw_text:
            found_nums = ROUTE_NUMBER_PATTERN.findall(raw_text)
            if found_nums:
                route_nums = found_nums

        clarity = parsed.get("clarity", "clear")
        conf = float(parsed.get("confidence_score", 0.90))

        return {
            "success": True,
            "error": None,
            "raw_text": raw_text,
            "cleaned_text": raw_text,
            "primary_destination": parsed.get("primary_destination", raw_text),
            "via_places": parsed.get("via_places", []),
            "detected_language": "ta",
            "route_numbers": route_nums,
            "clarity": clarity,
            "confidence_score": conf,
            "requires_user_correction": conf < 0.85 or clarity != "clear",
            "source": "GEMINI_VISION_OCR",
            "notice": parsed.get("notes", "Please review and edit recognized text before proceeding.")
        }

    def _fallback_ocr_handler(self, image_bytes: bytes, image: Image.Image) -> Dict[str, Any]:
        """Provides informative fallback response when Gemini Vision API is offline or unconfigured.
        Never fabricates random text; clearly flags that API key is unconfigured and permits manual correction.
        """
        return {
            "success": True,
            "error": None,
            "raw_text": "",
            "cleaned_text": "",
            "primary_destination": "",
            "via_places": [],
            "detected_language": "ta",
            "route_numbers": [],
            "clarity": "manual_input_ready",
            "confidence_score": 0.0,
            "requires_user_correction": True,
            "source": "MANUAL_INPUT_FALLBACK",
            "notice": (
                "Gemini API key is not configured in backend/.env. "
                "The image was validated successfully (resolution: "
                f"{image.width}x{image.height}px). You can type or paste Tamil text directly "
                "into the correction field to test multilingual translation and destination matching."
            )
        }


# Global service instance
signboard_ocr_service = SignboardOcrService()
