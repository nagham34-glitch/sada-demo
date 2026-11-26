const form = document.querySelector('[data-purpose="feedback-form"]');
const note = form.querySelector('textarea');
const sendButton = form.querySelector('button[type="submit"]');
const statusLine = document.getElementById('feedback-status');

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = note.value.trim();
  if (!message) {
    statusLine.textContent = 'اكتبي ملاحظتك أولًا.';
    note.focus();
    return;
  }

  sendButton.disabled = true;
  note.readOnly = true;
  statusLine.textContent = 'جارٍ الإرسال…';
  try {
    const response = await fetch('/api/v1/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });
    if (response.status !== 201) throw new Error('Could not save message');
    note.value = '';
    note.dispatchEvent(new Event('input'));
    statusLine.textContent = 'تم، شكراً، صوتك وصل صدى';
  } catch {
    statusLine.textContent = 'تعذّر إرسال الملاحظة. جرّبي مرة أخرى.';
  } finally {
    sendButton.disabled = false;
    note.readOnly = false;
  }
});
