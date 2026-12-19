from collections import Counter, defaultdict
from typing import Any, Dict, List

from config import Config

NEGATIVE_EMOTIONS = {"Sadness", "Disgust", "Anger", "Fear"}
POSITIVE_EMOTIONS = {"Joy", "Trust"}

# Actionable UX improvement suggestions mapped by feature + negative sentiment
SUGGESTION_LIBRARY: Dict[str, Dict[str, str]] = {
    "Login": {
        "issue": "Users report friction, failures, or frustration during login and authentication.",
        "suggestion": "Simplify sign-in with clear error messages, reliable OTP/password reset flows, and optional biometric or SSO login.",
    },
    "Payment": {
        "issue": "Users express dissatisfaction or concern about billing, pricing, or payment reliability.",
        "suggestion": "Improve checkout transparency, verify payment gateway retries/refunds, and clearly explain subscription charges before renewal.",
    },
    "Design": {
        "issue": "Users feel the interface layout, colors, or visual polish needs improvement.",
        "suggestion": "Audit visual hierarchy, spacing, and contrast; consider adding dark mode and refreshing key screens for cleaner readability.",
    },
    "Navigation": {
        "issue": "Users struggle to locate features or move smoothly through the app.",
        "suggestion": "Streamline menu structure, improve search and filtering controls, and reduce the number of steps required for common tasks.",
    },
    "Performance": {
        "issue": "Users are experiencing crashes, lag, slow load times, or stability bugs.",
        "suggestion": "Prioritize crash diagnostics, optimize startup and API response times, and add regression testing before releasing updates.",
    },
    "Sync & Storage": {
        "issue": "Users report sync delays, missing cloud backup, or data transfer problems.",
        "suggestion": "Add automatic cloud backup indicators, conflict-safe cross-device sync, and clear retry handling for offline changes.",
    },
    "Notifications": {
        "issue": "Users face issues with missing, mistimed, or noisy notifications and reminders.",
        "suggestion": "Give users granular reminder schedules, snooze controls, and reliable background notification delivery checks.",
    },
    "Privacy & Security": {
        "issue": "Users raise trust, permission, or data privacy concerns.",
        "suggestion": "Clearly explain why permissions are requested, strengthen data security practices, and provide transparent privacy controls.",
    },
    "Customer Support": {
        "issue": "Users feel support responses are slow or unhelpful when issues occur.",
        "suggestion": "Provide in-app help FAQs, ticket status tracking, and faster triage for high-severity bug or billing reports.",
    },
    "General Experience": {
        "issue": "Users report general dissatisfaction across the overall product experience.",
        "suggestion": "Review verbatim negative comments to identify recurring pain points and run targeted usability testing with users.",
    },
}


def build_dashboard_analytics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate analyzed feedback records into comprehensive dashboard metrics."""
    emotions = list(Config.EMOTION_LABELS)
    total = len(records)

    if total == 0:
        return {
            "total_feedback": 0,
            "total_csv_uploads": 0,
            "total_single_analyses": 0,
            "multi_feature_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "top_emotion": "N/A",
            "top_feature": "N/A",
            "emotion_counts": {e: 0 for e in emotions},
            "emotion_percentages": {e: 0.0 for e in emotions},
            "feature_counts": {},
            "feature_emotion_matrix": {},
            "frequent_issues": [],
            "suggestions": [],
            "recent_activity": [],
            "emotions": emotions,
        }

    emotion_counts = Counter()
    feature_counts = Counter()
    feature_emotion_matrix: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {e: 0 for e in emotions}
    )
    negative_by_feature = Counter()
    negative_emotion_breakdown: Dict[str, Counter] = defaultdict(Counter)
    sample_issues_by_feature: Dict[str, List[str]] = defaultdict(list)

    csv_count = 0
    single_count = 0
    multi_feature_count = 0
    positive_count = 0
    negative_count = 0
    neutral_count = 0

    for rec in records:
        if rec.get("source") == "csv":
            csv_count += 1
        else:
            single_count += 1

        primary = rec.get("primary_emotion", "Neutral")
        detected = rec.get("detected_emotions") or [primary]
        for emo in detected:
            if emo in emotions:
                emotion_counts[emo] += 1

        if primary in POSITIVE_EMOTIONS:
            positive_count += 1
        elif primary in NEGATIVE_EMOTIONS:
            negative_count += 1
        else:
            neutral_count += 1

        feat_emotions = rec.get("feature_emotions") or []
        features = rec.get("features") or ["General Experience"]
        if len(features) > 1:
            multi_feature_count += 1

        if feat_emotions:
            for fe in feat_emotions:
                feat = fe.get("feature", "General Experience")
                emo = fe.get("emotion", primary)
                feature_counts[feat] += 1
                if emo in emotions:
                    feature_emotion_matrix[feat][emo] += 1
                if emo in NEGATIVE_EMOTIONS:
                    negative_by_feature[feat] += 1
                    negative_emotion_breakdown[feat][emo] += 1
                    if len(sample_issues_by_feature[feat]) < 2:
                        snippet = (fe.get("clause") or rec.get("feedback_text", "")).strip()
                        if snippet and snippet not in sample_issues_by_feature[feat]:
                            sample_issues_by_feature[feat].append(snippet[:140])
        else:
            for feat in features:
                feature_counts[feat] += 1
                if primary in emotions:
                    feature_emotion_matrix[feat][primary] += 1
                if primary in NEGATIVE_EMOTIONS:
                    negative_by_feature[feat] += 1
                    negative_emotion_breakdown[feat][primary] += 1

    total_emotion_mentions = sum(emotion_counts.values()) or 1
    emotion_percentages = {
        e: round((emotion_counts.get(e, 0) / total_emotion_mentions) * 100.0, 1)
        for e in emotions
    }
    ordered_emotion_counts = {e: int(emotion_counts.get(e, 0)) for e in emotions}

    # Sort features by total mentions descending
    sorted_features = dict(feature_counts.most_common())
    sorted_matrix = {
        feat: feature_emotion_matrix[feat] for feat in sorted_features.keys()
    }

    top_emotion = (
        emotion_counts.most_common(1)[0][0] if emotion_counts else "N/A"
    )
    top_feature = (
        feature_counts.most_common(1)[0][0] if feature_counts else "N/A"
    )

    # Frequently reported issues (negative emotion mentions grouped by UX feature)
    frequent_issues: List[Dict[str, Any]] = []
    suggestions: List[Dict[str, Any]] = []

    for feat, neg_total in negative_by_feature.most_common(6):
        feat_total = feature_counts[feat] or 1
        neg_rate = round((neg_total / feat_total) * 100.0, 1)
        dominant_neg = (
            negative_emotion_breakdown[feat].most_common(1)[0][0]
            if negative_emotion_breakdown[feat]
            else "Sadness"
        )
        priority = "High" if neg_rate >= 50 or neg_total >= 4 else "Medium" if neg_total >= 2 else "Low"
        info = SUGGESTION_LIBRARY.get(feat, SUGGESTION_LIBRARY["General Experience"])

        frequent_issues.append(
            {
                "feature": feat,
                "negative_count": int(neg_total),
                "total_mentions": int(feat_total),
                "negative_rate": neg_rate,
                "dominant_emotion": dominant_neg,
                "priority": priority,
                "summary": info["issue"],
                "examples": sample_issues_by_feature[feat],
            }
        )
        suggestions.append(
            {
                "feature": feat,
                "priority": priority,
                "dominant_emotion": dominant_neg,
                "affected_count": int(neg_total),
                "recommendation": info["suggestion"],
            }
        )

    # If no negative issues exist yet, provide a constructive anticipation/positive insight
    if not suggestions:
        suggestions.append(
            {
                "feature": top_feature,
                "priority": "Info",
                "dominant_emotion": top_emotion,
                "affected_count": 0,
                "recommendation": "No major negative issues detected yet. Continue monitoring incoming feedback and feature requests (Anticipation) to guide future improvements.",
            }
        )

    return {
        "total_feedback": total,
        "total_csv_uploads": csv_count,
        "total_single_analyses": single_count,
        "multi_feature_count": multi_feature_count,
        "positive_count": positive_count,
        "negative_count": negative_count,
        "neutral_count": neutral_count,
        "top_emotion": top_emotion,
        "top_feature": top_feature,
        "emotion_counts": ordered_emotion_counts,
        "emotion_percentages": emotion_percentages,
        "feature_counts": sorted_features,
        "feature_emotion_matrix": sorted_matrix,
        "frequent_issues": frequent_issues,
        "suggestions": suggestions,
        "recent_activity": records[:5],
        "emotions": emotions,
    }
