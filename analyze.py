import re
from datetime import date

ARABIC_MARKS = re.compile(r"[\u064b-\u065f\u0670ـ]")
ARABIC_LETTERS = str.maketrans("أإآٱىؤئة", "اااايويه")


def normalize(text):
    text = ARABIC_MARKS.sub("", text).translate(ARABIC_LETTERS)
    return " ".join(re.findall(r"[\u0621-\u064a]+", text))


# Match known Arabic word forms and phrases, including common colloquial forms.
# A bound word match avoids interpreting "العمل" in "بيئة العمل" as workload.
def match_words(terms):
    alternatives = "|".join(re.escape(normalize(term)) for term in terms)
    return re.compile(r"(?<!\S)(?:[وفبكل]{0,2})?(?:" + alternatives + r")(?!\S)")


TOPICS = (
    ("التحرش والسلوك غير اللائق",
     ("تحرش", "التحرش", "يتحرش", "بيتحرش", "مضايقات", "المضايقات", "مضايقة",
      "تنمر", "التنمر", "تهديد", "التهديد", "إهانة", "يهينني", "إساءة", "يصرخ"),
     "توفير قناة بلاغات سرية وآمنة ومسار مستقل لمراجعة البلاغات وحماية مقدميها.", "high"),
    ("سرقة الأفكار ونسب الإنجازات",
     ("سرقة الأفكار", "يسرق الأفكار", "بيسرق الأفكار", "سرق فكرتي", "يسرق فكرتي",
      "بيسرق أفكاري", "ينسب أفكاري", "نسب فكرتي", "نسب الفكرة", "ينسب أفكارنا",
      "ينسب الفكرة لنفسه", "ينسب العمل لنفسه", "ينسب الإنجاز لنفسه", "أخذ فكرتي",
      "أخذ أفكاري", "سرقة الإنجازات", "سرق أفكاري", "يسرق أفكاري", "يأخذ أفكاري",
      "بياخد افكاري", "ينسب شغلي", "نسب الإنجاز", "ينسب مجهودي"),
     "توثيق مصادر الأفكار والمساهمات ومراجعة البلاغات عن نسب الإنجازات بسرية.", "high"),
    ("ضعف إتاحة التعبير والمشاركة",
     ("لا أستطيع التعبير", "لا يمكنني التعبير", "ما أقدر أعبر", "ما بقدر أعبر",
      "ما بنقدر نعبر", "ما بخلينا نحكي", "ما بخليني احكي", "ما بعبر",
      "ما بيسمع رأيي", "ما بيسمع لنا", "ما في تعبير", "مفش تعبير",
      "حرية التعبير", "الخوف من الكلام", "خايف أحكي", "لا يسمع رأيي",
      "لا يسمع اقتراحاتنا", "المدير يتجاهل", "التعبير عن رأيي", "يتجاهل رأيي",
      "تجاهل رأيي", "ما في مساحة للتعبير", "ما يعبرني", "ما بعبرني",
      "لا يسمح لنا بالتعبير", "لا يسمح لي بالكلام", "محدش بيسمعنا"),
     "فتح قناة آمنة لاقتراحات الفريق ومتابعتها دوريًا مع توضيح ما اتخذ بشأنها.", "medium"),
    ("ضغط العمل",
     ("ضغط العمل", "ضغط الشغل", "كثرة المهام", "المهام كثيرة", "مهام كثيرة",
      "ساعات طويلة", "ساعات إضافية", "ساعات اضافية", "توزيع المهام",
      "العمل الإضافي", "عبء العمل", "زيادة المهام", "الشغل كثير", "الشغل كتير",
      "ما في وقت للراحة", "لا يوجد وقت للراحة"),
     "مراجعة توزيع المهام وتقليل ضغط العمل على الموظفين.", "high"),
    ("ضعف التواصل",
     ("التواصل", "ضعف التواصل", "سوء التواصل", "الاجتماعات", "ضعف التنسيق",
      "التنسيق بين الأقسام", "التعليمات غير واضحة", "المهام غير واضحة"),
     "تحسين التواصل بين الإدارة والموظفين وتوضيح قنوات التنسيق.", "medium"),
    ("عدم التقدير",
     ("عدم التقدير", "غياب التقدير", "التقدير", "ما في تقدير", "لا يوجد تقدير",
      "لا أحد يقدر جهدي", "محد يقدر جهدي", "ما في قيمة", "مفش قيمة", "عدم الإنصاف",
      "تجاهل جهدي", "ما يقدر جهدي", "ما بقدروا شغلنا", "التهميش"),
     "وضع معايير واضحة لتقدير المساهمات ومناقشة الإنصاف مع الفريق.", "medium"),
    ("التدريب والتطوير",
     ("التدريب", "تدريب", "التطوير", "تطوير", "الترقية", "ترقيات", "فرص التعلم"),
     "تحديد احتياجات التدريب وخطة تطوير مهني للفريق.", "medium"),
    ("شبهات سرقة أو احتيال",
     ("سرقة", "السرقة", "نصب", "النصب", "احتيال", "الاحتيال"),
     "توفير مسار لمراجعة شبهات السرقة أو الاحتيال بسرية مع توثيق البلاغات.", "high"),
    ("بيئة العمل",
     ("بيئة العمل", "التعاون", "الزملاء", "المكتب", "المعدات", "الضوضاء"),
     "مراجعة ملاحظات بيئة العمل وتعزيز التعاون ومعالجة العوائق المذكورة.", "low"),
)

CLASSIFIERS = [(theme, match_words(terms), action, priority)
               for theme, terms, action, priority in TOPICS]
NEGATIVE = match_words(("ضغط", "تعب", "ضعف", "سيء", "سيئة", "غير واضح", "غير عادل",
                        "غير واضحة", "لا أستطيع", "مشكلة", "مشاكل", "خايف",
                        "ساعات طويلة", "ما في راحة", "ما بقدر", "متعب", "متضايق") +
                       TOPICS[0][1] + TOPICS[1][1] + TOPICS[2][1] + TOPICS[7][1] +
                       ("عدم التقدير", "غياب التقدير", "ما في تقدير", "التهميش"))
POSITIVE = match_words(("ممتاز", "ممتازة", "رائع", "رائعة", "جيد", "جيدة",
                        "مرتاح", "تحسن", "تحسنت", "إيجابي", "مريح"))
PRIORITIES = {"high": 0, "medium": 1, "low": 2}
OTHER = "ملاحظات تحتاج مراجعة"


def build_report(messages):
    if len(messages) < 5:
        return None

    counts = dict.fromkeys((theme for theme, *_ in CLASSIFIERS), 0)
    negative = positive = unmatched = 0
    for message in messages:
        text = normalize(message)
        matches = [theme for theme, pattern, _, _ in CLASSIFIERS if pattern.search(text)]
        if "سرقة الأفكار ونسب الإنجازات" in matches:
            matches = [theme for theme in matches if theme != "شبهات سرقة أو احتيال"]
        for theme in matches:
            counts[theme] += 1
        if not matches:
            unmatched += 1
        if NEGATIVE.search(text):
            negative += 1
        elif POSITIVE.search(text):
            positive += 1

    ranked = sorted(
        (entry for entry in CLASSIFIERS if counts[entry[0]]),
        key=lambda entry: (-counts[entry[0]], PRIORITIES[entry[3]]),
    )[:3]
    themes = [{"theme": theme, "count": counts[theme], "trend": "stable"}
              for theme, *_ in ranked]
    actions = [{"action": action, "priority": priority}
               for _, _, action, priority in ranked]
    if unmatched and len(themes) < 3:
        themes.append({"theme": OTHER, "count": unmatched, "trend": "stable"})
        actions.append({
            "action": "مراجعة الملاحظات غير المصنّفة ضمن التجربة وتحديد ما يستدعي المتابعة.",
            "priority": "medium",
        })
    actions.sort(key=lambda item: PRIORITIES[item["priority"]])

    count = len(messages)
    pulse = round(50 + 50 * (positive - negative) / count)
    sentiment = "negative" if negative > positive else "positive" if positive > negative else "neutral"
    risk = "low"
    if sentiment == "negative":
        risk = "high" if counts["ضغط العمل"] > 8 else "medium"

    summary = f"شمل التقرير {count} ملاحظات تجريبية."
    if ranked:
        summary += " أبرز المواضيع: " + "، ".join(entry[0] for entry in ranked) + "."
    if unmatched:
        summary += f" لم يُحدّد موضوع لـ {unmatched} من الملاحظات ضمن التصنيفات الحالية."

    return {
        "version": "v1",
        "week": date.today().isoformat(),
        "summary": summary,
        "sentiment": sentiment,
        "sentiment_score": pulse / 100,
        "pulse_score": pulse,
        "turnover_risk": risk,
        "top_themes": themes,
        "action_items": actions,
        "anonymous_quotes": [],
        "is_demo_data": True,
    }
