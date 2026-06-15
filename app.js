/* ── State ─────────────────────────────────────────────────────────── */
let currentShortURL = '';

/* ── DOM Refs ──────────────────────────────────────────────────────── */
const urlInput      = document.getElementById('urlInput');
const shortenBtn    = document.getElementById('shortenBtn');
const notification  = document.getElementById('notification');
const resultSection = document.getElementById('resultSection');
const shortUrlLink  = document.getElementById('shortUrlLink');
const originalUrl   = document.getElementById('originalUrl');
const qrImage       = document.getElementById('qrImage');
const qrDownload    = document.getElementById('qrDownload');

/* ── Helpers ───────────────────────────────────────────────────────── */
function showNotification(message, type = 'error') {
  notification.textContent = message;
  notification.className = `notification ${type}`;
  setTimeout(() => { notification.className = 'notification hidden'; }, 4000);
}

/* ── Core Actions ──────────────────────────────────────────────────── */
async function shortenURL() {
  const url = urlInput.value.trim();
  if (!url) {
    showNotification('Please enter a URL first.', 'error');
    urlInput.focus();
    return;
  }

  shortenBtn.classList.add('loading');
  shortenBtn.disabled = true;

  try {
    const res = await fetch('/api/shorten', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });

    const data = await res.json();

    if (res.ok) {
      displayResult(data);
    } else {
      showNotification(data.detail || 'Something went wrong.', 'error');
    }
  } catch (err) {
    showNotification('Could not reach the server. Is it running?', 'error');
  } finally {
    shortenBtn.classList.remove('loading');
    shortenBtn.disabled = false;
  }
}

function displayResult(data) {
  currentShortURL = data.short_url;
  shortUrlLink.href = data.short_url;
  shortUrlLink.textContent = data.short_url;
  originalUrl.href = data.long_url;
  originalUrl.textContent = data.long_url;
  qrImage.src = data.qr_url;
  qrDownload.href = data.qr_url;

  document.getElementById('heroSection').classList.add('hidden');
  resultSection.classList.remove('hidden');

  const copyBtn = document.querySelector('.copy-btn');
  copyBtn.classList.remove('copied');
  document.getElementById('copyLabel').textContent = 'Copy';
}

function resetForm() {
  urlInput.value = '';
  notification.className = 'notification hidden';
  resultSection.classList.add('hidden');
  document.getElementById('heroSection').classList.remove('hidden');
  urlInput.focus();
}

async function copyURL() {
  if (!currentShortURL) return;
  const copyBtn = document.querySelector('.copy-btn');
  const copyLabel = document.getElementById('copyLabel');

  try {
    await navigator.clipboard.writeText(currentShortURL);
  } catch {
    const tmp = document.createElement('input');
    tmp.value = currentShortURL;
    document.body.appendChild(tmp);
    tmp.select();
    document.execCommand('copy');
    document.body.removeChild(tmp);
  }

  copyBtn.classList.add('copied');
  copyLabel.textContent = 'Copied!';
  setTimeout(() => {
    copyBtn.classList.remove('copied');
    copyLabel.textContent = 'Copy';
  }, 2000);
}

/* ── Keyboard ──────────────────────────────────────────────────────── */
urlInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') shortenURL();
});

/* ── Init ──────────────────────────────────────────────────────────── */
urlInput.focus();
