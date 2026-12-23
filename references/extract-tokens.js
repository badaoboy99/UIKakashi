/**
 * Read-only DOM & CSS Design Token + Contrast + Spacing + Motion + Component Spec extractor.
 * Run on an open page via chrome-devtools evaluate_script (or --sourcePath).
 */
() => {
  const parseRgb = (color) => {
    if (!color || color === 'transparent' || color === 'rgba(0, 0, 0, 0)') return null;
    const m = color.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
    if (a === 0) return null;
    return { r: parseInt(m[1], 10), g: parseInt(m[2], 10), b: parseInt(m[3], 10), a };
  };

  const toHex = (color) => {
    const rgb = parseRgb(color);
    if (!rgb) {
      if (!color || color === 'transparent' || color === 'rgba(0, 0, 0, 0)') return null;
      return color;
    }
    const hex = '#' + [rgb.r, rgb.g, rgb.b].map((x) => x.toString(16).padStart(2, '0')).join('').toUpperCase();
    return rgb.a < 1 ? `${hex} (a=${rgb.a})` : hex;
  };

  const relLuminance = ({ r, g, b }) => {
    const conv = (v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * conv(r) + 0.7152 * conv(g) + 0.0722 * conv(b);
  };

  const contrastRatio = (fgColor, bgColor) => {
    const fg = parseRgb(fgColor);
    const bg = parseRgb(bgColor);
    if (!fg || !bg) return null;
    const l1 = relLuminance(fg);
    const l2 = relLuminance(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    return Math.round(ratio * 100) / 100;
  };

  const effectiveBg = (el) => {
    let cur = el;
    while (cur) {
      const cs = getComputedStyle(cur);
      const rgb = parseRgb(cs.backgroundColor);
      if (rgb && rgb.a >= 0.85) return cs.backgroundColor;
      cur = cur.parentElement;
    }
    return 'rgb(255, 255, 255)';
  };

  const countMap = (arr) => {
    const counts = new Map();
    for (const item of arr) {
      if (!item) continue;
      counts.set(item, (counts.get(item) || 0) + 1);
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([value, count]) => ({ value, count }));
  };

  const visibleEls = Array.from(document.querySelectorAll('*')).filter((el) => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    const cs = getComputedStyle(el);
    return cs.display !== 'none' && cs.visibility !== 'hidden';
  });

  const sample = visibleEls.slice(0, 600);
  const bgColors = [];
  const textColors = [];
  const borderColors = [];
  const radii = [];
  const shadows = [];
  const fonts = [];
  const fontSizes = [];
  const paddings = [];
  const gaps = [];
  const transitions = [];
  const contrastPairs = [];

  for (const el of sample) {
    const cs = getComputedStyle(el);
    bgColors.push(toHex(cs.backgroundColor));
    textColors.push(toHex(cs.color));
    if (parseFloat(cs.borderTopWidth) > 0) borderColors.push(toHex(cs.borderTopColor));
    if (cs.borderRadius && cs.borderRadius !== '0px') radii.push(cs.borderRadius);
    if (cs.boxShadow && cs.boxShadow !== 'none') shadows.push(cs.boxShadow);
    fonts.push(cs.fontFamily);
    fontSizes.push(`${cs.fontSize} / ${cs.lineHeight} / w${cs.fontWeight}`);
    if (cs.padding && cs.padding !== '0px') paddings.push(cs.padding);
    if (cs.gap && cs.gap !== 'normal' && cs.gap !== '0px') gaps.push(cs.gap);
    if (cs.transitionDuration && cs.transitionDuration !== '0s') {
      transitions.push(`${cs.transitionProperty}: ${cs.transitionDuration} ${cs.transitionTimingFunction}`);
    }
    if (el.childElementCount === 0 && (el.innerText || '').trim()) {
      const bg = effectiveBg(el);
      const ratio = contrastRatio(cs.color, bg);
      if (ratio) {
        contrastPairs.push(`${toHex(cs.color)} on ${toHex(bg)} => ${ratio}:1 (${ratio >= 4.5 ? 'AA' : ratio >= 3 ? 'AA-Large' : 'LOW'})`);
      }
    }
  }

  const pickStyle = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return null;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return {
      tag: el.tagName.toLowerCase(),
      text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 60),
      width: Math.round(r.width),
      height: Math.round(r.height),
      fontFamily: cs.fontFamily,
      fontSize: cs.fontSize,
      fontWeight: cs.fontWeight,
      lineHeight: cs.lineHeight,
      color: toHex(cs.color),
      backgroundColor: toHex(cs.backgroundColor),
      backgroundImage: cs.backgroundImage !== 'none' ? cs.backgroundImage : null,
      border: parseFloat(cs.borderTopWidth) > 0 ? `${cs.borderTopWidth} ${cs.borderTopStyle} ${toHex(cs.borderTopColor)}` : null,
      borderRadius: cs.borderRadius,
      padding: cs.padding,
      boxShadow: cs.boxShadow !== 'none' ? cs.boxShadow : null,
      transition: cs.transitionDuration !== '0s' ? `${cs.transitionProperty} ${cs.transitionDuration} ${cs.transitionTimingFunction}` : null,
      cursor: cs.cursor,
      maxWidth: cs.maxWidth,
    };
  };

  const svgs = Array.from(document.querySelectorAll('svg')).slice(0, 200);
  const svgSizes = svgs.map((s) => {
    const r = s.getBoundingClientRect();
    return r.width > 0 && r.height > 0 ? `${Math.round(r.width)}x${Math.round(r.height)}` : null;
  });
  const svgStrokes = svgs.map((s) => s.getAttribute('stroke-width') || getComputedStyle(s).strokeWidth).filter((v) => v && v !== '1px');

  const navItems = Array.from(document.querySelectorAll('header a, header button, nav a, nav button'))
    .map((el) => ({
      tag: el.tagName.toLowerCase(),
      text: (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50),
      href: el.getAttribute('href') || null,
    }))
    .filter((x) => x.text)
    .slice(0, 40);

  const headings = Array.from(document.querySelectorAll('h1, h2, h3')).slice(0, 20).map((h) => {
    const cs = getComputedStyle(h);
    return {
      tag: h.tagName.toLowerCase(),
      text: (h.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80),
      fontSize: cs.fontSize,
      fontWeight: cs.fontWeight,
      lineHeight: cs.lineHeight,
      color: toHex(cs.color),
    };
  });

  return {
    meta: {
      url: location.href,
      title: document.title,
      viewport: {
        innerWidth: window.innerWidth,
        innerHeight: window.innerHeight,
        devicePixelRatio: window.devicePixelRatio,
      },
      capturedAt: new Date().toISOString(),
    },
    palette: {
      backgrounds: countMap(bgColors).slice(0, 14),
      textColors: countMap(textColors).slice(0, 12),
      borderColors: countMap(borderColors).slice(0, 10),
      contrastAudit: countMap(contrastPairs).slice(0, 12),
    },
    typography: {
      fontFamilies: countMap(fonts).slice(0, 5),
      scaleSamples: countMap(fontSizes).slice(0, 14),
      headings,
    },
    spacingAndLayout: {
      paddings: countMap(paddings).slice(0, 12),
      gaps: countMap(gaps).slice(0, 10),
    },
    shapeAndElevation: {
      borderRadii: countMap(radii).slice(0, 12),
      boxShadows: countMap(shadows).slice(0, 8),
    },
    motionAndTransitions: {
      transitions: countMap(transitions).slice(0, 10),
    },
    iconography: {
      svgCountSampled: svgs.length,
      svgSizes: countMap(svgSizes).slice(0, 8),
      strokeWidths: countMap(svgStrokes).slice(0, 5),
    },
    keyElements: {
      body: pickStyle('body'),
      header: pickStyle('header, [role="banner"]'),
      main: pickStyle('main'),
      h1: pickStyle('h1'),
      primaryButton: pickStyle('button[type="submit"], main button, header button'),
      firstInput: pickStyle('input[type="text"], input[type="search"], input:not([type="hidden"])'),
    },
    navigationSample: navItems,
  };
}
