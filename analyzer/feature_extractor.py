import re
from typing import Any, Callable, Dict, List, Optional

# UX feature keyword definitions (word-boundary regex patterns)
FEATURE_KEYWORDS: Dict[str, List[str]] = {
    "Login": [
        r"log\s*in", r"login", r"sign\s*in", r"signin", r"sign\s*up", r"signup",
        r"log\s*out", r"logout", r"password", r"passcode", r"otp", r"two[\s-]?factor",
        r"2fa", r"auth(?:entication)?", r"account", r"register(?:ed|ing)?",
        r"verification", r"verify", r"credentials", r"biometric", r"fingerprint",
    ],
    "Payment": [
        r"pay(?:ment|ing|s)?", r"paid", r"bill(?:ing|ed)?", r"charge(?:d|s)?",
        r"subscription(?:s)?", r"subscribe(?:d)?", r"premium", r"refund(?:s|ed)?",
        r"checkout", r"price(?:s|d)?", r"pricing", r"cost(?:s|ly)?", r"expensive",
        r"purchase(?:s|d)?", r"buy", r"money", r"credit\s*card", r"debit\s*card",
        r"card", r"invoice", r"renewal", r"auto[\s-]?renew", r"transaction(?:s)?",
        r"upi", r"wallet", r"fee(?:s)?",
    ],
    "Design": [
        r"design(?:ed|s)?", r"\bui\b", r"\bux\b", r"interface", r"layout",
        r"theme(?:s)?", r"dark\s*mode", r"night\s*mode", r"light\s*mode",
        r"colou?r(?:s)?", r"font(?:s)?", r"visual(?:s|ly)?", r"look(?:s|ed|ing)?",
        r"aesthetic(?:s)?", r"appearance", r"cluttered", r"clean", r"modern",
        r"ugly", r"beautiful", r"stylish", r"button(?:s)?", r"icon(?:s)?",
        r"widget(?:s)?", r"screen(?:s)?", r"display", r"animation(?:s)?",
    ],
    "Navigation": [
        r"navigat(?:e|ion|ing|or)", r"menu(?:s)?", r"tab(?:s)?", r"sidebar",
        r"search(?:ing|es)?", r"filter(?:s|ing)?", r"find(?:ing)?", r"bookmark(?:s|ed)?",
        r"back\s*button", r"scroll(?:ing)?", r"swipe(?:s|ing)?", r"dropdown",
        r"confus(?:ing|ed)", r"intuitive", r"easy\s+to\s+use", r"hard\s+to\s+use",
        r"difficult\s+to\s+use", r"user[\s-]?friendly", r"workflow", r"organi[sz]e",
        r"shortcut(?:s)?", r"categories", r"tag(?:s|ging)?", r"steps",
    ],
    "Performance": [
        r"perform(?:ance|s|ing)?", r"slow(?:ly|ness|er)?", r"lag(?:s|gy|ging|ged)?",
        r"freez(?:e|es|ing)", r"frozen", r"crash(?:es|ed|ing)?", r"bug(?:s|gy)?",
        r"glitch(?:es|y)?", r"error(?:s)?", r"load(?:s|ing|ed)?", r"speed",
        r"fast(?:er)?", r"smooth(?:ly)?", r"responsive", r"fluid(?:ity)?",
        r"battery", r"drain(?:s|ing)?", r"hang(?:s|ing)?", r"stuck", r"broken",
        r"broke", r"delay(?:s|ed)?", r"unresponsive", r"memory", r"gps",
        r"clos(?:es|ing)\s+(?:randomly|unexpectedly|automatically)",
    ],
    "Sync & Storage": [
        r"sync(?:ing|ed|hroni[sz]ation|hroni[sz]e|s)?", r"backup(?:s)?", r"back\s*up",
        r"cloud", r"restore", r"export", r"import", r"transfer", r"save(?:s|d|ing)?",
        r"lost\s+(?:data|notes|files)", r"offline", r"connection", r"server",
        r"google\s*drive", r"onedrive", r"upload(?:ing|ed|s)?", r"download(?:ing|ed|s)?",
    ],
    "Notifications": [
        r"notif(?:ication|ications|y|ied)", r"reminder(?:s)?", r"alert(?:s)?",
        r"alarm(?:s)?", r"ping(?:s)?", r"push", r"badge(?:s)?",
    ],
    "Privacy & Security": [
        r"privacy", r"private", r"security", r"secure", r"hack(?:ed|er)?",
        r"data\s+leak", r"permission(?:s)?", r"spam", r"scam", r"encrypt(?:ed|ion)?",
        r"trustworthy", r"unsafe", r"safe(?:ty)?",
    ],
    "Customer Support": [
        r"support", r"customer\s*service", r"help\s*desk", r"response\s+time",
        r"reply", r"ticket", r"feedback\s+team", r"developer(?:s)?",
    ],
}

# Precompile regexes once for fast single & batch processing
_COMPILED_PATTERNS: Dict[str, List[re.Pattern]] = {
    feature: [re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE) for pattern in patterns]
    for feature, patterns in FEATURE_KEYWORDS.items()
}

# Split multi-clause sentences (keeps contrast clauses like "good design, but slow login")
_CLAUSE_SPLIT_RE = re.compile(
    r"(?:[.!?;]+|,?\s+\b(?:but|however|although|though|yet|while|whereas|except)\b\s+|,\s+(?=\band\s+the\b))",
    re.IGNORECASE,
)


def split_clauses(text: str) -> List[str]:
    """Split feedback into meaningful clauses for feature-to-emotion linking."""
    if not text:
        return []
    parts = [p.strip(" ,;-") for p in _CLAUSE_SPLIT_RE.split(text)]
    return [p for p in parts if len(p) >= 4]


def identify_features(text: str) -> List[Dict[str, Any]]:
    """Identify all UX features mentioned in a piece of feedback."""
    if not text or not text.strip():
        return [{"feature": "General Experience", "matched_keywords": []}]

    found: List[Dict[str, Any]] = []
    for feature, patterns in _COMPILED_PATTERNS.items():
        matched: List[str] = []
        for regex in patterns:
            for m in regex.finditer(text):
                word = m.group(0).lower().strip()
                if word not in matched:
                    matched.append(word)
        if matched:
            found.append({"feature": feature, "matched_keywords": matched[:5]})

    if not found:
        return [{"feature": "General Experience", "matched_keywords": []}]
    return found


def link_features_with_emotions(
    text: str,
    overall_prediction: Dict[str, Any],
    predict_batch_fn: Optional[Callable[[List[str]], List[Dict[str, Any]]]] = None,
) -> Dict[str, Any]:
    """
    Identify multiple features and connect each feature to its detected emotion(s).

    When feedback has multiple distinct clauses (e.g., "Great design, but login crashes"),
    each clause containing a feature is scored with the existing ML model so different
    features can map to their respective emotions. Otherwise, overall emotions are used.
    """
    detected_features = identify_features(text)
    feature_names = [f["feature"] for f in detected_features]
    clauses = split_clauses(text)

    # Pre-score clauses only if there are 2+ clauses AND a predictor function is given
    clause_predictions: List[Dict[str, Any]] = []
    if predict_batch_fn and len(clauses) >= 2:
        try:
            clause_predictions = predict_batch_fn(clauses)
        except Exception:
            clause_predictions = []

    mappings: List[Dict[str, Any]] = []
    for item in detected_features:
        feature_name = item["feature"]
        keywords = item["matched_keywords"]
        matched_clause = None
        linked_emotion = overall_prediction["primary_emotion"]
        linked_probability = overall_prediction["primary_probability"]
        linked_emotions = list(overall_prediction["detected_emotions"])
        scope = "overall"

        if feature_name != "General Experience" and clause_predictions:
            # Find the clause(s) that mention this feature
            matching_indices = []
            patterns = _COMPILED_PATTERNS[feature_name]
            for idx, clause in enumerate(clauses):
                if any(r.search(clause) for r in patterns):
                    matching_indices.append(idx)

            # Use clause-level prediction only when this feature is scoped to a subset of clauses
            if matching_indices and len(matching_indices) < len(clauses):
                chosen_idx = matching_indices[0]
                matched_clause = clauses[chosen_idx]
                c_pred = clause_predictions[chosen_idx]
                linked_emotion = c_pred["primary_emotion"]
                linked_probability = c_pred["primary_probability"]
                linked_emotions = list(c_pred["detected_emotions"])
                scope = "clause"

        mappings.append(
            {
                "feature": feature_name,
                "matched_keywords": keywords,
                "emotion": linked_emotion,
                "probability": linked_probability,
                "emotions": linked_emotions,
                "clause": matched_clause,
                "scope": scope,
            }
        )

    return {
        "features": feature_names,
        "feature_emotions": mappings,
    }


def get_supported_features() -> List[str]:
    """Return list of all supported UX feature category names."""
    return list(FEATURE_KEYWORDS.keys())
