// Runs references/write-guard.js against a minimal fake browser and prints what reached the "network".
// Used by test_skill.py (WriteGuardTest); run directly with: node tests/write_guard_harness.js
'use strict';
const fs = require('fs');
const path = require('path');

const sent = []; // what the page managed to send
const listeners = {};

class FakeRequest {
  constructor(url, init) { this.url = url; this.method = String((init && init.method) || 'GET').toUpperCase(); }
}
class FakeXHR {
  constructor() { this.events = []; }
  open(method, url) { this.method = method; this.url = url; }
  send() { sent.push(`xhr ${this.method} ${this.url}`); }
  dispatchEvent(e) { this.events.push(e.type); }
}
class FakeWebSocket {
  constructor(url) { this.url = url; }
  send() { sent.push(`ws ${this.url}`); }
}
class FakeForm {
  constructor(method, action) { this.method = method; this.action = action; }
  getAttribute(name) { return name === 'method' ? this.method : null; }
  submit() { sent.push(`form ${this.method} ${this.action}`); }
}

const win = {
  fetch: (input, init) => {
    const method = String((init && init.method) || (input instanceof FakeRequest ? input.method : 'GET')).toUpperCase();
    sent.push(`fetch ${method} ${input instanceof FakeRequest ? input.url : input}`);
    return Promise.resolve({ status: 200 });
  },
  confirm: () => true,
  prompt: () => 'typed',
  addEventListener: (type, fn) => { listeners[type] = fn; },
  WebSocket: FakeWebSocket,
};
const fakeGlobals = {
  window: win,
  document: { readyState: 'loading' },
  location: { origin: 'https://intranet.example', pathname: '/orders' },
  navigator: { sendBeacon: (url) => { sent.push(`beacon ${url}`); return true; } },
  XMLHttpRequest: FakeXHR,
  WebSocket: FakeWebSocket,
  HTMLFormElement: FakeForm,
  Request: FakeRequest,
  ProgressEvent: class { constructor(type) { this.type = type; } },
};
// defineProperty, not assignment: Node 21+ has a read-only global navigator.
for (const [k, v] of Object.entries(fakeGlobals)) Object.defineProperty(globalThis, k, { value: v, configurable: true, writable: true });
const src = fs.readFileSync(path.join(__dirname, '..', 'references', 'write-guard.js'), 'utf8');
const guard = eval(src); // the file is a single arrow-function expression
const first = guard();

(async () => {
  const out = { first };
  const tryCall = async (fn) => { try { await fn(); return 'ok'; } catch (e) { return 'err:' + e.message; } };
  out.fetchGet = await tryCall(() => win.fetch('/api/list?page=2'));
  out.fetchPost = await tryCall(() => win.fetch('/api/orders?token=SECRET', { method: 'post' }));
  out.fetchRequestDelete = await tryCall(() => win.fetch(new FakeRequest('/api/orders/7', { method: 'DELETE' })));
  const xg = new FakeXHR(); xg.open('GET', '/api/x'); xg.send();
  const xp = new FakeXHR(); xp.open('PUT', '/api/x/1'); xp.send('a=1');
  await new Promise((r) => setTimeout(r, 5));
  out.xhrPutEvents = xp.events;
  out.beacon = globalThis.navigator.sendBeacon('/collect', 'x');
  new FakeWebSocket('wss://intranet.example/ws').send('hi');
  out.confirm = win.confirm('Bạn có chắc muốn xóa?');
  out.prompt = win.prompt('Lý do');
  let prevented = false;
  const ev = (method) => ({ target: new FakeForm(method, '/save'), submitter: null, preventDefault() { prevented = true; }, stopImmediatePropagation() {} });
  listeners.submit(ev('get'));
  out.getFormPrevented = prevented;
  listeners.submit(ev('post'));
  out.postFormPrevented = prevented;
  new FakeForm('post', '/save').submit();
  new FakeForm('get', '/search').submit();
  out.second = guard(); // second run returns status, does not reinstall
  out.sent = sent;
  process.stdout.write(JSON.stringify(out));
})();
