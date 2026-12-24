---
name: ui-ux-library
description: >-
  Trích xuất UI/UX toàn diện (Layout, Popups/Pickers, Responsive 375px, Design Tokens chuẩn
  W3C DTCG + CSS Variables + DESIGN.md, Contrast Audit, Motion, Component Specs, Anti-Patterns & BA Flow)
  từ một website bất kỳ (công khai hoặc nội bộ trên Chrome/Edge), lưu vào thư viện cá nhân
  (`~/Documents/UI-UX-Library`) với cấu trúc Master + pages/ overrides và tự động
  cập nhật trang gallery index.html tĩnh.
  Kích hoạt khi người dùng muốn: học hỏi UI/UX từ một web, trích xuất design system/tokens
  của trang web, xuất DESIGN.md của một website, phân tích UX/BA một website mẫu, hoặc lưu trang web vào thư viện UI/UX.
  Skill này đo và ghi lại từ một website CÓ SẴN; không dùng để tự thiết kế giao diện mới từ đầu.
---

# UI/UX Extractor & Personal Library (Pro Max Edition)

Skill này kết hợp **khảo sát thực tế trên trình duyệt** (`chrome-devtools` MCP / CLI) với **khung chuẩn hóa của `ui-ux-pro-max`** (Style, Page Pattern, W3C DTCG Tokens + CSS Variables, Component Specs, Motion, Contrast Check, Anti-Patterns) và **tư duy nghiệp vụ BA** (User Flows, Business Rules trên popup/picker, Edge Cases).

- **Thư viện mặc định:** `~/Documents/UI-UX-Library`
- **`<SKILL_DIR>`** = thư mục chứa chính file `SKILL.md` này (vd. `~/.claude/skills/ui-ux-library`, `~/.gemini/config/skills/ui-ux-library`). Luôn gọi script và file tham chiếu theo đường dẫn tuyệt đối của `<SKILL_DIR>`.
- **Cấu trúc mỗi website (`studies/<slug>/`):**
  - `meta.json` — metadata cho gallery (tên, URL, tags, style, bảng màu, đánh giá, ảnh)
  - `study.md` — phân tích 10 mục theo [references/study-template.md](references/study-template.md); `pages/*.md` tùy chọn cho màn hình con
  - `tokens.json` (số đo + W3C DTCG) và `tokens.css` (biến `:root`) — sinh bởi `scripts/build_tokens.py`
  - `DESIGN.md` — design system theo chuẩn mở [DESIGN.md](https://github.com/google-labs-code/design.md) của Google Labs, sinh bởi `scripts/build_design_md.py`, đưa thẳng cho Stitch, Claude, Cursor…
  - `screenshots/` — ảnh Desktop, Popup/Picker, Bộ lọc/Chi tiết, Mobile 375px

**Tài liệu tham chiếu (đọc khi tới bước cần):**

| File | Đọc khi |
|---|---|
| [references/setup.md](references/setup.md) | Bước 0 thấy thiếu công cụ |
| [references/survey-safety.md](references/survey-safety.md) | **Trước khi bấm bất kỳ thứ gì** trên web nội bộ/trang đang đăng nhập |
| [references/study-template.md](references/study-template.md) | Viết `study.md` |
| [references/meta-and-evaluation.md](references/meta-and-evaluation.md) | Viết `meta.json`: ví dụ đầy đủ, thang chấm `evaluation`, `designNotes` |

---

## Quy trình bắt buộc

### Bước 0: Kiểm tra công cụ (mỗi phiên một lần)
1. **Công cụ điều khiển trình duyệt (bắt buộc):** mở trang/tab, `navigate_page` có `initScript`, `evaluate_script` (đọc file qua `sourcePath` hoặc dán nội dung), `take_screenshot`, `emulate` / `resize_page`. Thường là `chrome-devtools` MCP. Không có thì **DỪNG**, đưa người dùng hướng dẫn trong [references/setup.md](references/setup.md). Không đo đoán, không lấy số liệu từ trí nhớ hay từ mã nguồn tải bằng HTTP.
2. **Python 3.9+ (bắt buộc):** thử `python3 --version`, rồi `py -3 --version`, rồi `python --version` (Windows thường không có `python3`). Dùng lệnh chạy được cho **mọi lệnh `python3` trong tài liệu này**. Không có thì dừng và đưa hướng dẫn trong setup.md.
3. **Node.js:** cần cho `npx @google/design.md lint`. Thiếu thì bỏ bước lint và ghi rõ trong báo cáo.

### Bước 1: Xác định mục tiêu & mở tab khảo sát
1. Xác định `url` (hoặc tab đang mở trên Chrome/Edge), `slug` (viết thường nối bằng `-`, vd. `airbnb-com-vn`, trùng tên thư mục `studies/<slug>/`) và thư mục thư viện (`--library`, mặc định `~/Documents/UI-UX-Library`).
2. **Luôn chỉ đọc. Không bao giờ thao tác trên tab người dùng đang làm việc:** mở **tab khảo sát riêng** theo 2 bước:
   1. `new_page` với `url: "about:blank"`, `background: true` (không `isolatedContext`, để giữ phiên đăng nhập).
   2. `navigate_page` tới URL thật với `initScript` = `"(" + <nội dung references/write-guard.js> + ")();"`.

   Không mở thẳng URL bằng `new_page`: lần tải đó không có khóa ghi, trang gửi được request ghi ngay khi khởi động.
   - **Tab trên Chrome:** `chrome-devtools` MCP, `list_pages` để lấy URL của tab đó.
   - **Tab trên Microsoft Edge:** CLI `chrome-devtools` (`command -v chrome-devtools`) với `--autoConnect --userDataDir=<profile Edge>` (Linux `~/.config/microsoft-edge`, Windows `%LOCALAPPDATA%\Microsoft\Edge\User Data`, macOS `~/Library/Application Support/Microsoft Edge`) và `--sessionId=<uuid>`; lệnh mở tab có khóa nằm trong survey-safety.md. Không có CLI hoặc không kết nối được thì hỏi người dùng.
   - **Web công khai chưa mở sẵn:** cũng mở tab nền như trên (hoặc công cụ trình duyệt riêng của AI, vd. `browser` subagent trên Antigravity, nếu đủ thao tác ở Bước 0).
3. **An toàn khi khảo sát (bắt buộc với web nội bộ và mọi trang đang đăng nhập):** đọc hết [references/survey-safety.md](references/survey-safety.md) trước khi bấm. Tóm tắt các quy tắc không được vi phạm:
   - Chạy write-guard.js (`evaluate_script`, `sourcePath`) để kiểm tra: phải có `mode: "before-page-scripts"`. Mọi lần chuyển/tải lại trang đều qua `navigate_page` + `initScript`; không click vào link.
   - `evaluate_script` dùng `dialogAction: "dismiss"`; hộp xác nhận hiện ra = vừa bấm vào hành động ghi: hủy, không bấm lại.
   - Không bấm nút hành động (Lưu, Gửi, Duyệt, Xóa, Xuất bản, Đồng bộ, Export, Chạy job, Đăng xuất…), không sửa form có sẵn, công tắc, bảng; không mở link dạng hành động; không vào khu quản trị.
   - Có mục trong `blocked` = thao tác vừa rồi là ghi dữ liệu: không thử lại, không tìm cách vượt.
   - **Không chắc thì không bấm, hỏi người dùng.** Tối đa khoảng 15 lần mở trang. Xong thì đóng tab khảo sát.

### Bước 2: Khảo sát 4 góc độ thực tế
**Chuẩn bị trang trước khi chụp/đo:**
- **Cookie banner / popup quảng cáo:** web công khai thì đóng bằng "Từ chối"/"Đóng" (không bấm "Đồng ý" thay người dùng); web nội bộ chỉ bấm những gì survey-safety.md cho phép.
- **Lazy load:** cuộn từ từ xuống cuối rồi về đầu trang trước Bước 3.
- **Trang cần đăng nhập:** chỉ dùng phiên sẵn có; không nhập mật khẩu. Bị chặn thì dừng và báo người dùng.
- **Dark mode:** nếu chuyển được mà không lưu thiết lập vào tài khoản, đo thêm một lượt.

**Bảo mật dữ liệu (bắt buộc với web nội bộ):** ảnh chụp, `study.md` và số đo chỉ được chứa giao diện, không lộ dữ liệu thật.
1. Trước mỗi lần chụp/đo, chạy [references/mask-sensitive.js](references/mask-sensitive.js) (`evaluate_script`, `sourcePath`). Script che email, SĐT, CMND/CCCD, số thẻ, số tiền VND và giá trị ô nhập — chỉ trong tab khảo sát, không gửi gì về server.
2. Script **không nhận ra tên người, địa chỉ, ghi chú tự do**: che thủ công bằng `evaluate_script` (đổi `textContent` thành `Nguyễn Văn A`, `Địa chỉ mẫu`…).
3. Xem lại ảnh trước khi lưu; còn lộ dữ liệu thì không lưu và ghi chú trong `study.md`. Không ghi token, cookie, URL có tham số phiên vào bất kỳ tệp nào.

Web công khai không cần bước này (giá bán, hotline… là một phần của giao diện).

Khảo sát tối thiểu **4 góc nhìn**, chỉ với các thao tác survey-safety.md cho phép:
1. **Desktop Overview (`1440px+`):** cấu trúc điều hướng, hero/search, mật độ thẻ/bảng.
2. **Popup, Picker & Bộ lọc:** mở các popup chính (Search gợi ý, Date/Month/Year Picker, Stepper, Filter Modal/Drawer) để chụp và đọc Business Rules (`disabled`, min/max, phím tắt, thông báo). Trên web nội bộ chỉ thử trong bộ lọc hoặc màn tạo mới, không bao giờ lưu.
3. **Trang Chi tiết / Chuyển đổi:** khung nội dung, bảng giá/thông số, Sticky CTA, Trust signals.
4. **Mobile Responsive (`375×812`):** `emulate` / `resize_page` trên tab khảo sát để kiểm tra co giãn layout, sticky bar dưới đáy, touch target (`>=44px`); khôi phục hoặc đóng tab sau khi xong.

Lưu ảnh vào `studies/<slug>/screenshots/` (PNG). File trung gian (JSON đo, ảnh cho Bước 3b) để trong **thư mục tạm ngoài thư viện**, ký hiệu `<TMP>`.

### Bước 3: Đo thông số thực tế (`extract-tokens.js`)
Chạy [references/extract-tokens.js](references/extract-tokens.js) trên trang đang mở (không đoán số): `evaluate_script` với `sourcePath: "<SKILL_DIR>/references/extract-tokens.js"` và `filePath: "<TMP>/desktop.json"`. Layout mobile khác biệt thì chạy lại ở `375px`, lưu `<TMP>/mobile.json`. Kết quả gồm:
- Bảng màu (màu `oklch()` / `lab()` / `color()` quy đổi sang hex sRGB, giá trị gốc trong `[...]`).
- Tương phản WCAG: `contrastAudit`, `contrastFailures` (cặp **không đạt AA**, đã xét chữ lớn/thường), `contrastNeedsVisualCheck` (chữ trên ảnh/gradient, đo ở Bước 3b).
- Typography, spacing/gap, border-radius, box-shadow, transition, icon SVG.
- Component Specs (`body`, `header`, `main`, `h1`, `primaryButton`, `firstInput`); `primaryButton` kèm `accentColor` / `onAccentColor` — đối chiếu với ảnh chụp.
- `meta.sampledElements` / `meta.visibleElements`: số đếm là trên mẫu, không phải toàn trang.

### Bước 3b: Đo tương phản chữ trên ảnh/gradient (khi `contrastNeedsVisualCheck` không rỗng)
Làm ngay trên tab vừa đo (chưa tải lại, chưa chạy lại extract-tokens.js), lặp đến khi `remaining` = 0:
1. `evaluate_script` với `sourcePath: "<SKILL_DIR>/references/visual-check.js"`, `filePath: "<TMP>/visual-N.json"` — ẩn chữ cần đo (chỉ trong tab), cuộn tới vị trí, trả về khung chữ.
2. `take_screenshot` **chỉ viewport** (không `fullPage`), PNG, lưu `<TMP>/visual-N.png`.
3. `python3 "<SKILL_DIR>/scripts/contrast_on_image.py" --checks <TMP>/visual-N.json --screenshot <TMP>/visual-N.png --out <TMP>/visual-results.json`

Script báo tỉ lệ tương phản ở bách phân vị 10 kèm PASS/FAIL AA. Mục ngoài màn hình (carousel) hoặc luôn bị thanh dính che nằm trong `skipped`, ghi "không đo được". Kết quả gắn với `runId`: chạy lại extract-tokens.js thì phải làm lại Bước 3b. Xong thì tải lại trang để hiện lại chữ (`navigate_page` `type: "reload"` kèm `initScript`).

### Bước 4: Sinh token tự động, rồi viết study
1. **Sinh `tokens.json`, `tokens.css` và palette/typography của `meta.json` bằng script — không chép tay số liệu:**
   ```bash
   python3 "<SKILL_DIR>/scripts/build_tokens.py" --study-dir ~/Documents/UI-UX-Library/studies/<slug> \
     --measured <TMP>/desktop.json [--measured-mobile <TMP>/mobile.json] [--visual-results <TMP>/visual-results.json]
   ```
   Script gán vai trò màu theo quy tắc cố định và in nguồn của từng vai trò:
   - `bg` = nền của `<body>` nếu nó nằm sau ít nhất một nửa số đoạn chữ so với nền đứng đầu, ngược lại là nền sau nhiều đoạn chữ nhất; `surface` = nền sau chữ phổ biến nhất còn lại (thẻ, panel); `text` = màu chữ phổ biến nhất; `muted` = màu chữ xám kế tiếp, nhạt hơn `text` nhưng ≥ 2:1 trên `bg`; `border` = màu viền phổ biến nhất khác `bg`.
   - `accent` = nền của `primaryButton`, `on-accent` = màu chữ/icon trên nút đó. Màu phổ biến còn lại thành `extra-1…6`.
   - **Đối chiếu bảng vai trò in ra với ảnh chụp.** Sai thì chạy lại với `--role accent=#HEX` hoặc `--role surface=none`. Không sửa tay `tokens.css` / `tokens.json`.
2. **`study.md`** (và tùy chọn `pages/*.md`): đủ 10 mục theo study-template.md, số liệu lấy từ tokens vừa sinh. Đưa mọi cặp trong `contrastFailures` và kết quả FAIL của Bước 3b vào mục 8. Chèn ảnh bằng `![nhãn](screenshots/ten-anh.png)`.
3. **`meta.json`:** đọc [references/meta-and-evaluation.md](references/meta-and-evaluation.md) rồi bổ sung các trường mô tả (title, url, category, tags, mode, style, density, summary, screenshots, highlights), **`evaluation`** bắt buộc (5 tiêu chí × 2 điểm, điểm mạnh/yếu có bằng chứng, cải thiện có `criterion`/`gain`/`priority`) và nên có `designNotes`. Giữ nguyên `palette`, `typography`, `contrastSummary` do script ghi. Ghi cùng nội dung đánh giá vào mục 8 của `study.md`.
4. **Sinh `DESIGN.md` bằng script, sau khi `meta.json` đã có `evaluation`:**
   ```bash
   python3 "<SKILL_DIR>/scripts/build_design_md.py" --study-dir ~/Documents/UI-UX-Library/studies/<slug>
   ```
   Front matter lấy từ `tokens.json` (đã áp `--role`): `accent`→`primary`, `on-accent`→`on-primary`, `bg`→`background`, `surface`→`surface`, `text`→`on-surface`, `muted`→`on-surface-variant`, `border`→`outline`; component tham chiếu token bằng `{colors.primary}`… Phần chữ theo thứ tự mục của chuẩn, lấy diễn giải từ `designNotes`. Không sửa tay `DESIGN.md`: đổi `--role` hoặc `meta.json` rồi chạy lại.
   Có Node.js thì kiểm tra: `npx -y @google/design.md lint ~/Documents/UI-UX-Library/studies/<slug>/DESIGN.md`. Phải 0 lỗi; cảnh báo `orphaned-tokens` với màu thêm bằng `--role` thì chấp nhận được.

### Bước 4b: Kiểm tra dữ liệu nhạy cảm (bắt buộc, kể cả web công khai)
```bash
python3 "<SKILL_DIR>/scripts/check_sensitive.py" ~/Documents/UI-UX-Library/studies/<slug>
```
Script quét `study.md`, `pages/*.md`, `meta.json`, `tokens.json`, `tokens.css`, `DESIGN.md` tìm email, SĐT, CMND/CCCD, số thẻ, JWT, URL chứa token/phiên. Báo lỗi (exit 1) thì che/xóa ở nguồn (`meta.json`, `study.md`…), chạy lại `build_design_md.py` rồi kiểm tra lại. Thông tin đúng là công khai (hotline in trên web công khai) thì thêm `--ignore "<chuỗi>"`. Ảnh chụp không quét được: tự kiểm tra bằng mắt.

### Bước 5: Cập nhật gallery `index.html`
```bash
python3 "<SKILL_DIR>/scripts/build_library.py" --library ~/Documents/UI-UX-Library
```

### Bước 6: Báo cáo cho người dùng
Trả về link tới `study.md`, `tokens.css`, `DESIGN.md` và `index.html` (kèm kết quả lint DESIGN.md nếu đã chạy), điểm đánh giá (x/10, có thể đạt y/10), những phát hiện quan trọng nhất (Layout, Popups/Pickers, Design Tokens, Mobile, Anti-Patterns), những vai trò màu đã chỉnh bằng `--role` (nếu có). Với web nội bộ: danh sách thao tác ghi khóa ghi đã chặn (hoặc "không có") và xác nhận đã đóng tab khảo sát.
