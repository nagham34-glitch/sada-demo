const form = document.querySelector('[data-purpose="feedback-form"]');
const note = form.querySelector('textarea');
const statusLine = document.getElementById('feedback-status');
const countLine = document.getElementById('demo-count');
const reportLink = document.getElementById('open-demo-report');
const resetButton = document.getElementById('reset-demo');
const sessionKey = 'sada-demo-messages';

function readMessages() {
  const messages = JSON.parse(sessionStorage.getItem(sessionKey) || '[]');
  if (!Array.isArray(messages)) throw new Error('Invalid demo session');
  return messages;
}

function updateProgress(count) {
  const remaining = Math.max(0, 5 - count);
  countLine.textContent = remaining
    ? 'ملاحظات هذه التجربة: ' + count + ' · المتبقي للتقرير: ' + remaining
    : 'ملاحظات هذه التجربة: ' + count + ' · التقرير جاهز';
  reportLink.hidden = remaining > 0;
  resetButton.hidden = count === 0;
}

try {
  updateProgress(readMessages().length);
} catch {
  statusLine.textContent = 'تعذّر قراءة جلسة التجربة في هذا المتصفح.';
}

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
    const messages = readMessages();
    messages.push(message);
    sessionStorage.setItem(sessionKey, JSON.stringify(messages));
    note.value = '';
    note.dispatchEvent(new Event('input'));
    statusLine.textContent = 'تم، شكراً، صوتك وصل صدى';
    updateProgress(messages.length);
  } catch {
    statusLine.textContent = 'تعذّر حفظ الملاحظة في جلسة التجربة.';
  }
});

resetButton.addEventListener('click', () => {
  if (!window.confirm('هل تريدين مسح الملاحظات التجريبية في هذا التبويب والبدء من الصفر؟')) return;
  try {
    sessionStorage.removeItem(sessionKey);
    note.value = '';
    note.dispatchEvent(new Event('input'));
    updateProgress(0);
    statusLine.textContent = 'بدأت تجربة جديدة.';
    note.focus();
  } catch {
    statusLine.textContent = 'تعذّر بدء جلسة جديدة في هذا المتصفح.';
  }
});
