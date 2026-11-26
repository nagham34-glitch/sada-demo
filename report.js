const riskLabels = { low: 'منخفض', medium: 'متوسط', high: 'مرتفع' };
const trendLabels = { stable: '= مستقر', up: '↑ ارتفاع', down: '↓ انخفاض' };
const priorityBadges = {
  high: { label: 'أولوية عالية', colors: ['bg-rose-100', 'text-rose-800'] },
  medium: { label: 'أولوية متوسطة', colors: ['bg-amber-100', 'text-amber-900'] },
  low: { label: 'أولوية منخفضة', colors: ['bg-emerald-100', 'text-emerald-800'] },
};

function setText(selector, value) {
  document.querySelector(selector).textContent = value;
}

function renderReport(report) {
  if (report.version !== 'v1' || report.is_demo_data !== true ||
      !/^\d{4}-\d{2}-\d{2}$/.test(report.week) ||
      !Number.isFinite(report.pulse_score) ||
      report.pulse_score < 0 || report.pulse_score > 100 ||
      !Object.hasOwn(riskLabels, report.turnover_risk) ||
      typeof report.summary !== 'string' ||
      !Array.isArray(report.top_themes) || !Array.isArray(report.action_items) ||
      !Array.isArray(report.anonymous_quotes)) {
    throw new Error('Unsupported demo report');
  }

  const week = new Intl.DateTimeFormat('ar', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
    numberingSystem: 'latn',
  }).format(new Date(report.week + 'T00:00:00Z'));

  setText('#report-week', 'أسبوع ' + week);
  setText('#report-summary', report.summary);
  setText('#report-pulse', report.pulse_score);
  document.querySelector('.conic-meter').style.setProperty('--pulse', report.pulse_score + '%');
  setText('#report-risk', riskLabels[report.turnover_risk]);
  document.querySelector('[data-purpose="turnover-risk-card"]').dataset.risk = report.turnover_risk;

  document.querySelectorAll('[data-topic]').forEach((row, index) => {
    const topic = report.top_themes[index];
    row.hidden = !topic;
    if (!topic) return;
    row.querySelector('[data-count]').textContent = topic.count;
    row.querySelector('[data-theme]').textContent = topic.theme;
    row.querySelector('[data-trend]').textContent = trendLabels[topic.trend] ?? '—';
  });

  document.querySelectorAll('[data-action-row]').forEach((row, index) => {
    const item = report.action_items[index];
    row.hidden = !item;
    if (!item) return;
    const badge = row.querySelector('[data-priority]');
    const { label, colors } = priorityBadges[item.priority];
    badge.classList.remove(...Object.values(priorityBadges).flatMap(({ colors }) => colors));
    badge.classList.add(...colors);
    badge.textContent = label;
    row.querySelector('[data-action-text]').textContent = item.action;
  });

  document.querySelector('[data-purpose="key-topics-list"] h2').textContent =
    'أبرز المواضيع (' + report.top_themes.length + ')';
  document.querySelector('[data-purpose="suggested-actions"] h2').textContent =
    'الإجراءات المقترحة (' + report.action_items.length + ')';
  const quotes = document.querySelector('#report-quotes');
  const quoteTemplate = quotes.firstElementChild.cloneNode(true);
  quotes.replaceChildren();
  for (const text of report.anonymous_quotes) {
    if (typeof text !== 'string' || !text.trim()) continue;
    const quote = quoteTemplate.cloneNode(true);
    quote.querySelector('blockquote').textContent = text;
    quotes.append(quote);
  }
  document.querySelector('[data-purpose="team-quotes"]').hidden = !quotes.children.length;
}

async function loadReport() {
  try {
    const messages = JSON.parse(sessionStorage.getItem('sada-demo-messages') || '[]');
    if (!Array.isArray(messages)) throw new Error('Invalid demo session');
    if (messages.length < 5) {
      setText('#report-status', 'التقرير يظهر بعد ٥ ملاحظات في نفس التبويب. العدد المتبقي: ' + (5 - messages.length));
      return;
    }

    const response = await fetch('/api/v1/summarize', {
      method: 'POST',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages }),
    });
    if (response.status === 503) {
      setText('#report-status', 'تعذّر تحليل الملاحظات الآن. حدّثي الصفحة للمحاولة مرة أخرى.');
      return;
    }
    if (!response.ok) throw new Error('Report unavailable');
    const report = await response.json();
    if (report.status === 'insufficient_responses') {
      setText('#report-status', 'التقرير يظهر بعد ٥ إجابات تجريبية. العدد المتبقي: ' + report.remaining);
      return;
    }
    renderReport(report);
    const source = response.headers.get('X-Sada-Summary');
    const summarySources = {
           gemini: 'الملخص والمواضيع: تحليل Gemini للملاحظات التجريبية',
      fallback: 'الملخص: تحليل محلي تجريبي · تعذّر الاتصال بـ Gemini',
      local: 'الملخص: تحليل محلي تجريبي',
    };
    setText('#summary-source', summarySources[source] ?? summarySources.local);
    document.querySelector('#report-content').hidden = false;
    document.querySelector('#report-status').hidden = true;
  } catch (error) {
    setText('#report-status', 'تعذّر تحميل التقرير التجريبي. حدّثي الصفحة للمحاولة مرة أخرى.');
    console.error(error);
  }
}

loadReport();
