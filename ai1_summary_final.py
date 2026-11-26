import json
import logging
import os
import re
import shutil
import subprocess


SENSITIVE_WORDS = [
    "سارة", "أحمد", "محمد", "علي", "فاطمة", "رانيا", "أنور", "آية",
    "غزة", "تعز", "صنعاء", "عدن", "القاهرة",
    "مديري", "مديرتي", "اسمي"
]


def clean_message(msg: str) -> str:
    cleaned = msg.strip()
    for word in SENSITIVE_WORDS:
        cleaned = re.sub(rf"\b{re.escape(word)}\b", "", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()


def has_sensitive_leak(text: str) -> bool:
    for word in SENSITIVE_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", text, flags=re.IGNORECASE):
            return True
    return False


AI1_SYSTEM_PROMPT = """
أنت وحدة «ذكاء اصطناعي 1» المتخصصة في تلخيص رسائل الفريق وقياس المزاج العام في نظام «صدى».

المدخلات مؤشرات مجمعة من رسائل تجريبية. كل سطر يصف إحصاءً ولا يمثل رسالة فردية.

المطلوب بدقة:
1. حلّل مجموعة الرسائل كصورة جماعية مجهولة الهوية بدون ذكر أي أسماء أو مدن أو إشارات شخصية أو قول "موظف قال".
2. حدد المزاج العام (sentiment) بدقة ضمن: "إيجابي" أو "محايد" أو "سلبي".
3. أعطِ درجة مزاج رقمية (sentiment_score) من 0 إلى 100 تعبر عن الإيجابية العامة للرسائل.
4. اكتب ملخصاً عربياً (summary_ar) واضحاً، قصيراً، ومباشراً (من جملتين قصيرتين كحد أقصى).

أخرج النتيجة بصيغة JSON فقط بهذا الشكل:
{
  "sentiment": "إيجابي أو محايد أو سلبي",
  "sentiment_score": 0,
  "summary_ar": "ملخص عربي قصير وواضح."
}
"""

MODELS = ("gemini-3.1-flash-lite", "gemini-3.8-flash")
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/"
KEY_ERRORS = {"API_KEY_INVALID", "API_KEY_SERVICE_BLOCKED", "PERMISSION_DENIED"}
LOG = logging.getLogger(__name__)


def request_summary(curl, model, key, payload):
    # Pass the credential via stdin so it stays out of command-line arguments.
    config = "header = " + json.dumps("x-goog-api-key: " + key) + "\n"
    config += "data = " + json.dumps(json.dumps(payload)) + "\n"
    process = subprocess.run(
        [curl, "--disable", "--silent", "--show-error", "--max-time", "20",
         "--config", "-", "--header", "Content-Type: application/json",
         "--write-out", "\n%{http_code}", API_URL + model + ":generateContent"],
        input=config.encode("ascii"), capture_output=True, timeout=22,
    )
    if process.returncode:
        return 0, "CURL_{}".format(process.returncode), None

    body, _, code = process.stdout.rpartition(b"\n")
    status = int(code)
    try:
        result = json.loads(body)
    except (ValueError, UnicodeError):
        return status, "NON_JSON_RESPONSE", None

    if status == 200:
        try:
            parts = result["candidates"][0]["content"]["parts"]
            result = json.loads("".join(
                part.get("text", "") for part in parts if not part.get("thought")
            ))
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return status, "INVALID_SUMMARY", None
        return status, "OK", result

    error = result.get("error", {}) if isinstance(result, dict) else {}
    reasons = [
        detail.get("reason") for detail in error.get("details", [])
        if isinstance(detail, dict) and detail.get("reason")
    ]
    reason = (reasons or [error.get("status") or "REQUEST_FAILED"])[0]
    if not isinstance(reason, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", reason):
        reason = "REQUEST_FAILED"
    return status, reason, None


def ai1_summarize_20(messages):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not re.fullmatch(r"(?:AQ\.|AIza)[A-Za-z0-9_.-]+", key):
        LOG.warning("Gemini DIAG: KEY_FORMAT")
        raise ValueError("Invalid Gemini key format")

    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        LOG.warning("Gemini DIAG: CURL_NOT_FOUND")
        raise RuntimeError("curl is unavailable")

    indicators = [line for line in map(clean_message, messages) if line]
    payload = {
        "systemInstruction": {"parts": [{"text": AI1_SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": "\n".join(indicators)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    for model in MODELS:
        try:
            status, reason, result = request_summary(curl, model, key, payload)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            status, reason, result = 0, "CONNECTION_ERROR", None

        if isinstance(result, dict):
            summary = result.get("summary_ar")
            mood = result.get("sentiment")
            score = result.get("sentiment_score")
            if (isinstance(summary, str) and summary.strip() and
                    mood in ("إيجابي", "محايد", "سلبي") and
                    type(score) is int and 0 <= score <= 100):
                if has_sensitive_leak(summary):
                    summary = "تُظهر المؤشرات المجمعة ملاحظات عامة حول سير العمل."
                return {
                    "summary_ar": summary.strip(), "sentiment": mood,
                    "sentiment_score": score, "messages_count": len(indicators),
                }
            reason = "INVALID_SUMMARY"

        LOG.warning("Gemini DIAG: %s %s %s", model, status, reason)
        if status in (401, 403) or reason in KEY_ERRORS:
            break

    raise RuntimeError("Gemini summary unavailable")
