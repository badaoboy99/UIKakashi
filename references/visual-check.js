/**
 * Visual contrast check for text over images/gradients — run AFTER extract-tokens.js, which tags such
 * text with data-uikakashi-check. See SKILL.md (Bước 3b).
 *
 * Each call:
 *   1. hides the text of every tagged element (color: transparent, local only) so the screenshot shows
 *      just the background behind it,
 *   2. scrolls the first not-yet-measured element into view,
 *   3. returns the tagged elements now inside the viewport, with their box and original text color.
 * Then take a VIEWPORT screenshot (PNG) and run scripts/contrast_on_image.py on this result.
 * Repeat while `remaining` > 0. Reload the page at the end to restore it. Nothing is sent to the server.
 */
async () => {
  const all = Array.from(document.querySelectorAll('[data-uikakashi-check]'));
  if (!all.length) {
    return { error: 'Không có phần tử nào được đánh dấu. Chạy extract-tokens.js trước (cùng tab, chưa tải lại).' };
  }

  const ctx = (() => {
    const c = document.createElement('canvas');
    c.width = 1;
    c.height = 1;
    return c.getContext('2d', { willReadFrequently: true });
  })();
  const toRgba = (color) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
    return [r, g, b, Math.round((a / 255) * 100) / 100];
  };
  const isLargeText = (cs) => {
    const size = parseFloat(cs.fontSize);
    return size >= 24 || (size >= 18.66 && parseInt(cs.fontWeight, 10) >= 700);
  };

  // Remember the real color once, then hide the text of the element and its descendants.
  for (const el of all) {
    if (!el.hasAttribute('data-uikakashi-fg')) {
      const cs = getComputedStyle(el);
      el.setAttribute('data-uikakashi-fg', JSON.stringify(toRgba(cs.color)));
      el.setAttribute('data-uikakashi-large', isLargeText(cs) ? '1' : '0');
    }
    for (const node of [el, ...el.querySelectorAll('*')]) {
      node.style.setProperty('color', 'transparent', 'important');
      node.style.setProperty('-webkit-text-fill-color', 'transparent', 'important');
      node.style.setProperty('text-shadow', 'none', 'important');
      node.style.setProperty('caret-color', 'transparent', 'important');
    }
  }

  const vw = document.documentElement.clientWidth;
  const vh = document.documentElement.clientHeight;
  const skipped = [];
  // Mostly outside the viewport horizontally (carousel overflow): vertical scrolling never brings it in.
  for (const el of all) {
    if (el.hasAttribute('data-uikakashi-done')) continue;
    const r = el.getBoundingClientRect();
    const shown = Math.max(0, Math.min(vw, r.right) - Math.max(0, r.left));
    if (r.width > 0 && shown < r.width * 0.5) {
      el.setAttribute('data-uikakashi-done', '');
      skipped.push(Number(el.getAttribute('data-uikakashi-check')));
    }
  }
  const pending = all.filter((el) => !el.hasAttribute('data-uikakashi-done'));
  if (!pending.length) return { done: true, remaining: 0, items: [], skipped };
  // Put the next element about a quarter down the viewport (below sticky headers), so the
  // elements after it fit in the same screenshot.
  pending[0].scrollIntoView({ block: 'start', inline: 'nearest', behavior: 'instant' });
  window.scrollBy({ top: -Math.round(vh * 0.25), behavior: 'instant' });
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  await new Promise((r) => setTimeout(r, 500)); // let lazy images paint

  // A sticky/fixed bar (header, bottom CTA) painted over the element would be measured instead of
  // the real background: skip it this round.
  const inFixedLayer = (node) => {
    for (let n = node; n && n !== document.documentElement; n = n.parentElement) {
      const pos = getComputedStyle(n).position;
      if (pos === 'fixed' || pos === 'sticky') return n;
    }
    return null;
  };
  const covered = (el, r) => {
    const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (!top || el === top || el.contains(top) || top.contains(el)) return false;
    const layer = inFixedLayer(top);
    return Boolean(layer) && !layer.contains(el);
  };
  const toItem = (el, r) => {
    el.setAttribute('data-uikakashi-done', '');
    return {
      index: Number(el.getAttribute('data-uikakashi-check')),
      fg: JSON.parse(el.getAttribute('data-uikakashi-fg')),
      large: el.getAttribute('data-uikakashi-large') === '1',
      box: [r.left, r.top, r.width, r.height].map((v) => Math.round(v)),
    };
  };

  const items = [];
  for (const el of pending) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && r.top >= 0 && r.left >= 0 && r.bottom <= vh && r.right <= vw && !covered(el, r)) {
      items.push(toItem(el, r));
    }
  }
  if (!items.length) {
    // The element is bigger than the viewport (or off to the side): measure the part that is visible.
    const el = pending[0];
    const r = el.getBoundingClientRect();
    const left = Math.max(0, r.left);
    const top = Math.max(0, r.top);
    const right = Math.min(vw, r.right);
    const bottom = Math.min(vh, r.bottom);
    const visible = { left, top, width: right - left, height: bottom - top };
    if (right > left && bottom > top && !covered(el, visible)) {
      items.push(toItem(el, visible));
    } else {
      // Off-screen or always under a fixed bar: cannot be measured from a screenshot.
      el.setAttribute('data-uikakashi-done', '');
      skipped.push(Number(el.getAttribute('data-uikakashi-check')));
    }
  }

  return {
    runId: document.documentElement.getAttribute('data-uikakashi-run'),
    viewport: [vw, vh],
    // Screenshot width ÷ innerWidth gives the CSS-px → image-px scale (robust to DPR and zoom).
    innerSize: [window.innerWidth, window.innerHeight],
    dpr: window.devicePixelRatio,
    items,
    skipped,
    remaining: all.filter((el) => !el.hasAttribute('data-uikakashi-done')).length,
  };
}
