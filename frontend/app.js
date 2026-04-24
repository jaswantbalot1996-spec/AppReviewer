const qs = id => document.getElementById(id);
const toastEl = qs('toast');
const statusEl = qs('status');

function showToast(message, kind = 'info', timeout = 4000) {
  toastEl.textContent = message;
  toastEl.style.background = kind === 'error' ? '#b91c1c' : '#111827';
  toastEl.classList.add('show');
  toastEl.setAttribute('aria-hidden', 'false');
  setTimeout(() => {
    toastEl.classList.remove('show');
    toastEl.setAttribute('aria-hidden', 'true');
  }, timeout);
}

async function callApi(path, onProgressText) {
  statusEl.textContent = onProgressText || 'Running...';
  try {
    const res = await fetch(path, {method: 'POST', headers: {'Accept': 'application/json'}});
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`${res.status} ${res.statusText}: ${txt}`);
    }
    // try JSON then text
    let body;
    try { body = await res.json(); } catch { body = await res.text(); }
    return {ok:true, body};
  } catch (err) {
    return {ok:false, error: err.message};
  } finally {
    statusEl.textContent = '';
  }
}

function setBusy(btn, busy){
  if (busy) {
    btn.setAttribute('aria-busy', 'true');
    btn.disabled = true;
  } else {
    btn.removeAttribute('aria-busy');
    btn.disabled = false;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const btnRun = qs('btn-run');
  const btnDiag = qs('btn-diagnose');

  btnRun.addEventListener('click', async () => {
    setBusy(btnRun, true);
    showToast('Running weekly review — this may take a moment');
    // single combined endpoint expected: /api/run_weekly
    const r = await callApi('/api/run_weekly', 'Running weekly review...');
    setBusy(btnRun, false);
    if (r.ok) {
      const emailSent = r.body && (r.body.email_sent === true || r.body.email_sent === 'True');
      const emailTo = r.body && r.body.email_to;
      if (emailSent) {
        showToast(`Weekly review completed — email sent to ${emailTo || 'recipient'}`, 'info');
      } else {
        showToast('Weekly review completed (email not sent)', 'info');
      }
      if (r.body && r.body.download_url) window.open(r.body.download_url, '_blank');
    } else {
      showToast('Failed to run weekly review: ' + r.error, 'error');
    }
  });

  if (btnDiag) {
    btnDiag.addEventListener('click', async () => {
      setBusy(btnDiag, true);
      const r = await callApi('/api/diag', 'Gathering server env...');
      setBusy(btnDiag, false);
      if (r.ok) {
        const info = r.body || {};
        const lines = [];
        lines.push(`SEND_EMAIL=${info.SEND_EMAIL}`);
        lines.push(`SMTP_USER=${info.SMTP_USER ? '[set]' : '[missing]'}`);
        lines.push(`FROM_ADDR=${info.FROM_ADDR ? '[set]' : '[missing]'}`);
        lines.push(`RECIPIENT=${info.RECIPIENT ? info.RECIPIENT : '[missing]'}`);
        showToast(lines.join(' | '), 'info', 8000);
        console.log('Server diag:', info);
      } else {
        showToast('Diag failed: ' + r.error, 'error');
      }
    });
  }
});
