import logging
import os
from functools import lru_cache
from threading import Lock

MOODS = {"إيجابي": "positive", "محايد": "neutral", "سلبي": "negative"}
summary_lock = Lock()


@lru_cache(maxsize=16)
def summarize_metrics(lines):
    from ai1_summary_final import ai1_summarize_20

    result = ai1_summarize_20(list(lines))
    return result["summary_ar"], MOODS[result["sentiment"]], result["sentiment_score"] / 100


def add_gemini_summary(report, response_count):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key or key == "ضع المفتاح هنا":
        return "local"

    lines = [
        "عدد الإجابات التجريبية: {}".format(response_count),
        "المزاج حسب التحليل المحلي: {}".format(report["sentiment"]),
        "مؤشر النبض من 100: {}".format(report["pulse_score"]),
    ]
    lines.extend(
        "موضوع {}: ظهر في {} إجابات".format(topic["theme"], topic["count"])
        for topic in report["top_themes"]
    )

    try:
        with summary_lock:
            summary, mood, score = summarize_metrics(tuple(lines))
    except Exception as error:
        logging.warning("Gemini summary unavailable (%s); using local summary.", type(error).__name__)
        return "fallback"
    report.update(summary=summary, sentiment=mood, sentiment_score=score)
    return "gemini"
