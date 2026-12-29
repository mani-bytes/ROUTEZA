import json
import logging
import re
from typing import Dict, Any, List, Optional

from app.config import settings
from app.services.ocr_service import TAMIL_DESTINATION_DICTIONARY, ROUTE_NUMBER_PATTERN

logger = logging.getLogger("madurai_transit.translation_service")

# Supported translation target languages
SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {"code": "en", "name": "English", "native_name": "English"},
    "ml": {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം"},
    "te": {"code": "te", "name": "Telugu", "native_name": "తెలుగు"},
    "kn": {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ"},
    "hi": {"code": "hi", "name": "Hindi", "native_name": "हिन्दी"},
    "ta": {"code": "ta", "name": "Tamil", "native_name": "தமிழ்"}
}

# Regional transit glossary for offline fallback translation
TRANSIT_GLOSSARY: Dict[str, Dict[str, str]] = {
    "பேருந்து": {"en": "Bus", "ml": "ബസ്സ്", "te": "బస్సు", "kn": "ಬಸ್", "hi": "बस"},
    "பேருந்து நிலையம்": {"en": "Bus Stand / Terminal", "ml": "ബസ് സ്റ്റാൻഡ്", "te": "బస్ స్టాండ్", "kn": "ಬಸ್ ನಿಲ್ದಾಣ", "hi": "बस स्टैंड"},
    "நிலைய": {"en": "Station", "ml": "സ്റ്റേഷൻ", "te": "స్టేషన్", "kn": "ನಿಲ್ದಾಣ", "hi": "स्टेशन"},
    "வழியாக": {"en": "Via", "ml": "വഴി", "te": "ద్వారా", "kn": "ಮೂಲಕ", "hi": "वाया"},
    "வழி": {"en": "Via", "ml": "വഴി", "te": "ద్వారా", "kn": "ಮೂಲಕ", "hi": "वाया"},
    "விரைவு": {"en": "Express", "ml": "എക്സ്പ്രസ്സ്", "te": "ఎక్స్‌ప్రెస్", "kn": "ಎಕ್ಸ್‌ಪ್ರೆಸ್", "hi": "एक्सप्रेस"},
    "நகர": {"en": "City", "ml": "നഗര", "te": "నగర", "kn": "ನಗರ", "hi": "नगर"},
    "நகரப் பேருந்து": {"en": "City Bus", "ml": "സിറ്റി ബസ്സ്", "te": "సిటీ బస్సు", "kn": "ಸಿಟಿ ಬಸ್", "hi": "सिटी बस"},
    "புறநகர்": {"en": "Suburban", "ml": "സബർബൻ", "te": "సబర్బన్", "kn": "ಉಪನಗರ", "hi": "उपनगरीय"},
    "அரசு": {"en": "Govt / TNSTC", "ml": "സർക്കാർ", "te": "ప్రభుత్వ", "kn": "ಸರ್ಕಾರ", "hi": "सरकारी"}
}


class TranslationService:
    """Service to translate extracted Tamil signboard text into Indian languages
    while strictly preserving route numbers, numerals, and transit designations.
    """

    def get_supported_languages(self) -> List[Dict[str, str]]:
        """Return list of supported target languages."""
        return list(SUPPORTED_LANGUAGES.values())

    def translate_signboard(
        self,
        tamil_text: str,
        target_lang: str = "en",
        route_numbers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Translate Tamil destination board text to target language.
        
        Preserves bus route numbers, intermediate via stops, and proper destination names.
        """
        clean_text = tamil_text.strip()
        if not clean_text:
            return {
                "success": False,
                "error": "Input Tamil text is empty.",
                "original_text": "",
                "translated_text": "",
                "target_lang": target_lang,
                "target_lang_name": SUPPORTED_LANGUAGES.get(target_lang, {}).get("name", target_lang),
                "route_numbers": route_numbers or [],
                "source": "VALIDATION_ERROR"
            }

        lang_code = target_lang.lower().strip()
        if lang_code not in SUPPORTED_LANGUAGES:
            supported_str = ", ".join([f"{k} ({v['name']})" for k, v in SUPPORTED_LANGUAGES.items()])
            return {
                "success": False,
                "error": f"Unsupported target language '{target_lang}'. Supported: {supported_str}",
                "original_text": clean_text,
                "translated_text": "",
                "target_lang": target_lang,
                "target_lang_name": target_lang,
                "route_numbers": route_numbers or [],
                "source": "VALIDATION_ERROR"
            }

        # If target language is Tamil itself, return clean text
        if lang_code == "ta":
            return {
                "success": True,
                "error": None,
                "original_text": clean_text,
                "translated_text": clean_text,
                "target_lang": "ta",
                "target_lang_name": "Tamil",
                "route_numbers": route_numbers or [],
                "source": "IDENTITY_TAMIL",
                "explanation": "Original Tamil text preserved."
            }

        # Extract route numbers if not supplied
        inferred_route_nums = list(route_numbers) if route_numbers else []
        if not inferred_route_nums:
            inferred_route_nums = ROUTE_NUMBER_PATTERN.findall(clean_text)

        # 1. Attempt Gemini Neural Translation if configured
        if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
            try:
                gemini_trans = self._call_gemini_translation(clean_text, lang_code, inferred_route_nums)
                if gemini_trans.get("success"):
                    return gemini_trans
            except Exception as e:
                logger.warning(f"Gemini translation failed: {e}. Falling back to dictionary translator.")

        # 2. Deterministic Glossary & Regional Dictionary Fallback
        return self._dictionary_fallback_translation(clean_text, lang_code, inferred_route_nums)

    def _call_gemini_translation(
        self,
        tamil_text: str,
        target_lang: str,
        route_numbers: List[str]
    ) -> Dict[str, Any]:
        """Translate text using Gemini with strict preservation of route numbers."""
        lang_info = SUPPORTED_LANGUAGES[target_lang]
        prompt = (
            f"You are a specialized translator for public transit bus destination boards in Tamil Nadu, India.\n"
            f"Translate the following Tamil bus destination signboard text into {lang_info['name']} ({lang_info['native_name']}).\n"
            "STRICT RULES:\n"
            "1. Accurately translate Tamil town, village, and station names into their standard accepted spellings.\n"
            "2. Preserve any bus route numbers (e.g., '77B', '4A', '101') exactly as written with Arabic/English digits.\n"
            "3. If intermediate stops or 'வழியாக' (Via) are present, translate them cleanly.\n"
            "4. Do NOT hallucinate bus schedules, timings, or extra information.\n"
            "5. Return a STRICT JSON object only matching this schema:\n"
            "{\n"
            f'  "translated_text": "Translated signboard in {lang_info["name"]}",\n'
            '  "destination_name": "Primary destination name",\n'
            '  "via_points": ["Intermediate point 1"],\n'
            '  "route_numbers": ["77B"],\n'
            '  "explanation": "Translation explanation"\n'
            "}\n\n"
            f"TAMIL SIGNBOARD TEXT: {tamil_text}\n"
            f"IDENTIFIED ROUTE NUMBERS: {json.dumps(route_numbers)}"
        )

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )

            if response and response.text:
                return self._parse_translation_json(response.text, tamil_text, target_lang, route_numbers)
        except Exception as e:
            logger.info(f"SDK translation call error: {e}. Trying HTTP fallback.")

        # HTTP fallback
        import httpx
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "response_mime_type": "application/json"
            }
        }
        with httpx.Client(timeout=10.0) as client:
            res = client.post(url, json=payload)
            if res.status_code == 200:
                data = res.json()
                text_content = data["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_translation_json(text_content, tamil_text, target_lang, route_numbers)
            else:
                raise RuntimeError(f"HTTP Gemini translation failed with status {res.status_code}")

    def _parse_translation_json(
        self,
        json_str: str,
        original_tamil: str,
        target_lang: str,
        route_numbers: List[str]
    ) -> Dict[str, Any]:
        """Parse structured translation result from Gemini response."""
        cleaned = json_str.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        parsed = json.loads(cleaned)

        translated = parsed.get("translated_text", "").strip()
        dest_name = parsed.get("destination_name", "").strip()
        via_points = parsed.get("via_points", [])
        final_route_nums = parsed.get("route_numbers", route_numbers)

        return {
            "success": True,
            "error": None,
            "original_text": original_tamil,
            "translated_text": translated,
            "destination_name": dest_name or translated,
            "via_points": via_points,
            "target_lang": target_lang,
            "target_lang_name": SUPPORTED_LANGUAGES[target_lang]["name"],
            "target_lang_native": SUPPORTED_LANGUAGES[target_lang]["native_name"],
            "route_numbers": final_route_nums,
            "source": "GEMINI_TRANSLATION",
            "explanation": parsed.get("explanation", "Translated via AI neural model.")
        }

    def _dictionary_fallback_translation(
        self,
        tamil_text: str,
        target_lang: str,
        route_numbers: List[str]
    ) -> Dict[str, Any]:
        """Deterministic regional dictionary translation for Madurai district hubs, towns,
        and transport keywords when external neural translation is unavailable or offline.
        """
        lang_info = SUPPORTED_LANGUAGES[target_lang]
        dest_found: Optional[str] = None
        via_found: List[str] = []
        translated_tokens: List[str] = []

        # Check for route numbers in text
        nums_in_text = ROUTE_NUMBER_PATTERN.findall(tamil_text)
        all_route_nums = list(set(route_numbers + nums_in_text))

        # Check exact and substring matches in TAMIL_DESTINATION_DICTIONARY
        for tam_word, trans_dict in TAMIL_DESTINATION_DICTIONARY.items():
            if tam_word in tamil_text:
                if not dest_found:
                    dest_found = trans_dict.get(target_lang, trans_dict.get("en"))
                else:
                    via_found.append(trans_dict.get(target_lang, trans_dict.get("en")))

        # Check transit keywords
        for gloss_tam, gloss_dict in TRANSIT_GLOSSARY.items():
            if gloss_tam in tamil_text:
                translated_tokens.append(gloss_dict.get(target_lang, gloss_dict.get("en", "")))

        # Assemble translated string
        components = []
        if all_route_nums:
            components.append(f"Route {' / '.join(all_route_nums)}:")

        if dest_found:
            components.append(dest_found)
        else:
            # If town is unknown to dictionary, preserve original text with notice
            components.append(tamil_text)

        if via_found:
            via_label = "Via" if target_lang == "en" else TRANSIT_GLOSSARY["வழியாக"].get(target_lang, "Via")
            components.append(f"({via_label}: {', '.join(via_found)})")

        final_translated = " ".join(components)

        return {
            "success": True,
            "error": None,
            "original_text": tamil_text,
            "translated_text": final_translated,
            "destination_name": dest_found or tamil_text,
            "via_points": via_found,
            "target_lang": target_lang,
            "target_lang_name": lang_info["name"],
            "target_lang_native": lang_info["native_name"],
            "route_numbers": all_route_nums,
            "source": "REGIONAL_DICTIONARY_FALLBACK",
            "explanation": "Translated using Madurai district transit dictionary and keyword parser."
        }


# Global instance
translation_service = TranslationService()
