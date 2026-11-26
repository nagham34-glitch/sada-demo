from datetime import date

TOPICS = {
    "ضغط العمل": ("ضغط العمل", "ضغط الشغل", "المهام", "مسؤوليات", "ساعات طويلة"),
    "ضعف التواصل": ("التواصل", "الاجتماعات", "الأقسام"),
    "عدم التقدير": ("التقدير", "تقدر", "جهدي"),
    "التدريب والتطوير": ("التدريب", "التطوير", "الترقية", "التعلم"),
    "بيئة العمل": ("بيئة العمل", "الفريق", "الزملاء"),
}
ACTIONS = {
    "ضغط العمل": ("مراجعة توزيع المهام وتقليل ضغط العمل على الموظفين.", "high"),
    "ضعف التواصل": ("تحسين التواصل بين الإدارة والموظفين وعقد اجتماعات منظمة.", "medium"),
    "عدم التقدير": ("تقدير جهود الموظفين وتقديم ملاحظات إيجابية لهم.", "medium"),
    "التدريب والتطوير": ("توفير فرص تدريب وتطوير مهني للموظفين.", "medium"),
    "بيئة العمل": ("تحسين بيئة العمل وتعزيز التعاون بين أعضاء الفريق.", "low"),
}
NEGATIVE = ("ضغط", "تعب", "ما في راحة", "ضعف", "غير واضح", "غير عادل", "ساعات طويلة")
POSITIVE = ("ممتاز", "رائع", "جيد", "مرتاح", "تحسّن", "تحسن")


def build_report(messages):
    if len(messages) < 5:
        return None

    counts = {
        theme: sum(any(keyword in text for keyword in keywords) for text in messages)
        for theme, keywords in TOPICS.items()
    }
    ranked = sorted((topic for topic in counts if counts[topic]), key=counts.get, reverse=True)[:3]
    negative = sum(any(word in text for word in NEGATIVE) for text in messages)
    positive = sum(
        not any(word in text for word in NEGATIVE) and any(word in text for word in POSITIVE)
        for text in messages
    )
    pulse = round(50 + 50 * (positive - negative) / len(messages))
    sentiment = "negative" if negative > positive else "positive" if positive > negative else "neutral"
    risk = "low"
    if sentiment == "negative":
        risk = "high" if counts["ضغط العمل"] > 8 else "medium"

    summary = "شمل التقرير {} إجابات تجريبية.".format(len(messages))
    if ranked:
        summary += " أبرز المواضيع: {}.".format("، ".join(ranked))
    else:
        summary += " لم تظهر مواضيع من قائمة الموضوعات التجريبية."

    return {
        "version": "v1",
        "week": date.today().isoformat(),
        "summary": summary,
        "sentiment": sentiment,
        "sentiment_score": pulse / 100,
        "pulse_score": pulse,
        "turnover_risk": risk,
        "top_themes": [
            {"theme": topic, "count": counts[topic], "trend": "stable"} for topic in ranked
        ],
        "action_items": [
            {"action": ACTIONS[topic][0], "priority": ACTIONS[topic][1]} for topic in ranked
        ],
        "anonymous_quotes": [],
        "is_demo_data": True,
    }
