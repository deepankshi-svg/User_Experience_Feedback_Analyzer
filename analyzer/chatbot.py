import os
import re
from typing import Any, Dict, List, Optional

from analyzer.insights import (
    NEGATIVE_EMOTIONS,
    POSITIVE_EMOTIONS,
    build_dashboard_analytics,
    build_feedback_interpretation,
)
from config import Config

EMOTION_EXPLANATIONS: Dict[str, str] = {
    "Joy": "indicates satisfaction, delight, praise, or a positive user experience.",
    "Trust": "reflects confidence, reliability, security, or dependability in the product.",
    "Fear": "captures worry, anxiety, risk perception, or concerns about privacy and data loss.",
    "Surprise": "signals an unexpected behavior, outcome, or feature change (positive or negative).",
    "Sadness": "points to disappointment, letdown, or unmet user expectations.",
    "Disgust": "represents strong dissatisfaction, aversion, or harsh criticism of a feature or experience.",
    "Anger": "reflects frustration, irritation, or urgent dissatisfaction with failures or friction.",
    "Anticipation": "captures forward-looking expectations, curiosity, or feature requests for future updates.",
    "Neutral": "represents factual, balanced, or low-emotion statements without strong sentiment polarity.",
}


class UXAssistantChatbot:
    """
    Data-grounded UX Assistant chatbot.

    Operates locally using actual SQLite feedback records, dashboard analytics,
    and ML model metadata. Designed with a pluggable external LLM hook so a
    server-side AI API (via environment variables) can be added later without
    changing frontend code or exposing secrets.
    """

    def __init__(self, db, model_service, verified_metrics: Dict[str, Any]):
        self.db = db
        self.model_service = model_service
        self.verified_metrics = verified_metrics
        # Reserved for future server-side API integration (never exposed to browser)
        self._external_provider = os.environ.get("UX_ASSISTANT_PROVIDER", "").strip().lower()

    def get_status(self) -> Dict[str, Any]:
        records = self.db.get_all_records()
        return {
            "name": "UX Assistant",
            "mode": "local_analytics",
            "mode_label": "Local Feedback Analytics Engine",
            "external_ai_connected": False,
            "future_api_ready": True,
            "records_indexed": len(records),
            "emotions_supported": list(Config.EMOTION_LABELS),
            "capabilities": [
                "Explain detected emotions in user feedback",
                "Explain emotion probability scores & thresholds",
                "Summarize analyzed feedback records",
                "Identify common UX complaints from real data",
                "Suggest UX improvements grounded in negative feedback",
                "Answer questions about dashboard statistics & trends",
                "Explain application features & ML model details",
            ],
        }

    def reply(
        self,
        message: str,
        context_analysis: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        cleaned = (message or "").strip()
        if not cleaned:
            return {
                "reply": "Please enter a question so I can help analyze your UX feedback.",
                "intent": "empty",
                "suggestions": self._default_suggestions(),
                "mode": "local_analytics",
            }

        records = self.db.get_all_records()
        analytics = build_dashboard_analytics(records)
        model_info = self.model_service.get_model_info()

        # Optional extension point for future external AI API integration.
        external_reply = self._try_external_llm(cleaned, analytics, context_analysis)
        if external_reply:
            return external_reply

        text_lower = cleaned.lower()
        intent, reply_text, suggestions = self._route_intent(
            text_lower=text_lower,
            original=cleaned,
            records=records,
            analytics=analytics,
            model_info=model_info,
            context_analysis=context_analysis,
        )

        return {
            "reply": reply_text,
            "intent": intent,
            "suggestions": suggestions,
            "mode": "local_analytics",
            "data_summary": {
                "total_feedback": analytics["total_feedback"],
                "top_emotion": analytics["top_emotion"],
                "top_feature": analytics["top_feature"],
            },
        }

    def _try_external_llm(
        self,
        _message: str,
        _analytics: Dict[str, Any],
        _context_analysis: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """
        Placeholder hook for future server-side LLM integration.
        Always returns None until an external API client is explicitly configured.
        """
        return None

    def _default_suggestions(self) -> List[str]:
        return [
            "Which emotion is most common?",
            "Why are users unhappy?",
            "Summarize my analyzed feedback",
            "Suggest UX improvements",
            "Show dashboard statistics",
        ]

    def _route_intent(
        self,
        text_lower: str,
        original: str,
        records: List[Dict[str, Any]],
        analytics: Dict[str, Any],
        model_info: Dict[str, Any],
        context_analysis: Optional[Dict[str, Any]],
    ) -> tuple[str, str, List[str]]:
        # 1. Greeting / small talk
        if re.match(r"^(hi|hello|hey|good\s+(morning|afternoon|evening)|greetings|namaste)\b", text_lower) and len(text_lower) < 40:
            total = analytics["total_feedback"]
            if total == 0:
                msg = (
                    "Hello! I'm **UX Assistant**. No feedback has been analyzed yet, "
                    "so once you submit feedback on **Analyze Feedback** or upload a CSV file, "
                    "I can summarize emotions, explain probability scores, identify UX issues, and suggest improvements."
                )
            else:
                msg = (
                    f"Hello! I'm **UX Assistant**. I'm connected to your live database with **{total} analyzed feedback record(s)** "
                    f"(most common emotion: **{analytics['top_emotion']}**). How can I help you explore your UX insights?"
                )
            return "greeting", msg, self._default_suggestions()

        # 2. If user specifically asks about a recently analyzed single prediction context
        if context_analysis and any(
            kw in text_lower
            for kw in ["this feedback", "this result", "this prediction", "this score", "above feedback", "why did it detect"]
        ):
            return self._explain_context_prediction(context_analysis, model_info)

        # 3. Explain probability scores & thresholds
        if any(
            kw in text_lower
            for kw in ["probabilit", "threshold", "confidence", "percentage score", "how is it scored", "why does it show", "low score"]
        ):
            return self._explain_probabilities(model_info, context_analysis)

        # 4. Model / ML pipeline / accuracy / features of the app
        if any(
            kw in text_lower
            for kw in ["how does this app", "app feature", "what can you do", "help", "guide", "how to use", "csv upload", "dark mode", "export", "settings", "history page"]
        ):
            return self._explain_app_features(model_info)

        if any(
            kw in text_lower
            for kw in ["model", "algorithm", "tf-idf", "tfidf", "logistic", "f1", "accuracy", "precision", "recall", "dataset", "trained"]
        ):
            return self._explain_model_details(model_info)

        # 5. Ask about a specific emotion by name
        mentioned_emotions = [
            emo for emo in Config.EMOTION_LABELS if re.search(rf"\b{re.escape(emo.lower())}\b", text_lower)
        ]
        if mentioned_emotions and any(
            kw in text_lower
            for kw in ["what is", "explain", "mean", "about", "how many", "how much", "count", "percent", "trend", "tell me", "show", "why"]
        ):
            return self._explain_specific_emotions(mentioned_emotions, analytics, model_info)

        # 6. Most common / top / dominant emotion
        if any(
            kw in text_lower
            for kw in ["most common", "top emotion", "frequent emotion", "dominant emotion", "highest emotion", "main emotion", "most detected"]
        ):
            return self._answer_top_emotion(analytics)

        # 7. UX improvement suggestions
        if any(
            kw in text_lower
            for kw in ["suggest", "recommend", "improve", "fix", "solution", "action plan", "what should we do", "priority"]
        ):
            return self._answer_suggestions(analytics)

        # 8. Common complaints / why unhappy / negative issues
        if any(
            kw in text_lower
            for kw in ["unhappy", "complaint", "issue", "problem", "bug", "crash", "negative", "dissatisf", "bad", "frustrat", "wrong", "hate", "worst", "pain point", "struggl"]
        ):
            return self._answer_complaints(analytics, records)

        # 9. Positive feedback questions
        if any(
            kw in text_lower
            for kw in ["happy", "positive", "love", "like", "praise", "good feedback", "what do users like", "strength"]
        ):
            return self._answer_positive_feedback(analytics, records)

        # 10. Trends over time / dates / history
        if any(
            kw in text_lower
            for kw in ["trend", "over time", "timeline", "date", "yesterday", "today", "recent", "history", "change over"]
        ):
            return self._answer_trends(analytics, records)

        # 11. Summary / overview / report
        if any(
            kw in text_lower
            for kw in ["summar", "overview", "report", "brief", "digest", "tell me everything", "insights"]
        ):
            return self._answer_summary(analytics)

        # 12. Dashboard statistics / counts / numbers
        if any(
            kw in text_lower
            for kw in ["stat", "how many", "total", "count", "number", "dashboard", "breakdown", "distribution", "neutral", "csv", "single"]
        ):
            return self._answer_dashboard_stats(analytics)

        # 13. Feature-specific question (Login, Payment, Design, Navigation, etc.)
        for feat in analytics.get("feature_counts", {}).keys():
            if feat.lower() in text_lower:
                return self._answer_feature_question(feat, analytics, records)

        # Fallback: helpful response grounded in live data
        if analytics["total_feedback"] == 0:
            return (
                "fallback_empty",
                "I currently operate in **Local Feedback Analytics** mode and there are no analyzed records in the database yet. "
                "Try analyzing a comment on **Analyze Feedback** or uploading a CSV file on **CSV Upload**, then ask me to summarize the results, explain emotions, or suggest UX improvements.",
                ["What can you do?", "How does this app work?", "Explain emotion probabilities"],
            )

        return (
            "fallback",
            f"I'm running in **Local Feedback Analytics** mode using your **{analytics['total_feedback']} stored record(s)**. "
            f"Quick snapshot: most common emotion is **{analytics['top_emotion']}**, top mentioned feature is **{analytics['top_feature']}**, "
            f"with **{analytics['positive_count']} positive**, **{analytics['negative_count']} negative**, and **{analytics['neutral_count']} neutral/other** entries.\n\n"
            "Try asking me:\n"
            "- \"Why are users unhappy?\"\n"
            "- \"Which emotion is most common?\"\n"
            "- \"Summarize my feedback\"\n"
            "- \"Suggest UX improvements\"\n"
            "- \"Explain emotion probability scores\"",
            self._default_suggestions(),
        )

    def _explain_context_prediction(
        self,
        analysis: Dict[str, Any],
        model_info: Dict[str, Any],
    ) -> tuple[str, str, List[str]]:
        interp = analysis.get("interpretation") or build_feedback_interpretation(analysis)
        primary = analysis.get("primary_emotion", "Neutral")
        prob = float(analysis.get("primary_probability", 0.0))
        thresholds = model_info.get("thresholds", {})
        detected = analysis.get("detected_emotions") or [primary]
        top_3 = list((analysis.get("probabilities") or {}).items())[:3]

        lines = [
            f"Here's an explanation of that analyzed feedback:",
            f"- **Primary Emotion:** {primary} (**{prob:.1f}%**) — {interp.get('confidence_label', '')}",
            f"- **Detected Emotions (threshold-matched):** {', '.join(detected)}",
        ]
        if top_3:
            scores_str = ", ".join(
                f"{e}: {float(p):.1f}% (threshold {int(round(thresholds.get(e, 0.5) * 100))}%)"
                for e, p in top_3
            )
            lines.append(f"- **Top 3 Probabilities:** {scores_str}")
        if interp.get("summary"):
            lines.append(f"\n{interp['summary']}")
        return (
            "context_explanation",
            "\n".join(lines),
            ["Explain emotion probability scores", "Why are users unhappy?", "Show dashboard statistics"],
        )

    def _explain_probabilities(
        self,
        model_info: Dict[str, Any],
        context_analysis: Optional[Dict[str, Any]],
    ) -> tuple[str, str, List[str]]:
        thresholds = model_info.get("thresholds", {})
        th_lines = [
            f"- **{emo}:** ≥ {int(round(val * 100))}%"
            for emo, val in thresholds.items()
        ]
        msg = (
            "Your trained multi-label model (`OneVsRestClassifier` with Logistic Regression and TF-IDF) assigns an **independent probability (0–100%)** to each of the 9 emotions, so probabilities do **not** have to sum to 100%.\n\n"
            "An emotion is marked as **detected** when its probability meets or exceeds its validation-tuned threshold from `emotion_thresholds.pkl`:\n"
            + "\n".join(th_lines)
            + "\n\n- **High probability (≥ 70%):** Strong linguistic match with the training data.\n"
            "- **Moderate (45–69%):** Meaningful signal, though mixed phrasing may reduce certainty.\n"
            "- **Low (< 45%):** Weak signal; rare classes like Anger (threshold 20%) have lower thresholds to improve recall."
        )
        if context_analysis:
            primary = context_analysis.get("primary_emotion")
            prob = context_analysis.get("primary_probability")
            if primary is not None and prob is not None:
                msg += f"\n\nIn your latest analysis, **{primary}** scored **{float(prob):.1f}%**."
        return (
            "explain_probabilities",
            msg,
            ["Which emotion is most common?", "Explain the ML model", "Summarize my analyzed feedback"],
        )

    def _explain_app_features(self, model_info: Dict[str, Any]) -> tuple[str, str, List[str]]:
        msg = (
            "Here's what you can do in **User Experience Feedback Analyzer**:\n\n"
            "- **Dashboard:** Live KPI cards (total, positive, negative, neutral, top emotion), emotional distribution, recent activity, and the interactive **Emotion Trends Over Time** line chart.\n"
            "- **Analyze Feedback:** Test any single comment with probability bars, Chart.js graph, feedback interpretation, and feature-to-emotion mapping.\n"
            "- **CSV Upload:** Drag and drop `.csv` files (up to 5 MB / 5,000 rows), auto-detect the feedback column, track progress, and download the analyzed CSV.\n"
            "- **Emotion Analytics:** Deep-dive bar, doughnut, stacked feature-wise charts, historical daily table, and UX complaints & recommendations.\n"
            "- **Feedback History:** Search and filter saved records by keyword, emotion, feature, source, and date range, inspect full details, or export CSV.\n"
            "- **UX Assistant (Me!):** Local analytics assistant answering questions using your actual SQLite database records.\n"
            "- **Settings:** Toggle Light/Dark mode, inspect ML model info (`" + model_info.get("model_file", "final_emotion_model.pkl") + "`), and manage history exports.\n\n"
            "*Note: I run locally using your database and model metadata — no external AI API is currently connected.*"
        )
        return "app_features", msg, self._default_suggestions()

    def _explain_model_details(self, model_info: Dict[str, Any]) -> tuple[str, str, List[str]]:
        ds = model_info.get("dataset", {})
        split = self.verified_metrics.get("split", {})
        msg = (
            "**Connected ML Pipeline (Verified Metadata):**\n"
            f"- **Model File:** `{model_info.get('model_file')}`\n"
            f"- **Vectorizer:** `{model_info.get('vectorizer_file')}` — {model_info.get('vectorizer')}\n"
            f"- **Thresholds File:** `{model_info.get('thresholds_file')}`\n"
            f"- **Algorithm:** {model_info.get('algorithm')}\n"
            f"- **Training Dataset:** {ds.get('total_samples', 0)} unique rows "
            f"(split: {split.get('train', 0)} train / {split.get('validation', 0)} val / {split.get('test', 0)} test)\n"
            f"- **Verified Test Scores:** Micro F1 = **{self.verified_metrics.get('micro_f1', 0):.3f}**, "
            f"Macro F1 = **{self.verified_metrics.get('macro_f1', 0):.3f}**, "
            f"Weighted F1 = **{self.verified_metrics.get('weighted_f1', 0):.3f}**\n\n"
            "Because rare classes like *Fear* and *Anger* have fewer labeled examples, their individual test F1 scores are lower than *Joy* or *Sadness*."
        )
        return (
            "model_details",
            msg,
            ["Explain emotion probability scores", "Show dashboard statistics", "Summarize my analyzed feedback"],
        )

    def _explain_specific_emotions(
        self,
        emotions: List[str],
        analytics: Dict[str, Any],
        model_info: Dict[str, Any],
    ) -> tuple[str, str, List[str]]:
        total = analytics["total_feedback"]
        counts = analytics["emotion_counts"]
        pcts = analytics["emotion_percentages"]
        thresholds = model_info.get("thresholds", {})
        lines = []
        for emo in emotions:
            desc = EMOTION_EXPLANATIONS.get(emo, "represents a distinct emotional signal.")
            th = int(round(thresholds.get(emo, 0.5) * 100))
            if total == 0:
                lines.append(f"- **{emo}** {desc} (Detection threshold: ≥ {th}%. No analyzed feedback records yet.)")
            else:
                lines.append(
                    f"- **{emo}** {desc} Detected in **{counts.get(emo, 0)} mention(s)** (**{pcts.get(emo, 0.0):.1f}%** of all emotion mentions; threshold: ≥ {th}%)."
                )
        return (
            "explain_emotion",
            "\n".join(lines),
            ["Which emotion is most common?", "Why are users unhappy?", "Explain emotion probability scores"],
        )

    def _answer_top_emotion(self, analytics: Dict[str, Any]) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "top_emotion_empty",
                "There are no analyzed feedback records in the database yet, so no top emotion can be determined. Analyze feedback or upload a CSV to get started!",
                ["What can you do?", "Explain the ML model"],
            )
        top = analytics["top_emotion"]
        cnt = analytics["emotion_counts"].get(top, 0)
        pct = analytics["emotion_percentages"].get(top, 0.0)
        top_3 = sorted(
            analytics["emotion_counts"].items(), key=lambda x: x[1], reverse=True
        )[:3]
        ranking = ", ".join(f"**{e}** ({c})" for e, c in top_3 if c > 0)
        msg = (
            f"The most frequently detected emotion in the available feedback is **{top}**, "
            f"appearing **{cnt} time(s)** (**{pct:.1f}%** of all detected emotion mentions across **{analytics['total_feedback']}** feedback records).\n\n"
            f"Top 3 detected emotions: {ranking}."
        )
        return (
            "top_emotion",
            msg,
            ["Why are users unhappy?", "Summarize my analyzed feedback", "Show emotion trends"],
        )

    def _answer_complaints(
        self, analytics: Dict[str, Any], records: List[Dict[str, Any]]
    ) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "complaints_empty",
                "No feedback has been analyzed yet, so there are no recorded user complaints in the database.",
                ["What can you do?", "Explain the ML model"],
            )

        neg_count = analytics["negative_count"]
        total = analytics["total_feedback"]
        issues = analytics.get("frequent_issues", [])

        if neg_count == 0 and not issues:
            return (
                "complaints_none",
                f"Good news! Out of **{total}** analyzed feedback record(s), none currently have a negative primary emotion (Sadness, Disgust, Anger, or Fear).",
                ["Summarize my analyzed feedback", "Show dashboard statistics"],
            )

        neg_pct = analytics["sentiment_percentages"]["negative"]
        lines = [
            f"Based on the available analyzed feedback, **{neg_count} of {total} record(s) ({neg_pct:.1f}%)** carry a negative primary emotion (Sadness, Disgust, Anger, or Fear)."
        ]
        if issues:
            lines.append("\n**Most affected UX areas:**")
            for issue in issues[:4]:
                lines.append(
                    f"- **{issue['feature']}** ({issue['priority']} priority): {issue['negative_count']}/{issue['total_mentions']} negative mentions ({issue['negative_rate']}%) — dominant negative emotion: **{issue['dominant_emotion']}**."
                )
                if issue.get("examples"):
                    lines.append(f"  *Example:* \"{issue['examples'][0]}\"")
        else:
            neg_recs = [r for r in records if r.get("primary_emotion") in NEGATIVE_EMOTIONS][:3]
            if neg_recs:
                lines.append("\n**Recent negative comments:**")
                for r in neg_recs:
                    snippet = r["feedback_text"][:120] + ("..." if len(r["feedback_text"]) > 120 else "")
                    lines.append(f"- ({r['primary_emotion']}) \"{snippet}\"")

        lines.append("\nAsk me **\"Suggest UX improvements\"** for actionable recommendations based on these issues.")
        return (
            "complaints",
            "\n".join(lines),
            ["Suggest UX improvements", "Which emotion is most common?", "Show dashboard statistics"],
        )

    def _answer_suggestions(self, analytics: Dict[str, Any]) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "suggestions_empty",
                "I need analyzed feedback data before recommending targeted UX improvements. Please analyze a comment or upload a CSV file first.",
                ["What can you do?", "Explain the ML model"],
            )

        suggestions = analytics.get("suggestions", [])
        lines = ["Based on your actual analyzed feedback data, here are prioritized **UX improvement suggestions**:\n"]
        for s in suggestions[:5]:
            affected = f" ({s['affected_count']} negative mention(s))" if s.get("affected_count") else ""
            lines.append(
                f"- **{s['feature']}** [{s['priority']} priority{affected}]: {s['recommendation']}"
            )
        return (
            "suggestions",
            "\n".join(lines),
            ["Why are users unhappy?", "Summarize my analyzed feedback", "Show emotion trends"],
        )

    def _answer_positive_feedback(
        self, analytics: Dict[str, Any], records: List[Dict[str, Any]]
    ) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "positive_empty",
                "No feedback has been analyzed yet, so there are no positive records to highlight.",
                ["What can you do?"],
            )

        pos_count = analytics["positive_count"]
        total = analytics["total_feedback"]
        pos_pct = analytics["sentiment_percentages"]["positive"]
        pos_recs = [r for r in records if r.get("primary_emotion") in POSITIVE_EMOTIONS][:3]

        lines = [
            f"Out of **{total}** analyzed feedback record(s), **{pos_count} ({pos_pct:.1f}%)** have a positive primary emotion (Joy or Trust)."
        ]
        if pos_recs:
            lines.append("\n**Recent positive examples:**")
            for r in pos_recs:
                snippet = r["feedback_text"][:120] + ("..." if len(r["feedback_text"]) > 120 else "")
                lines.append(f"- ({r['primary_emotion']}) \"{snippet}\"")
        return (
            "positive_feedback",
            "\n".join(lines),
            ["Why are users unhappy?", "Which emotion is most common?", "Show dashboard statistics"],
        )

    def _answer_trends(
        self, analytics: Dict[str, Any], _records: List[Dict[str, Any]]
    ) -> tuple[str, str, List[str]]:
        trends = analytics.get("trends", {})
        dates = trends.get("dates", [])
        if not dates:
            return (
                "trends_empty",
                "There are no timestamped feedback records in the database yet, so emotion trends cannot be plotted.",
                ["What can you do?"],
            )

        daily = trends.get("daily_sentiment", [])
        lines = [
            f"Your database currently contains real timestamped feedback across **{len(dates)} date(s)** (`{dates[0]}` to `{dates[-1]}`):\n"
        ]
        for day in daily[:5]:
            lines.append(
                f"- **{day['date']}**: {day['total']} record(s) — {day['positive']} positive, {day['negative']} negative, {day['neutral']} neutral/other (top emotion: **{day['top_emotion']}**)"
            )
        if len(dates) <= 2:
            lines.append("\n*Tip:* More historical dates will automatically appear in the **Emotion Trends Over Time** line graph as you analyze new feedback on future days. No synthetic dates are ever added.")
        return (
            "trends",
            "\n".join(lines),
            ["Show dashboard statistics", "Summarize my analyzed feedback", "Why are users unhappy?"],
        )

    def _answer_summary(self, analytics: Dict[str, Any]) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "summary_empty",
                "There are no analyzed feedback records yet. Start by submitting feedback on **Analyze Feedback** or uploading a CSV file on **CSV Upload**.",
                ["What can you do?", "Explain the ML model"],
            )

        total = analytics["total_feedback"]
        sp = analytics["sentiment_percentages"]
        issues = analytics.get("frequent_issues", [])
        top_issue = issues[0]["feature"] if issues else "None detected"
        trends = analytics.get("trends", {})
        dates = trends.get("dates", [])
        date_info = f"{dates[0]} to {dates[-1]}" if dates else "N/A"

        msg = (
            f"**Feedback Analysis Summary** (based on **{total}** real SQLite records):\n\n"
            f"- **Date Range:** {date_info} ({len(dates)} active date(s))\n"
            f"- **Sources:** {analytics['total_single_analyses']} single analysis, {analytics['total_csv_uploads']} CSV upload row(s)\n"
            f"- **Sentiment Split:** **{analytics['positive_count']} Positive ({sp['positive']:.1f}%)** · "
            f"**{analytics['negative_count']} Negative ({sp['negative']:.1f}%)** · "
            f"**{analytics['neutral_count']} Neutral/Other ({sp['neutral']:.1f}%)**\n"
            f"- **Most Common Emotion:** **{analytics['top_emotion']}**\n"
            f"- **Most Mentioned UX Area:** **{analytics['top_feature']}**\n"
            f"- **Top Complaint Area:** **{top_issue}**"
        )
        return (
            "summary",
            msg,
            ["Why are users unhappy?", "Suggest UX improvements", "Show emotion trends"],
        )

    def _answer_dashboard_stats(self, analytics: Dict[str, Any]) -> tuple[str, str, List[str]]:
        if analytics["total_feedback"] == 0:
            return (
                "stats_empty",
                "Dashboard statistics are currently all zero because no feedback records have been analyzed yet.",
                ["What can you do?"],
            )

        sp = analytics["sentiment_percentages"]
        counts = analytics["emotion_counts"]
        nonzero = ", ".join(f"{e}: **{c}**" for e, c in counts.items() if c > 0)
        msg = (
            "**Live Dashboard Statistics:**\n"
            f"- **Total Feedback Analyzed:** {analytics['total_feedback']} ({analytics['total_single_analyses']} single, {analytics['total_csv_uploads']} CSV)\n"
            f"- **Positive Feedback:** {analytics['positive_count']} ({sp['positive']:.1f}%) — *Joy, Trust*\n"
            f"- **Negative Feedback:** {analytics['negative_count']} ({sp['negative']:.1f}%) — *Sadness, Disgust, Anger, Fear*\n"
            f"- **Neutral / Other Feedback:** {analytics['neutral_count']} ({sp['neutral']:.1f}%) — *Neutral, Surprise, Anticipation*\n"
            f"- **Most Frequently Detected Emotion:** **{analytics['top_emotion']}**\n"
            f"- **Top Feature Mentioned:** **{analytics['top_feature']}**\n"
            f"- **All Emotion Mentions:** {nonzero}"
        )
        return (
            "dashboard_stats",
            msg,
            ["Summarize my analyzed feedback", "Why are users unhappy?", "Show emotion trends"],
        )

    def _answer_feature_question(
        self, feature: str, analytics: Dict[str, Any], _records: List[Dict[str, Any]]
    ) -> tuple[str, str, List[str]]:
        total_mentions = analytics["feature_counts"].get(feature, 0)
        matrix = analytics.get("feature_emotion_matrix", {}).get(feature, {})
        nonzero = [(e, c) for e, c in matrix.items() if c > 0]
        nonzero.sort(key=lambda x: x[1], reverse=True)
        breakdown = ", ".join(f"{e}: **{c}**" for e, c in nonzero) or "No emotion mentions yet"
        msg = (
            f"**{feature}** appears in **{total_mentions}** feature-emotion mention(s) across your analyzed feedback.\n"
            f"- **Emotion Breakdown:** {breakdown}"
        )
        matched_sugg = next(
            (s for s in analytics.get("suggestions", []) if s["feature"] == feature), None
        )
        if matched_sugg:
            msg += f"\n- **Recommended Action ({matched_sugg['priority']}):** {matched_sugg['recommendation']}"
        return (
            "feature_detail",
            msg,
            ["Why are users unhappy?", "Suggest UX improvements", "Show dashboard statistics"],
        )
