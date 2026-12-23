---
name: ui-ux-library
description: >-
  Trích xuất UI/UX toàn diện (Layout, Popups/Pickers, Responsive 375px, Design Tokens chuẩn
  W3C DTCG + CSS Variables, Contrast Audit, Motion, Component Specs, Anti-Patterns & BA Flow)
  từ một website bất kỳ (công khai hoặc nội bộ trên Chrome/Edge), lưu vào thư viện cá nhân
  (`~/Documents/UI-UX-Library`) với cấu trúc Master + pages/ overrides và tự động
  cập nhật trang gallery index.html tĩnh.
  Kích hoạt khi người dùng muốn: học hỏi UI/UX từ một web, trích xuất design system/tokens
  của trang web, phân tích UX/BA một website mẫu, hoặc lưu trang web vào thư viện UI/UX.
---

# UI/UX Extractor & Personal Library (Pro Max Edition)

Skill này kết hợp **khảo sát thực tế trên trình duyệt** (`chrome-devtools` MCP / CLI) với **khung chuẩn hóa của `ui-ux-pro-max`** (Style, Page Pattern, W3C DTCG Tokens + CSS Variables, Component Specs, Motion, Contrast Check, Anti-Patterns, Pre-Delivery Checklist) và **tư duy nghiệp vụ BA** (User Flows, Business Rules trên popup/picker, Edge Cases).

- **Thư viện mặc định:** `~/Documents/UI-UX-Library`
- **Cấu trúc mỗi website (`studies/<slug>/`):**
  - `meta.json` — Metadata hiển thị ngoài gallery (tên, URL, tags, style, bảng màu, điểm, tóm tắt, danh sách ảnh)
  - `study.md` — Tài liệu phân tích tổng hợp 10 mục chuẩn (xem [references/study-template.md](references/study-template.md))
  - `pages/*.md` — *(Tùy chọn, mô hình Master + Page Overrides)* Phân tích riêng từng màn hình con sâu hơn nếu cần (vd: `pages/search-filters.md`, `pages/checkout.md`)
  - `tokens.json` — Dữ liệu đo thực tế từ DOM + tầng **W3C DTCG semantic tokens** (`$value`, `$type`)
  - `tokens.css` — Biến CSS `:root` (`--color-*`, `--font-*`, `--space-*`, `--radius-*`, `--shadow-*`) copy dùng ngay
  - `screenshots/` — Ảnh chụp đa trạng thái: Desktop, Popups/Pickers, Bộ lọc/Chi tiết, và Mobile (`375px`)

---

## Quy trình bắt buộc (6 bước)

### Bước 1: Xác định mục tiêu & nguồn truy cập
1. Xác định `url` (hoặc tab đang mở trên Chrome/Edge), `slug` (viết thường nối bằng `-`, ví dụ `airbnb-com-vn`), và thư mục thư viện (`--library`, mặc định `~/Documents/UI-UX-Library`).
2. Chọn cách đọc trang phù hợp (**luôn ở chế độ chỉ đọc**, tuyệt đối không submit/sửa/xóa dữ liệu thật trên web nội bộ):
   - **Tab đang mở trên Chrome:** dùng `chrome-devtools` MCP (`list_pages`, `select_page`, `take_screenshot`, `take_snapshot`, `evaluate_script`, `emulate`).
   - **Tab đang mở trên Microsoft Edge:** dùng CLI `/home/datpq21/.local/bin/chrome-devtools` với `--autoConnect --userDataDir=/home/datpq21/.config/microsoft-edge` và `--sessionId=<uuid>` (luôn `stop` sau khi xong).
   - **Web công khai chưa mở sẵn:** mở tab nền (`new_page` với `background: true` để không làm phiền tab của người dùng) hoặc dùng `browser` subagent, và đóng tab tạm sau khi chụp/đo xong.

### Bước 2: Khảo sát 4 góc độ thực tế (Không dừng ở 1 màn hình tĩnh)
Khảo sát tối thiểu **4 góc nhìn** sau (khi được phép tương tác đọc):
1. **Desktop Overview (`1440px+`):** Trang chủ / Danh sách chính — cấu trúc điều hướng, hero/search, mật độ thẻ/bảng.
2. **Popup, Picker & Bộ lọc tương tác:** Bấm mở các popup chính (Search gợi ý, Date/Month/Year Picker, Guest/Quantity Stepper, Filter Modal/Drawer) để chụp ảnh và đọc Business Rules (`disabled`, giới hạn min/max, phím tắt, thông báo).
3. **Trang Chi tiết / Chuyển đổi (Detail / Conversion):** Khung nội dung chi tiết, bảng giá/thông số, Sticky CTA bar, Trust signals.
4. **Mobile Responsive (`375×812`):** Dùng `emulate` / `resize_page` sang `375x812` (trên tab tạm, nhớ khôi phục hoặc đóng tab tạm) để chụp và kiểm tra cách co giãn layout, sticky bar dưới đáy và touch target (`>=44px`).

### Bước 3: Đo thông số kỹ thuật thực tế (`extract-tokens.js`)
Chạy đoạn JS tại [references/extract-tokens.js](references/extract-tokens.js) trên trang đang mở để thu thập số liệu thật (không đoán):
- Bảng màu (Backgrounds, Text, Borders) kèm **WCAG Contrast Ratio** thực tế
- Typography (`fontFamily`, scale `fontSize / lineHeight / fontWeight`, headings)
- Spacing & Gap Scale (`padding`, `gap`) + nhận diện mức độ mật độ (`Spacious` / `Standard` / `Dense`)
- Shape & Elevation (`borderRadius`, `boxShadow`)
- Motion & Transitions (`transitionProperty`, `transitionDuration`, `transitionTimingFunction`)
- Iconography (`svgCount`, kích thước icon phổ biến, `strokeWidth`)
- Component Specs (`body`, `header`, `main`, `h1`, `primaryButton`, `firstInput`)

### Bước 4: Xuất đủ 4 tệp dữ liệu trong `studies/<slug>/`
1. **`tokens.json`**: Gồm `measured` (kết quả đo từ `extract-tokens.js`) và `dtcg` (tầng token chuẩn W3C `$value` / `$type` cho `color`, `typography`, `spacing`, `radius`, `shadow`).
2. **`tokens.css`**: Sinh khối `:root { ... }` rõ ràng từ giá trị đã đo để tái sử dụng ngay trong HTML/CSS/Tailwind.
3. **`study.md`** (và tùy chọn `pages/*.md` cho trang con phức tạp): Viết đầy đủ 10 mục theo [references/study-template.md](references/study-template.md), bao gồm cả **Component Specs CSS**, **Anti-Patterns**, và **Pre-Delivery Checklist**.
4. **`meta.json`**: Đúng schema chuẩn (có thể thêm `style`, `density`, `contrastSummary` để hiển thị trên gallery):

```json
{
  "slug": "airbnb-com-vn",
  "title": "Airbnb Việt Nam",
  "url": "https://www.airbnb.com.vn/",
  "domain": "airbnb.com.vn",
  "category": "Booking & Marketplace",
  "tags": ["Marketplace", "Search-First", "Card Anatomy", "Sticky Booking", "Responsive"],
  "mode": "Operate + Persuade",
  "style": "Minimalism + Soft Card-First",
  "density": "Standard-Spacious",
  "capturedAt": "2026-12-23",
  "score": "9.2/10",
  "summary": "Tóm tắt 1-2 câu ngắn gọn giá trị UI/UX cốt lõi nhất.",
  "palette": ["#FF385C", "#DA1249", "#222222", "#6C6C6C", "#FFFFFF", "#F7F7F7", "#DDDDDD"],
  "typography": {
    "fontFamily": "\"Airbnb Cereal VF\", Circular, sans-serif",
    "baseSize": "14px",
    "headingSize": "26px"
  },
  "screenshots": [
    { "file": "screenshots/desktop-home.png", "label": "Trang chủ Desktop" }
  ],
  "highlights": [
    "Điểm học hỏi 1",
    "Điểm học hỏi 2"
  ]
}
```

### Bước 5: Cập nhật trang Gallery `index.html`
```bash
python3 ~/.gemini/config/skills/ui-ux-library/scripts/build_library.py --library ~/Documents/UI-UX-Library
```

### Bước 6: Báo cáo cho người dùng
Trả về link trực tiếp tới `study.md`, `tokens.css`, và `index.html`, kèm tóm tắt những phát hiện quan trọng nhất (Layout, Popups/Pickers, Design Tokens, Mobile, Anti-Patterns).
