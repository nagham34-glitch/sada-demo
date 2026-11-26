const form = document.querySelector('[data-purpose="feedback-form"]');
const note = form.querySelector('textarea');
const statusLine = document.getElementById('feedback-status');
const sessionKey = 'sada-demo-messages';

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const message = note.value.trim();

  if (!message) {
    statusLine.textContent = 'اكتبي ملاحظتك أولًا.';
    note.focus();
    return;
  }

  if (message.length > 1000) {
    statusLine.textContent = 'الملاحظة لازم تكون ١٠٠٠ حرف أو أقل.';
    return;
  }

  try {
    const messages = JSON.parse(sessionStorage.getItem(sessionKey) || '[]');
    messages.push(message);
    sessionStorage.setItem(sessionKey, JSON.stringify(messages));
    note.value = '';
    note.dispatchEvent(new Event('input'));
    statusLine.textContent = 'تم، شكراً، صوتك وصل صدى';
  } catch {
    statusLine.textContent = 'تعذّر حفظ الملاحظة في جلسة التجربة.';
  }
});
