/**
 * Mask personal / customer data ON SCREEN before screenshots and extraction (internal web — SKILL.md, Bước 2).
 * Replaces, only in this browser tab: emails, VN phone numbers, CMND/CCCD (9/12 digits), card numbers
 * (Luhn-checked), VND amounts, and the values of text inputs. Nothing is sent to the server;
 * reloading the page brings the real data back.
 * It cannot recognise PERSON NAMES or free-text notes: mask those yourself (see SKILL.md) and check the
 * screenshot before saving it.
 */
() => {
  const luhn = (digits) => {
    let sum = 0;
    let alt = false;
    for (let i = digits.length - 1; i >= 0; i -= 1) {
      let d = Number(digits[i]);
      if (alt) {
        d *= 2;
        if (d > 9) d -= 9;
      }
      sum += d;
      alt = !alt;
    }
    return sum % 10 === 0;
  };
  // Keep length and separators so the layout in the screenshot does not move.
  const maskDigits = (s, keep = 0) => {
    let seen = 0;
    return s.replace(/\d/g, (d) => (seen++ < keep ? d : 'x'));
  };

  const rules = [
    { type: 'email', re: /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, mask: () => 'user@example.com' },
    {
      type: 'card',
      re: /(?<![\d])(?:\d[ -]?){12,18}\d(?![\d])/g,
      test: (m) => luhn(m.replace(/\D/g, '')),
      mask: (m) => maskDigits(m, 0),
    },
    { type: 'phone', re: /(?<![\d.-])(?:\+?84[ .-]?|0)\d(?:[ .-]?\d){8,9}(?![\d])/g, mask: (m) => maskDigits(m, 2) },
    { type: 'id', re: /(?<![\d])(?:\d{12}|\d{9})(?![\d])/g, mask: (m) => maskDigits(m, 0) },
    {
      type: 'money',
      re: /\d{1,3}(?:[.,]\d{3})+(?:\s?(?:đ|₫|VND|VNĐ|vnđ|vnd))/g,
      mask: (m) => m.replace(/\d/g, '9'),
    },
  ];

  const counts = {};
  const maskText = (text) => {
    let out = text;
    for (const r of rules) {
      out = out.replace(r.re, (m) => {
        if (r.test && !r.test(m)) return m;
        counts[r.type] = (counts[r.type] || 0) + 1;
        return r.mask(m);
      });
    }
    return out;
  };

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) =>
      n.parentElement && !['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(n.parentElement.tagName) && n.textContent.trim()
        ? NodeFilter.FILTER_ACCEPT
        : NodeFilter.FILTER_REJECT,
  });
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  for (const n of nodes) {
    const masked = maskText(n.textContent);
    if (masked !== n.textContent) n.textContent = masked;
  }

  // Attributes that show up in screenshots or in the extracted JSON.
  for (const el of document.querySelectorAll('[title], [aria-label], [placeholder], [alt]')) {
    for (const attr of ['title', 'aria-label', 'placeholder', 'alt']) {
      const v = el.getAttribute(attr);
      if (v) {
        const masked = maskText(v);
        if (masked !== v) el.setAttribute(attr, masked);
      }
    }
  }

  // Values typed into inputs: always replaced for identity fields, pattern-masked otherwise.
  let inputs = 0;
  for (const el of document.querySelectorAll('input, textarea')) {
    const type = (el.getAttribute('type') || 'text').toLowerCase();
    if (['hidden', 'checkbox', 'radio', 'button', 'submit', 'reset', 'file', 'range', 'color'].includes(type)) continue;
    if (!el.value) continue;
    const before = el.value;
    if (['email', 'tel', 'password'].includes(type)) {
      el.value = type === 'email' ? 'user@example.com' : type === 'tel' ? '09xxxxxxxx' : '••••••••';
    } else {
      el.value = maskText(before);
    }
    if (el.value !== before) inputs += 1;
  }

  return {
    masked: counts,
    inputsMasked: inputs,
    note: 'Tên người, địa chỉ, ghi chú tự do KHÔNG tự che được: hãy che thủ công và kiểm tra ảnh chụp trước khi lưu.',
  };
}
