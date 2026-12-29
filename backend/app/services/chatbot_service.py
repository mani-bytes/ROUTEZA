import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings
from app.services.data_loader import data_loader
from app.services.route_generator import route_generator
from app.services.route_scorer import route_scorer, SUPPORTED_PREFERENCES
from app.services.feedback_service import feedback_service
from app.services.reliability_engine import reliability_engine
from app.services.ocr_service import TAMIL_DESTINATION_DICTIONARY
from app.services.translation_service import TRANSIT_GLOSSARY

logger = logging.getLogger("madurai_transit.chatbot")

# Patterns to extract origin -> destination from natural language prompts
ROUTE_QUERY_PATTERNS = [
    re.compile(r"\bfrom\s+([A-Za-z][A-Za-z\s.\-()]{1,40}?)\s+to\s+([A-Za-z][A-Za-z\s.\-()]{1,40}?)(?:\s+(?:at|by|on|with|using|preferring|for|route|bus|\?|$))", re.I),
    re.compile(r"\bbetween\s+([A-Za-z][A-Za-z\s.\-()]{1,40}?)\s+and\s+([A-Za-z][A-Za-z\s.\-()]{1,40}?)(?:\s+(?:at|by|on|with|using|preferring|for|route|bus|\?|$))", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\s.\-()]{1,35}?)\s*(?:->|→)\s*([A-Za-z][A-Za-z\s.\-()]{1,35}?)(?:\s+(?:at|by|on|\?|$))", re.I),
]

TIME_PATTERN = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", re.I)

PREFERENCE_KEYWORDS: List[Tuple[str, Tuple[str, ...]]] = [
    ("Most Reliable", ("reliable", "punctual", "buffer", "on time", "on-time", "safe", "consistent")),
    ("Fewest Transfers", ("fewest transfer", "direct", "no transfer", "less transfer", "single bus")),
    ("Least Waiting", ("least wait", "min wait", "less wait", "frequent", "short wait")),
    ("Cheapest", ("cheap", "lowest fare", "low fare", "budget", "affordable", "less cost", "fare")),
    ("Balanced", ("balanced", "overall", "all-round", "best overall")),
    ("Fastest", ("fast", "quick", "shortest time", "earliest")),
]


class RoutezaChatbotService:
    """Grounded multilingual transit assistant powered by Gemini with live ROUTEZA tool context.

    Grounds every response in actual ROUTEZA graph routing, reliability scores,
    community feedback reports, and the Tamil transit glossary. Falls back cleanly
    to deterministic rule-based replies when Gemini is offline or unavailable.
    """

    def chat(
        self,
        message: str,
        history: Optional[List[Dict[str, str]]] = None,
        context: Optional[Dict[str, Any]] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Handle a user chat message with live transit data grounding."""
        user_msg = (message or "").strip()
        if not user_msg:
            return {
                "success": False,
                "reply": "Please type a question about bus routes, Tamil signboards, fares, or reliability.",
                "source": "VALIDATION_ERROR",
                "suggested_route": None,
                "quick_actions": self._default_quick_actions(),
                "error": "Message cannot be empty.",
            }

        # 1. Detect natural-language preference & departure time
        pref = self._extract_preference(user_msg) or (context or {}).get("preference") or "Fastest"
        if pref not in SUPPORTED_PREFERENCES:
            pref = "Fastest"
        dep_time = self._extract_time(user_msg) or (context or {}).get("time") or "08:00"

        # 2. Detect origin & destination and run live ROUTEZA routing engine if found
        origin_name, dest_name = self._extract_route_pair(user_msg)
        grounded_route: Optional[Dict[str, Any]] = None
        suggested_route_action: Optional[Dict[str, Any]] = None

        if origin_name and dest_name:
            grounded_route = self._lookup_live_route(origin_name, dest_name, dep_time, pref)
            if grounded_route and grounded_route.get("top_route"):
                top = grounded_route["top_route"]
                suggested_route_action = {
                    "from": grounded_route["from"],
                    "to": grounded_route["to"],
                    "time": dep_time,
                    "preference": pref,
                    "travel_time_min": top.get("travel_time_min"),
                    "transfers": top.get("transfers", 0),
                    "reliability_score": top.get("reliability_score"),
                    "fare": top.get("fare"),
                    "fare_source": top.get("fare_source"),
                    "feedback_count": top.get("feedback_count", 0),
                    "source": grounded_route.get("source"),
                    "path": top.get("path", []),
                }

        # 3. Pull global community feedback & ML model status
        fb_summary = feedback_service.get_summary_stats(
            origin=origin_name or (context or {}).get("from"),
            destination=dest_name or (context or {}).get("to"),
            recent_limit=3,
        )

        # 4. Detect Tamil glossary / destination terms in message
        glossary_hits = self._find_glossary_hits(user_msg)

        # 5. Build grounded context payload for Gemini
        grounding_context = {
            "coverage": {
                "total_census_locations": 610,
                "villages": 570,
                "towns": 40,
                "transit_graph_nodes": len(data_loader.graph_nodes) if data_loader.graph else 33,
                "transit_graph_edges": data_loader.graph.number_of_edges() if data_loader.graph else 69,
            },
            "requested_language": language,
            "current_page_context": context or None,
            "live_route_lookup": grounded_route,
            "feedback_summary": {
                "total_reports": fb_summary.get("total_reports", 0),
                "corridors_covered": fb_summary.get("corridors_covered", 0),
                "corridor_stats": fb_summary.get("corridor_stats"),
                "calibration_status": fb_summary.get("calibration_status"),
            },
            "glossary_matches": glossary_hits,
        }

        # 6. Call Gemini with strict grounding instructions
        if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
            try:
                reply_text = self._call_gemini_chat(
                    user_msg=user_msg,
                    history=history or [],
                    grounding_context=grounding_context,
                    language=language,
                )
                return {
                    "success": True,
                    "reply": reply_text,
                    "source": "GEMINI_GROUNDED_CHAT",
                    "suggested_route": suggested_route_action,
                    "quick_actions": self._build_quick_actions(suggested_route_action),
                    "error": None,
                }
            except Exception as exc:
                logger.warning(f"Gemini chatbot call failed: {exc}. Using deterministic fallback.")

        # 7. Deterministic offline fallback
        fallback_reply = self._deterministic_fallback_reply(
            user_msg=user_msg,
            grounded_route=grounded_route,
            fb_summary=fb_summary,
            glossary_hits=glossary_hits,
        )
        return {
            "success": True,
            "reply": fallback_reply,
            "source": "DETERMINISTIC_FALLBACK",
            "suggested_route": suggested_route_action,
            "quick_actions": self._build_quick_actions(suggested_route_action),
            "error": None,
        }

    def _extract_preference(self, text: str) -> Optional[str]:
        low = text.lower()
        for pref, keys in PREFERENCE_KEYWORDS:
            if any(k in low for k in keys):
                return pref
        return None

    def _extract_time(self, text: str) -> Optional[str]:
        for match in TIME_PATTERN.finditer(text):
            raw_hr, raw_min, ampm = match.group(1), match.group(2), match.group(3)
            # Ignore lone numbers without ":" or am/pm so route numbers like "77B" aren't mistaken for times
            if not raw_min and not ampm:
                continue
            hr = int(raw_hr)
            mn = int(raw_min) if raw_min else 0
            if mn > 59:
                continue
            if ampm:
                ap = ampm.lower()
                if hr < 1 or hr > 12:
                    continue
                if ap == "pm" and hr != 12:
                    hr += 12
                elif ap == "am" and hr == 12:
                    hr = 0
            elif hr > 23:
                continue
            return f"{hr:02d}:{mn:02d}"
        return None

    def _extract_route_pair(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        for pat in ROUTE_QUERY_PATTERNS:
            m = pat.search(text)
            if m:
                raw_from = m.group(1).strip(" ,.?!:;\"'")
                raw_to = m.group(2).strip(" ,.?!:;\"'")
                # Remove trailing filler words
                raw_to = re.sub(r"\s+(?:please|now|today|tomorrow|bus|route|routes|option|options)$", "", raw_to, flags=re.I).strip()
                res_from = self._safe_resolve_name(raw_from)
                res_to = self._safe_resolve_name(raw_to)
                if res_from and res_to and res_from.lower() != res_to.lower():
                    return res_from, res_to
        return None, None

    @staticmethod
    def _safe_resolve_name(query: str) -> Optional[str]:
        if not query or len(query) < 2:
            return None
        try:
            rec = data_loader.resolve_location(query)
            if rec and rec.get("location_name"):
                return rec["location_name"]
            # Check exact/substring graph hub match
            q_low = query.lower().strip()
            for hub in (data_loader.graph_nodes or []):
                if hub.lower() == q_low or q_low in hub.lower():
                    return hub
        except Exception:
            pass
        return None

    def _lookup_live_route(
        self,
        origin: str,
        destination: str,
        dep_time: str,
        preference: str,
    ) -> Optional[Dict[str, Any]]:
        try:
            raw = route_generator.generate_candidate_routes(
                from_location=origin,
                to_location=destination,
                date="2026-10-10",
                time=dep_time,
                preference=preference,
            )
            candidates = feedback_service.enrich_candidates_with_feedback(
                candidates=raw.get("candidates", []),
                origin=origin,
                destination=destination,
            )
            ranked, scoring_mode = route_scorer.score_routes(
                candidate_routes=candidates,
                preference=preference,
                departure_time=dep_time,
            )
            if not ranked:
                return None
            top = ranked[0]
            return {
                "from": origin,
                "to": destination,
                "time": dep_time,
                "preference": preference,
                "scoring_mode": scoring_mode,
                "level": raw.get("level"),
                "source": raw.get("source"),
                "warnings": raw.get("warnings", [])[:2],
                "top_route": {
                    "path": top.get("path", []),
                    "travel_time_min": top.get("travel_time_min"),
                    "transfers": top.get("transfers", 0),
                    "fare": top.get("fare"),
                    "fare_source": top.get("fare_source"),
                    "waiting_time_min": top.get("waiting_time_min"),
                    "waiting_time_source": top.get("waiting_time_source"),
                    "reliability_score": top.get("reliability_score"),
                    "reliability_rating": top.get("reliability_rating"),
                    "buffer_time_min": top.get("buffer_time_min"),
                    "buffer_index": top.get("buffer_index"),
                    "planning_time_index": top.get("planning_time_index"),
                    "reliability_model_mode": top.get("reliability_model_mode"),
                    "feedback_count": top.get("feedback_count", 0),
                },
                "total_options": len(ranked),
            }
        except Exception as exc:
            logger.warning(f"Live route lookup in chatbot failed for {origin}->{destination}: {exc}")
            return None

    @staticmethod
    def _find_glossary_hits(text: str) -> List[Dict[str, Any]]:
        hits: List[Dict[str, Any]] = []
        for tam, trans in TRANSIT_GLOSSARY.items():
            if tam in text:
                hits.append({"tamil": tam, "translations": trans})
        for tam, info in TAMIL_DESTINATION_DICTIONARY.items():
            if tam in text:
                hits.append({"tamil": tam, "translations": {k: v for k, v in info.items() if k in ("en", "ml", "te", "kn", "hi")}})
        return hits[:6]

    def _call_gemini_chat(
        self,
        user_msg: str,
        history: List[Dict[str, str]],
        grounding_context: Dict[str, Any],
        language: str,
    ) -> str:
        system_instruction = (
            "You are ROUTEZA Assistant, a concise, helpful, honest public-transit assistant for "
            "Madurai District and rural/semi-urban Tamil Nadu, India.\n"
            "STRICT GROUNDING RULES:\n"
            "1. Only quote routes, travel times, transfers, fares, waiting times, reliability scores, "
            "and community feedback counts that appear in GROUNDING_CONTEXT below. Never invent bus "
            "departure schedules, fake bus numbers, or unverified ticket prices.\n"
            "2. If fare is null in live_route_lookup, say it is not verified in official data (riders "
            "can report real fares via 'Report Trip').\n"
            "3. Clearly distinguish Verified Transit Routes, AI-Assisted Candidates, Geographic Estimates, "
            "and Community-Verified data.\n"
            "4. Reply in the same language the user writes in (supports English, Tamil, Malayalam, Telugu, "
            "Kannada, Hindi). Keep answers crisp (2-6 short lines or concise bullets).\n"
            "5. Always remind travelers asking about boarding a specific bus to confirm destination with the conductor."
        )

        # Keep recent turns compact
        history_text = ""
        for h in history[-6:]:
            role = h.get("role", "user")
            content = (h.get("content") or "").strip()
            if content:
                history_text += f"{role.upper()}: {content}\n"

        prompt = (
            f"{system_instruction}\n\n"
            f"GROUNDING_CONTEXT:\n{json.dumps(grounding_context, ensure_ascii=False)}\n\n"
            f"RECENT_CONVERSATION:\n{history_text}\n"
            f"USER ({language}): {user_msg}\n"
            "ASSISTANT:"
        )

        # 1. Try google-genai SDK
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.25),
            )
            if response and response.text:
                return response.text.strip()
        except Exception as exc:
            logger.info(f"SDK chat failed: {exc}; trying HTTP REST fallback.")

        # 2. HTTP REST fallback
        import httpx
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.25},
        }
        with httpx.Client(timeout=15.0) as client:
            res = client.post(url, json=payload)
            if res.status_code == 200:
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            raise RuntimeError(f"Gemini chat HTTP {res.status_code}")

    def _deterministic_fallback_reply(
        self,
        user_msg: str,
        grounded_route: Optional[Dict[str, Any]],
        fb_summary: Dict[str, Any],
        glossary_hits: List[Dict[str, Any]],
    ) -> str:
        if grounded_route and grounded_route.get("top_route"):
            top = grounded_route["top_route"]
            path_str = " → ".join(top.get("path") or [])
            time_str = f"{round(top['travel_time_min'])} min" if top.get("travel_time_min") is not None else "N/A"
            transfers = top.get("transfers", 0)
            tr_str = "Direct" if transfers == 0 else f"{transfers} transfer(s)"
            rel_str = f"{round(top['reliability_score'] * 100)}%" if top.get("reliability_score") is not None else "N/A"
            fare_str = (
                f"₹{round(top['fare'])} (Community-Verified)"
                if top.get("fare") is not None and top.get("fare_source") == "COMMUNITY_VERIFIED"
                else (f"₹{round(top['fare'])}" if top.get("fare") is not None else "Not officially verified (use Report Trip to log)")
            )
            return (
                f"Top {grounded_route['preference']} route for {grounded_route['from']} → {grounded_route['to']}:\n"
                f"• Path: {path_str}\n"
                f"• Est. Time: {time_str} | {tr_str} | Reliability: {rel_str}\n"
                f"• Fare: {fare_str}\n"
                f"• Source: {grounded_route.get('level', 'ROUTEZA Engine')}"
            )

        if glossary_hits:
            lines = [f"• {h['tamil']} → {h['translations'].get('en', '')}" for h in glossary_hits]
            return "Tamil transit term translation:\n" + "\n".join(lines)

        low = user_msg.lower()
        if any(w in low for w in ("report", "feedback", "community", "model", "mae", "recalibrat")):
            cal = fb_summary.get("calibration_status") or reliability_engine.get_model_status()
            return (
                f"Community Feedback Status: {fb_summary.get('total_reports', 0)} report(s) across "
                f"{fb_summary.get('corridors_covered', 0)} corridor(s). "
                f"Reliability engine mode: {cal.get('model_mode', 'PRIOR_CALIBRATED')}."
            )

        return (
            "I can help with Madurai district bus routes, reliability scores, community fare reports, "
            "and Tamil signboard terms. Try asking: 'Best reliable route from Krishnan Kovil to Madurai at 8 AM' "
            "or 'What does வழியாக mean?'"
        )

    @staticmethod
    def _default_quick_actions() -> List[str]:
        return [
            "Best reliable route from Krishnan Kovil to Madurai at 8 AM",
            "What does வழியாக mean?",
            "How many community reports are logged?",
        ]

    @staticmethod
    def _build_quick_actions(suggested_route: Optional[Dict[str, Any]]) -> List[str]:
        if suggested_route:
            return [
                f"How reliable is {suggested_route['from']} to {suggested_route['to']}?",
                "What does விரைவுப் பேருந்து mean?",
                "How many community reports are logged?",
            ]
        return RoutezaChatbotService._default_quick_actions()


# Global singleton
chatbot_service = RoutezaChatbotService()
