/**
 * Read-only DOM & CSS Design Token + Contrast + Spacing + Motion + Component Spec extractor.
 * Run on an open page via chrome-devtools evaluate_script (or --sourcePath).
 */
() => {
  // Computed colors are not always rgb(): Chrome keeps oklch(), lab(), color(display-p3 ...)
  // as authored (e.g. Tailwind v4). Those are converted to sRGB through a 1x1 canvas.
  const canvasCtx = (() => {
    const c = document.createElement('canvas');
    c.width = 1;
    c.height = 1;
    return c.getContext('2d', { willReadFrequently: true });
  })();
  const colorCache = new Map();

  const parseRgb = (color) => {
    if (!color || color === 'transparent') return null;
    if (colorCache.has(color)) return colorCache.get(color);
    let rgb = null;
    const m = color.match(/^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/);
    if (m) {
      rgb = {
        r: Math.round(parseFloat(m[1])),
        g: Math.round(parseFloat(m[2])),
        b: Math.round(parseFloat(m[3])),
        a: m[4] !== undefined ? parseFloat(m[4]) : 1,
      };
    } else if (canvasCtx && CSS.supports('color', color)) {
      canvasCtx.clearRect(0, 0, 1, 1);
      canvasCtx.fillStyle = color;
      canvasCtx.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = canvasCtx.getImageData(0, 0, 1, 1).data;
      rgb = { r, g, b, a: Math.round((a / 255) * 100) / 100 };
    }
    if (rgb && rgb.a === 0) rgb = null;
    colorCache.set(color, rgb);
    return rgb;
  };

  const isRgbSyntax = (color) => /^rgba?\(/.test(color || '');

  const toHex = (color) => {
    const rgb = parseRgb(color);
    if (!rgb) {
      if (!color || color === 'transparent' || color === 'rgba(0, 0, 0, 0)') return null;
      return color;
    }
    const hex = '#' + [rgb.r, rgb.g, rgb.b].map((x) => x.toString(16).padStart(2, '0')).join('').toUpperCase();
    const alpha = rgb.a < 1 ? ` (a=${rgb.a})` : '';
    // Keep the authored value next to the sRGB hex so tokens.css can reuse oklch()/lab() as-is.
    const source = isRgbSyntax(color) ? '' : ` [${color}]`;
    return `${hex}${alpha}${source}`;
  };

  const relLuminance = ({ r, g, b }) => {
    const conv = (v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * conv(r) + 0.7152 * conv(g) + 0.0722 * conv(b);
  };

  const contrastRatio = (fgColor, bgColor) => {
    const rawFg = parseRgb(fgColor);
    const bg = parseRgb(bgColor);
    if (!rawFg || !bg) return null;
    // Semi-transparent text is seen blended over its background.
    const blend = (c) => Math.round(rawFg[c] * rawFg.a + bg[c] * (1 - rawFg.a));
    const fg = rawFg.a < 1 ? { r: blend('r'), g: blend('g'), b: blend('b') } : rawFg;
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

  const isVisible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    const cs = getComputedStyle(el);
    return cs.display !== 'none' && cs.visibility !== 'hidden';
  };
  const visibleEls = Array.from(document.querySelectorAll('*')).filter(isVisible);

  // Sample evenly across the whole page (not just the first N nodes, which are mostly header/nav).
  const MAX_SAMPLE = 1500;
  const step = Math.max(1, Math.ceil(visibleEls.length / MAX_SAMPLE));
  const sample = visibleEls.filter((_, i) => i % step === 0);

  // WCAG 2.x "large text": >= 24px, or >= 18.66px (14pt) when bold (>= 700).
  const isLargeText = (cs) => {
    const size = parseFloat(cs.fontSize);
    return size >= 24 || (size >= 18.66 && parseInt(cs.fontWeight, 10) >= 700);
  };
  const hasOwnText = (el) =>
    Array.from(el.childNodes).some((n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
  const contrastFailures = [];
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
    if (hasOwnText(el)) {
      const bg = effectiveBg(el);
      const ratio = contrastRatio(cs.color, bg);
      if (ratio) {
        const large = isLargeText(cs);
        const required = large ? 3 : 4.5;
        const verdict = ratio >= required ? 'PASS AA' : `FAIL AA (cần ${required}:1)`;
        const pair = `${toHex(cs.color)} on ${toHex(bg)} => ${ratio}:1 · ${large ? 'large' : 'normal'} text · ${verdict}`;
        contrastPairs.push(pair);
        if (ratio < required) contrastFailures.push(pair);
      }
    }
  }

  const firstVisible = (selector) => Array.from(document.querySelectorAll(selector)).find(isVisible) || null;

  // Primary CTA = a visible, filled button (solid bg differing from its surroundings, or a gradient),
  // preferring ones inside <main>, then the largest. The first <button> in the DOM is usually a menu icon.
  const findPrimaryButton = () => {
    const candidates = Array.from(
      document.querySelectorAll('button, a[role="button"], [role="button"], input[type="submit"], input[type="button"]'),
    )
      .filter(isVisible)
      .map((el) => {
        const cs = getComputedStyle(el);
        const bg = parseRgb(cs.backgroundColor);
        const around = el.parentElement ? toHex(effectiveBg(el.parentElement)) : null;
        const filled =
          (bg && bg.a >= 0.85 && toHex(cs.backgroundColor) !== around) || cs.backgroundImage.includes('gradient');
        const r = el.getBoundingClientRect();
        return { el, filled, area: r.width * r.height, inMain: el.closest('main, [role="main"]') ? 1 : 0 };
      })
      .filter((c) => c.filled && c.area >= 600);
    candidates.sort((a, b) => b.inMain - a.inMain || b.area - a.area);
    return candidates.length ? candidates[0].el : null;
  };

  const pickStyle = (target) => {
    const el = typeof target === 'string' ? firstVisible(target) : target;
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
      visibleElements: visibleEls.length,
      sampledElements: sample.length,
    },
    palette: {
      backgrounds: countMap(bgColors).slice(0, 14),
      textColors: countMap(textColors).slice(0, 12),
      borderColors: countMap(borderColors).slice(0, 10),
      contrastAudit: countMap(contrastPairs).slice(0, 12),
      // Failing pairs listed separately so rare-but-real failures are not cut off by the top-12 above.
      contrastFailures: countMap(contrastFailures).slice(0, 12),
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
      primaryButton: pickStyle(findPrimaryButton()),
      firstInput: pickStyle(
        'input[type="search"], input[type="text"], input[type="email"], input[type="tel"], input[type="number"], input:not([type]), textarea, select',
      ),
    },
    navigationSample: navItems,
  };
}
