/**
 * Write guard for the SURVEY TAB (SKILL.md, "An toàn khi khảo sát"). Blocks, only in this tab, everything
 * that could change data on the server, and records what it blocked:
 *   - fetch / XMLHttpRequest with a method other than GET, HEAD, OPTIONS
 *   - navigator.sendBeacon, WebSocket.send
 *   - <form> submits whose method is not GET (submit event and form.submit())
 *   - window.confirm() answers "Hủy" (false), window.prompt() answers null
 * Reading keeps working: page loads, GET APIs, GET search forms, images, scripts.
 *
 * Install it BEFORE the page's own code runs, on every navigation of the survey tab. new_page has no
 * initScript, so open the tab on about:blank first, then:
 *   navigate_page { url, initScript: "(" + <content of this file> + ")();" }
 * Running it later with evaluate_script also works, but code that kept its own reference to fetch
 * earlier is not covered. Running it again returns the status (what was blocked) without reinstalling.
 * Not covered: GET links that change data (logout, "?action=delete"…): avoid them by the SKILL.md rules.
 * Reloading or leaving the page removes the guard: install it again.
 */
() => {
  if (window.__uikakashiGuard) return window.__uikakashiGuard.status();
  const SAFE = new Set(['GET', 'HEAD', 'OPTIONS']);
  const blocked = [];
  const installedAt = new Date().toISOString();
  const mode = document.readyState === 'loading' ? 'before-page-scripts' : 'after-load (fetch references kept by the page are not covered)';
  const note = (kind, method, target) => {
    let t = String(target == null ? '' : target);
    if (kind !== 'confirm' && kind !== 'prompt') t = t.split(/[?#]/)[0]; // URL path only: queries may carry tokens/PII
    t = t.slice(0, 200);
    blocked.push({ kind, method, target: t, at: new Date().toISOString() });
    if (blocked.length > 200) blocked.shift();
    console.warn(`[UIKakashi write-guard] blocked ${kind} ${method} ${t}`);
  };
  const REASON = 'Blocked by UIKakashi write-guard (read-only survey)';

  const origFetch = window.fetch;
  if (origFetch) {
    window.fetch = function guardedFetch(input, init) {
      const isRequest = typeof Request !== 'undefined' && input instanceof Request;
      const method = String((init && init.method) || (isRequest ? input.method : 'GET')).toUpperCase();
      if (!SAFE.has(method)) {
        note('fetch', method, isRequest ? input.url : input);
        return Promise.reject(new TypeError(REASON));
      }
      return origFetch.apply(this, arguments);
    };
  }

  const xhrOpen = XMLHttpRequest.prototype.open;
  const xhrSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function guardedOpen(method, url) {
    this.__uikakashiMethod = String(method || 'GET').toUpperCase();
    this.__uikakashiUrl = url;
    return xhrOpen.apply(this, arguments);
  };
  XMLHttpRequest.prototype.send = function guardedSend() {
    if (!SAFE.has(this.__uikakashiMethod || 'GET')) {
      note('xhr', this.__uikakashiMethod, this.__uikakashiUrl);
      // Fail like a network error so the page does not wait forever.
      setTimeout(() => {
        this.dispatchEvent(new ProgressEvent('error'));
        this.dispatchEvent(new ProgressEvent('loadend'));
      }, 0);
      return undefined;
    }
    return xhrSend.apply(this, arguments);
  };

  if (navigator.sendBeacon) {
    navigator.sendBeacon = function guardedBeacon(url) {
      note('beacon', 'POST', url);
      return false;
    };
  }

  if (window.WebSocket) {
    WebSocket.prototype.send = function guardedWsSend() {
      note('websocket', 'SEND', this.url);
    };
  }

  const formMethod = (form, submitter) => String(
    (submitter && submitter.getAttribute && submitter.getAttribute('formmethod')) || form.getAttribute('method') || 'GET',
  ).toUpperCase();
  window.addEventListener('submit', (e) => {
    const m = formMethod(e.target, e.submitter);
    if (m !== 'GET' && m !== 'DIALOG') {
      e.preventDefault();
      e.stopImmediatePropagation();
      note('form', m, e.target.action);
    }
  }, true);
  const formSubmit = HTMLFormElement.prototype.submit;
  HTMLFormElement.prototype.submit = function guardedSubmit() {
    const m = formMethod(this);
    if (m !== 'GET' && m !== 'DIALOG') {
      note('form.submit', m, this.action);
      return undefined;
    }
    return formSubmit.apply(this, arguments);
  };

  window.confirm = (message) => {
    note('confirm', '-', String(message || '').slice(0, 120));
    return false;
  };
  window.prompt = (message) => {
    note('prompt', '-', String(message || '').slice(0, 120));
    return null;
  };

  const status = () => ({
    active: true,
    mode,
    installedAt,
    url: location.origin + location.pathname,
    blockedCount: blocked.length,
    blocked: blocked.slice(-20),
    hint: blocked.length
      ? 'Mỗi mục bị chặn là một thao tác GHI dữ liệu: không thử lại, ghi vào study.md như một business rule quan sát được.'
      : 'Chưa chặn thao tác ghi nào.',
  });
  Object.defineProperty(window, '__uikakashiGuard', { value: { status }, configurable: false });
  return status();
}
