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

Skill này kết hợp **khảo sát thực tế trên trình duyệt** (`chrome-devtools` MCP / CLI) với **khung chuẩn hóa của `ui-ux-pro-max`** (Style, Page Pattern, W3C DTCG Tokens + CSS Variables, Component Specs, Motion, Contrast Check, Anti-Patterns, Pre-Delivery Checklist) và **tư duy nghiệp vụ BA** (User Flows, Business Rules trên popup/picker, Edge Cases).

- **Thư viện mặc định:** `~/Documents/UI-UX-Library`
- **`<SKILL_DIR>`** trong tài liệu này = thư mục chứa chính file `SKILL.md` này (vd. `~/.claude/skills/ui-ux-library`, `~/.gemini/config/skills/ui-ux-library`, hoặc nơi `npx skills` cài). Luôn gọi script theo đường dẫn tuyệt đối của `<SKILL_DIR>`, không giả định một vị trí cố định.
- **Cấu trúc mỗi website (`studies/<slug>/`):**
  - `meta.json` — Metadata hiển thị ngoài gallery (tên, URL, tags, style, bảng màu, điểm, tóm tắt, danh sách ảnh)
  - `study.md` — Tài liệu phân tích tổng hợp 10 mục chuẩn (xem [references/study-template.md](references/study-template.md))
  - `pages/*.md` — *(Tùy chọn, mô hình Master + Page Overrides)* Phân tích riêng từng màn hình con sâu hơn nếu cần (vd: `pages/search-filters.md`, `pages/checkout.md`)
  - `tokens.json` — Số đo thật từ DOM + tầng **W3C DTCG semantic tokens** (`$value`, `$type`), sinh bởi `scripts/build_tokens.py`
  - `tokens.css` — Biến CSS `:root` (`--color-*`, `--font-*`, `--space-*`, `--radius-*`, `--shadow-*`, `--duration-*`, `--ease-*`), sinh bởi `scripts/build_tokens.py`
  - `DESIGN.md` — Design system theo chuẩn mở [DESIGN.md](https://github.com/google-labs-code/design.md) (Google Labs): front matter YAML (`colors`, `typography`, `rounded`, `spacing`, `motion`, `components`) + quy tắc dùng bằng markdown, sinh bởi `scripts/build_design_md.py`. Đưa thẳng cho Stitch, Claude, Cursor… để dựng giao diện cùng phong cách
  - `screenshots/` — Ảnh chụp đa trạng thái: Desktop, Popups/Pickers, Bộ lọc/Chi tiết, và Mobile (`375px`)

---

## Quy trình bắt buộc

### Bước 0: Kiểm tra công cụ (làm trước mọi bước, mỗi phiên một lần)
1. **Công cụ điều khiển trình duyệt (bắt buộc).** Cần các thao tác: mở trang/tab, chạy JavaScript trên trang (`evaluate_script`, đọc được file qua `sourcePath` hoặc dán nội dung file), chụp ảnh viewport (`take_screenshot`) và giả lập kích thước màn hình (`emulate` / `resize_page`). Thường là `chrome-devtools` MCP; công cụ trình duyệt khác có đủ các thao tác này cũng dùng được.
   - **Không có công cụ nào như vậy:** DỪNG LẠI, báo người dùng cài rồi mở phiên mới. **Không** đo đoán, không lấy số liệu từ trí nhớ hay từ mã nguồn tải về bằng HTTP. Hướng dẫn cài:
     - Claude Code: `claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest`
     - Antigravity, Cursor và các AI dùng file cấu hình MCP (với Antigravity là `mcp_config.json`, vd. `~/.gemini/config/mcp_config.json`): thêm vào `mcpServers`:
       ```json
       "chrome-devtools": { "command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"] }
       ```
     - Cần Node.js 20.19+ (hoặc 22.12+) và Google Chrome. Muốn đọc tab đang mở sẵn (web nội bộ đã đăng nhập) thì thêm `--autoConnect` vào `args`; cách này cần Chrome 144+ và bật remote debugging tại `chrome://inspect/#remote-debugging`.
2. **Python 3.9 trở lên (bắt buộc).** Chạy `python3 --version`; trên Windows lệnh này thường không có, thử `py -3 --version` rồi `python --version`. Dùng lệnh nào chạy được (và ≥ 3.9) cho **mọi lệnh `python3` trong tài liệu này**, ví dụ trên Windows: `py -3 "<SKILL_DIR>\scripts\build_tokens.py" ...`. Không có Python thì dừng và báo người dùng cài (python.org, hoặc `winget install Python.Python.3.12` trên Windows). Script chỉ dùng thư viện chuẩn, không cần `pip install`.
   - Nếu `python` mở Microsoft Store hoặc báo "Python was not found" thì máy chưa cài Python thật.
3. **Node.js** — cần cho `chrome-devtools` MCP khi cài qua `npx`, và để kiểm tra `DESIGN.md` bằng `npx @google/design.md lint`. Nếu công cụ trình duyệt đã chạy mà không có Node.js thì chỉ bỏ bước lint và ghi rõ trong báo cáo.

### Bước 1: Xác định mục tiêu & nguồn truy cập
1. Xác định `url` (hoặc tab đang mở trên Chrome/Edge), `slug` (viết thường nối bằng `-`, ví dụ `airbnb-com-vn`), và thư mục thư viện (`--library`, mặc định `~/Documents/UI-UX-Library`). Tên thư mục `studies/<slug>/` phải trùng với `slug` trong `meta.json`.
2. Chọn cách đọc trang phù hợp (**luôn ở chế độ chỉ đọc**, tuyệt đối không submit/sửa/xóa dữ liệu thật trên web nội bộ):
   - **Tab đang mở trên Chrome:** dùng `chrome-devtools` MCP (`list_pages` để lấy URL của tab đó). **Không thao tác trên chính tab người dùng đang làm việc:** mở **tab khảo sát riêng** cùng URL (`new_page` với `background: true`, **không** dùng `isolatedContext` để giữ phiên đăng nhập) và làm mọi việc trên tab này, theo mục "An toàn khi khảo sát" bên dưới.
   - **Tab đang mở trên Microsoft Edge:** dùng CLI `chrome-devtools` (tìm bằng `command -v chrome-devtools`) với `--autoConnect --userDataDir=<thư mục profile Edge>` (Linux thường là `~/.config/microsoft-edge`, Windows `%LOCALAPPDATA%\Microsoft\Edge\User Data`, macOS `~/Library/Application Support/Microsoft Edge`) và `--sessionId=<uuid>` (luôn `stop` sau khi xong); cũng mở tab khảo sát riêng như trên, cài khóa ghi bằng `navigate_page <pageId> --url <URL> --initScript "$(printf '(%s)();' "$(cat "<SKILL_DIR>/references/write-guard.js")")"`. Nếu không có CLI hoặc không kết nối được, hỏi người dùng thay vì đoán đường dẫn.
   - **Web công khai chưa mở sẵn:** mở tab nền (`new_page` với `background: true` để không làm phiền tab của người dùng) hoặc dùng công cụ trình duyệt riêng của AI đang chạy (vd. `browser` subagent trên Antigravity) nếu nó có đủ thao tác ở Bước 0, và đóng tab tạm sau khi chụp/đo xong.

3. **An toàn khi khảo sát (bắt buộc với web nội bộ và mọi trang đang đăng nhập; nên làm cả với web công khai).** AI dùng chính phiên đăng nhập (và quyền, kể cả quyền admin) của người dùng, nên mọi cú bấm đều là thao tác thật trên hệ thống đang chạy.
   - **Khóa ghi trên tab khảo sát — [references/write-guard.js](references/write-guard.js).** Mỗi lần mở/chuyển trang trên tab khảo sát đều đi qua `navigate_page` kèm `initScript` = `"(" + <nội dung write-guard.js> + ")();"` (đọc file rồi bọc như vậy). Script chặn ngay trong tab mọi request ghi (POST/PUT/PATCH/DELETE qua fetch/XHR, sendBeacon, WebSocket.send), form submit không phải GET, và tự trả lời "Hủy" cho `confirm()`/`prompt()`. Đọc vẫn chạy bình thường.
     - Muốn mở một link (trang chi tiết, trang khác): đọc `href` rồi `navigate_page` + `initScript`, không click vào link, để trang mới có khóa ngay từ đầu. Tải lại trang cũng dùng `navigate_page` (`type: "reload"`) kèm `initScript`.
     - Lỡ bấm làm trang chuyển hoặc tải lại thì trang mới **không còn khóa**: sau mỗi lần như vậy, chạy `evaluate_script` với `sourcePath` = write-guard.js để kiểm tra. Nếu `mode` không phải `before-page-scripts` thì mở lại trang bằng `navigate_page` + `initScript` trước khi bấm tiếp.
     - Công cụ trình duyệt không có `initScript`: được xem, cuộn, chụp và đo, nhưng **không bấm** bất kỳ điều khiển nào trên web nội bộ.
     - Sau mỗi thao tác, xem `blocked` (chạy lại write-guard.js trả về trạng thái). Có mục bị chặn nghĩa là thao tác vừa rồi là **ghi dữ liệu**: không thử lại, không tìm cách vượt, ghi vào `study.md` như một quan sát ("nút X gửi POST /path").
     - Tìm kiếm/lọc bị chặn vì trang dùng POST để đọc (vd. GraphQL): ghi nhận và bỏ qua; chỉ tắt khóa cho đúng trang đó khi người dùng đồng ý rõ ràng.
   - **Hộp thoại:** mọi `evaluate_script` trên web nội bộ dùng `dialogAction: "dismiss"`; hộp thoại hiện ra sau khi bấm thì `handle_dialog` với `dismiss`. Hộp hỏi "Bạn có chắc…?" xuất hiện = vừa bấm vào hành động ghi: hủy và không bấm lại.
   - **Được làm:** cuộn, hover, mở/đóng menu, dropdown, tab, popup, drawer, date picker (chỉ xem rồi đóng bằng Esc/"Hủy"/"Đóng"), đổi trang danh sách, sắp xếp/lọc/tìm kiếm trên trang danh sách, mở trang chi tiết bằng link xem.
   - **Không được làm (kể cả khi khóa ghi đang bật):**
     - Bấm nút hành động: Lưu, Cập nhật, Gửi, Duyệt, Từ chối, Xóa, Hủy đơn, Xuất bản, Kích hoạt, Đồng bộ, Import, Export/Tải báo cáo, Chạy/Run job, Gửi thông báo/email, Thanh toán, Đăng xuất.
     - Đổi giá trị trong form sửa bản ghi có sẵn, công tắc bật/tắt (thường tự lưu ngay), sửa trực tiếp trong bảng, kéo thả sắp xếp, tải file lên.
     - Phím có thể kích hoạt hành động: Enter trong ô nhập của form, Delete/Backspace khi đang chọn dòng, Ctrl+S. Chỉ dùng Esc, Tab, phím mũi tên bên trong picker đang mở.
     - Mở link có dạng hành động (`/delete`, `/logout`, `?action=`, `/approve`, `/export`…), vì link GET không bị khóa ghi chặn.
     - Vào khu vực quản trị hệ thống: người dùng & phân quyền, cấu hình, tích hợp/API key, thanh toán — trừ khi người dùng yêu cầu rõ ràng, và khi đó chỉ xem.
     - Picker/stepper chỉ thử trong màn hình **tạo mới** hoặc bộ lọc; đóng bằng "Hủy" hoặc đóng tab, không lưu nháp.
   - **Không chắc một nút có ghi dữ liệu hay không: không bấm, hỏi người dùng.**
   - **Giới hạn:** tối đa khoảng 15 lần mở trang trên web nội bộ cho một study; cần nhiều hơn thì hỏi người dùng. Không mở hàng loạt trang chi tiết.
   - **Khuyến nghị cho người dùng:** nếu có tài khoản chỉ xem hoặc môi trường staging/UAT thì dùng chúng thay cho tài khoản thật có quyền ghi.
   - **Kết thúc:** đóng tab khảo sát (cùng mọi tab tạm), `stop` phiên CLI nếu dùng. Không để tab nào còn đang thu nhỏ kích thước, ẩn chữ hay che dữ liệu.

### Bước 2: Khảo sát 4 góc độ thực tế (Không dừng ở 1 màn hình tĩnh)
**Chuẩn bị trang trước khi chụp/đo:**
- **Cookie banner / popup quảng cáo:** trên web công khai, đóng bằng nút "Từ chối"/"Đóng" (không bấm "Đồng ý" thay người dùng). Trên web nội bộ, chỉ bấm những gì mục "An toàn khi khảo sát" cho phép.
- **Nội dung tải dần (lazy load):** cuộn từ từ xuống cuối trang rồi cuộn lại đầu trang trước khi chạy Bước 3, để ảnh/thẻ bên dưới đã được render.
- **Trang cần đăng nhập:** chỉ dùng phiên đăng nhập sẵn có của người dùng; không nhập mật khẩu. Nếu bị chặn, dừng lại và báo người dùng.
- **Dark mode:** nếu site có chế độ tối, ghi nhận và (nếu chuyển được mà không lưu thiết lập vào tài khoản) đo thêm một lượt ở chế độ tối.

**Bảo mật dữ liệu (bắt buộc với web nội bộ):** Ảnh chụp, `study.md` và số đo chỉ được chứa giao diện, không được lộ dữ liệu thật.
1. Trước mỗi lần chụp/đo, chạy [references/mask-sensitive.js](references/mask-sensitive.js) (`evaluate_script`, `sourcePath: "<SKILL_DIR>/references/mask-sensitive.js"`). Script tự che email, SĐT, CMND/CCCD, số thẻ, số tiền VND và giá trị ô nhập — chỉ trong tab, không gửi gì về server.
2. Script **không nhận ra tên người, địa chỉ, ghi chú tự do**: che thủ công bằng `evaluate_script` (đổi `textContent` của các ô đó thành `Nguyễn Văn A`, `Địa chỉ mẫu`…).
3. Xem lại ảnh chụp trước khi lưu; ảnh còn lộ dữ liệu thì không lưu và ghi chú trong `study.md`. Không ghi token, cookie, URL có tham số phiên vào bất kỳ tệp nào. Script che cả **giá trị ô nhập** trong tab: chỉ chạy trên tab khảo sát (đang khóa ghi), không bao giờ trên tab người dùng đang làm việc, và đóng tab sau khi xong.
Với web công khai, không cần bước này (giá bán, hotline… là một phần của giao diện).

Khảo sát tối thiểu **4 góc nhìn** sau, chỉ với các thao tác mà mục "An toàn khi khảo sát" (Bước 1) cho phép:
1. **Desktop Overview (`1440px+`):** Trang chủ / Danh sách chính — cấu trúc điều hướng, hero/search, mật độ thẻ/bảng.
2. **Popup, Picker & Bộ lọc tương tác:** Bấm mở các popup chính (Search gợi ý, Date/Month/Year Picker, Guest/Quantity Stepper, Filter Modal/Drawer) để chụp ảnh và đọc Business Rules — trên web nội bộ chỉ thử trong bộ lọc hoặc màn tạo mới, không bao giờ lưu — (`disabled`, giới hạn min/max, phím tắt, thông báo).
3. **Trang Chi tiết / Chuyển đổi (Detail / Conversion):** Khung nội dung chi tiết, bảng giá/thông số, Sticky CTA bar, Trust signals.
4. **Mobile Responsive (`375×812`):** Dùng `emulate` / `resize_page` sang `375x812` (trên tab tạm, nhớ khôi phục hoặc đóng tab tạm) để chụp và kiểm tra cách co giãn layout, sticky bar dưới đáy và touch target (`>=44px`).

Lưu ảnh vào `studies/<slug>/screenshots/` (PNG). Các file trung gian (JSON đo, ảnh dùng cho Bước 3b) để trong một **thư mục tạm ngoài thư viện**, ký hiệu `<TMP>` bên dưới.

### Bước 3: Đo thông số kỹ thuật thực tế (`extract-tokens.js`)
Chạy [references/extract-tokens.js](references/extract-tokens.js) trên trang đang mở (không đoán số): `evaluate_script` với `sourcePath: "<SKILL_DIR>/references/extract-tokens.js"` và `filePath: "<TMP>/desktop.json"`. Nếu layout mobile khác biệt, chạy lại ở `375px` và lưu `<TMP>/mobile.json`. Kết quả gồm:
- Bảng màu (backgrounds, text, borders). Màu `oklch()` / `lab()` / `color()` được quy đổi sang hex sRGB, giá trị gốc nằm trong `[...]`.
- Tương phản WCAG: `contrastAudit` (theo tần suất), `contrastFailures` (các cặp **không đạt AA**, đã xét chữ lớn/thường), `contrastNeedsVisualCheck` (chữ nằm trên ảnh/gradient — không tính được từ CSS, đo ở Bước 3b).
- Typography, spacing/gap, border-radius, box-shadow, transition, icon SVG.
- Component Specs (`body`, `header`, `main`, `h1`, `primaryButton`, `firstInput`). `primaryButton` là nút có nền màu (ưu tiên màu thương hiệu, rồi nút trong `<main>`, rồi nút lớn nhất), kèm `accentColor` / `onAccentColor` — đối chiếu với ảnh chụp.
- `meta.sampledElements` / `meta.visibleElements`: số đếm là trên mẫu, không phải toàn trang.

### Bước 3b: Đo tương phản chữ trên ảnh/gradient (khi `contrastNeedsVisualCheck` không rỗng)
Làm ngay trên tab vừa đo (chưa tải lại, chưa chạy lại extract-tokens.js), lặp đến khi `remaining` = 0:
1. `evaluate_script` với `sourcePath: "<SKILL_DIR>/references/visual-check.js"`, `filePath: "<TMP>/visual-N.json"` — script ẩn chữ cần đo (chỉ trong tab), cuộn tới vị trí và trả về khung chữ.
2. `take_screenshot` **chỉ viewport** (không `fullPage`), định dạng PNG, lưu `<TMP>/visual-N.png`.
3. `python3 "<SKILL_DIR>/scripts/contrast_on_image.py" --checks <TMP>/visual-N.json --screenshot <TMP>/visual-N.png --out <TMP>/visual-results.json`

Script báo tỉ lệ tương phản ở bách phân vị 10 (vùng nền tệ nhất quyết định) kèm PASS/FAIL AA. Mục nằm ngoài màn hình (carousel) hoặc luôn bị header/thanh dính che được trả về trong `skipped` và ghi "không đo được" trong tóm tắt. Kết quả gắn với mã lần đo (`runId`): nếu chạy lại extract-tokens.js thì phải làm lại Bước 3b, `build_tokens.py` sẽ bỏ qua kết quả lệch lần đo. Xong thì tải lại trang để hiện lại chữ (`navigate_page` `type: "reload"` kèm `initScript` khóa ghi nếu còn khảo sát tiếp).

### Bước 4: Sinh token tự động, rồi viết study
1. **Sinh `tokens.json`, `tokens.css` và palette/typography của `meta.json` bằng script — không chép tay số liệu:**
   ```bash
   python3 "<SKILL_DIR>/scripts/build_tokens.py" --study-dir ~/Documents/UI-UX-Library/studies/<slug> \
     --measured <TMP>/desktop.json [--measured-mobile <TMP>/mobile.json] [--visual-results <TMP>/visual-results.json]
   ```
   Script gán vai trò màu theo quy tắc cố định và in nguồn của từng vai trò:
   - `bg` = nền thực tế nằm sau nhiều đoạn chữ nhất; `surface` = nền sau chữ phổ biến kế tiếp; `text` = màu chữ phổ biến nhất; `muted` = màu chữ xám kế tiếp, nhạt hơn `text` nhưng vẫn ≥ 2:1 trên `bg`; `border` = màu viền phổ biến nhất khác màu `bg`.
   - `accent` = màu nền của `primaryButton` (nút có màu thương hiệu được ưu tiên hơn nút xám; lấy cả màu ở lớp con hoặc gradient), `on-accent` = màu chữ/icon hiển thị trên nút đó. Các màu phổ biến còn lại thành `extra-1…6`, không gán vai trò.
   - **Đối chiếu bảng vai trò in ra với ảnh chụp.** Sai thì chạy lại với `--role accent=#HEX` hoặc `--role surface=none`. Không sửa tay `tokens.css` / `tokens.json`.
2. **`study.md`** (và tùy chọn `pages/*.md`): viết đủ 10 mục theo [references/study-template.md](references/study-template.md). Số liệu trong study lấy từ `tokens.css` / `tokens.json` vừa sinh. Đưa mọi cặp trong `contrastFailures` và kết quả FAIL của Bước 3b vào mục 8. Có thể chèn ảnh bằng `![nhãn](screenshots/ten-anh.png)`.
3. **`meta.json`**: bổ sung các trường mô tả (title, url, category, tags, mode, style, density, summary, screenshots, highlights) và **`evaluation`** (chấm điểm, điểm mạnh, điểm yếu, cải thiện — xem bên dưới). Giữ nguyên `palette`, `typography`, `contrastSummary` do script ghi. `slug` phải trùng tên thư mục. Ví dụ đầy đủ:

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
  "score": "8.5/10",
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
  ],
  "evaluation": {
    "criteria": [
      { "name": "Phân cấp thị giác & IA", "score": 2, "max": 2, "note": "Thanh tìm kiếm pill là điểm nhìn đầu tiên; CTA hồng duy nhất trên màn hình." },
      { "name": "Popup/Picker & Business Rules", "score": 2, "max": 2, "note": "Date picker khóa ngày quá khứ; stepper khách có min/max kèm giải thích." },
      { "name": "Tính nhất quán token", "score": 1.5, "max": 2, "note": "Scale khoảng cách 8/16/24 gọn, nhưng có 4 mức xám chữ gần nhau." },
      { "name": "Accessibility", "score": 1, "max": 2, "note": "3 cặp trong contrastFailures (#6C6C6C trên #F7F7F7 = 4.2:1)." },
      { "name": "Mobile 375px", "score": 2, "max": 2, "note": "Không tràn ngang; bottom bar 64px, touch target ≥ 44px." }
    ],
    "strengths": [
      "Search-first: một ô tìm kiếm 3 bước (Địa điểm → Thời gian → Khách) gom toàn bộ luồng chính.",
      "Business rule hiển thị ngay trong picker, không đợi submit mới báo lỗi."
    ],
    "weaknesses": [
      "Chữ phụ #6C6C6C trên nền #F7F7F7 chỉ đạt 4.2:1 (cần 4.5:1).",
      "Nút mũi tên carousel 28×28px nhỏ hơn touch target 44px."
    ],
    "improvements": [
      { "action": "Đổi chữ phụ trên nền #F7F7F7 sang #5E5E5E (≥ 4.5:1).", "criterion": "Accessibility", "gain": 0.5, "priority": "Cao" },
      { "action": "Tăng vùng bấm nút carousel lên 44×44px (giữ icon 28px).", "criterion": "Accessibility", "gain": 0.5, "priority": "Trung bình" },
      { "action": "Gộp 4 mức xám chữ thành 2 token text/muted.", "criterion": "Tính nhất quán token", "gain": 0.5, "priority": "Thấp" }
    ]
  }
}
```

**Đánh giá UI/UX (`evaluation`, bắt buộc) — hiện ở tab "Đánh giá UI/UX" khi xem chi tiết trong gallery.** Chấm 5 tiêu chí theo bảng dưới, mỗi tiêu chí 0–2 điểm (cho phép bước 0.5). Tổng 10 điểm do `build_library.py` tự cộng từ `criteria` — `score` ở trên chỉ để tham khảo, lệch thì script cảnh báo và dùng tổng tiêu chí.
- `criteria[].name`: dùng đúng tên tiêu chí trong bảng; `note`: lý do chấm, dẫn số liệu/ảnh cụ thể.
- `strengths` / `weaknesses`: 2–5 ý mỗi loại, mỗi ý phải có bằng chứng (giá trị đo, cặp màu, kích thước, màn hình nào) — không viết chung chung kiểu "giao diện đẹp".
- `improvements`: việc cụ thể làm được để tăng điểm. Mỗi việc ghi `criterion` (tiêu chí được cộng), `gain` (số điểm tăng thêm; tổng `gain` của một tiêu chí không vượt quá phần còn thiếu đến 2 điểm) và `priority` (`Cao` / `Trung bình` / `Thấp`). Mọi tiêu chí dưới 2 điểm phải có ít nhất một cải thiện. Gallery hiển thị "Có thể đạt X/10" từ tổng `gain`.
- Ghi cùng nội dung vào mục 8 của `study.md` (bảng điểm + điểm mạnh/yếu + cải thiện).

**Thang chấm (10 điểm = 5 tiêu chí × 2 điểm):**

| Tiêu chí | 2 điểm | 1 điểm | 0 điểm |
|---|---|---|---|
| Phân cấp thị giác & IA | Luồng chính rõ ngay màn đầu | Rõ nhưng có khối gây nhiễu | Khó tìm hành động chính |
| Popup/Picker & Business Rules | Có ràng buộc + microcopy giải thích | Có ràng buộc, thiếu giải thích | Không có/không nhất quán |
| Tính nhất quán token | Scale màu/khoảng cách/bo góc gọn, lặp lại | Có scale nhưng nhiều giá trị lẻ | Giá trị rời rạc |
| Accessibility | `contrastFailures` rỗng, có focus ring, nút icon có nhãn | 1–3 lỗi nhỏ | Lỗi tương phản ở nội dung chính |
| Mobile 375px | Không tràn ngang, touch target ≥44px | Lỗi nhỏ | Vỡ layout |

**Cuối Bước 4 — sinh `DESIGN.md` (chuẩn DESIGN.md của Google Labs) bằng script, sau khi `meta.json` đã có `evaluation`:**
```bash
python3 "<SKILL_DIR>/scripts/build_design_md.py" --study-dir ~/Documents/UI-UX-Library/studies/<slug>
```
- Front matter lấy từ `tokens.json` (đã áp `--role`): `accent`→`primary`, `on-accent`→`on-primary`, `bg`→`background`, `surface`→`surface`, `text`→`on-surface`, `muted`→`on-surface-variant`, `border`→`outline`. Màu `extra-*` chưa rõ vai trò không thành token, chỉ được liệt kê trong phần chữ. Component (`page`, `card`, `text-secondary`, `divider`, `button-primary`) tham chiếu token bằng `{colors.primary}`… để linter kiểm được tương phản.
- Phần chữ theo đúng thứ tự mục của chuẩn (Overview → Colors → Typography → Layout → Elevation & Depth → Shapes → Motion → Voice & Content Strategy → Components → Do's and Don'ts). Nên viết thêm `designNotes` trong `meta.json` để phần chữ có diễn giải thật, mọi trường đều tùy chọn:
  ```json
  "designNotes": {
    "overview": "Cảm giác thương hiệu, đối tượng, độ dày đặc…",
    "colors": "…", "typography": "…", "layout": "…", "elevation": "…", "shapes": "…", "motion": "…", "components": "…",
    "voice": ["Giọng văn: …", "Nhãn nút: động từ + kết quả, vd. \"Đặt ngay\""],
    "dos": ["Chỉ dùng primary cho một hành động chính mỗi màn hình"],
    "donts": ["Không dùng chữ on-surface-variant dưới 14px"]
  }
  ```
  Không có `dos`/`donts` thì script lấy từ `evaluation` (điểm mạnh → Do, cải thiện → Do, điểm yếu → Don't). Không có `voice` thì bỏ mục Voice, không tự bịa.
- Không sửa tay `DESIGN.md`: đổi `--role` hoặc `meta.json` rồi chạy lại script.
- Có Node.js thì kiểm tra theo chuẩn: `npx -y @google/design.md lint ~/Documents/UI-UX-Library/studies/<slug>/DESIGN.md`. Phải 0 lỗi; cảnh báo `orphaned-tokens` với màu tự thêm bằng `--role` thì chấp nhận được.

### Bước 4b: Kiểm tra dữ liệu nhạy cảm (bắt buộc, kể cả web công khai)
```bash
python3 "<SKILL_DIR>/scripts/check_sensitive.py" ~/Documents/UI-UX-Library/studies/<slug>
```
Script quét `study.md`, `pages/*.md`, `meta.json`, `tokens.json`, `tokens.css`, `DESIGN.md` tìm email, SĐT, CMND/CCCD, số thẻ, JWT, URL chứa token/phiên. Báo lỗi (exit 1) thì che/xóa ở nguồn (`meta.json`, `study.md`…), chạy lại `build_design_md.py` rồi kiểm tra lại. Thông tin đúng là công khai (hotline in trên web công khai) thì thêm `--ignore "<chuỗi>"`. Ảnh chụp không quét được: tự kiểm tra bằng mắt.

### Bước 5: Cập nhật trang Gallery `index.html`
```bash
python3 "<SKILL_DIR>/scripts/build_library.py" --library ~/Documents/UI-UX-Library
```

### Bước 6: Báo cáo cho người dùng
Trả về link trực tiếp tới `study.md`, `tokens.css`, `DESIGN.md` và `index.html` (kèm kết quả lint DESIGN.md nếu đã chạy), kèm điểm đánh giá (x/10, có thể đạt y/10), tóm tắt những phát hiện quan trọng nhất (Layout, Popups/Pickers, Design Tokens, Mobile, Anti-Patterns) nói rõ những vai trò màu đã chỉnh tay bằng `--role` (nếu có), và với web nội bộ: danh sách thao tác ghi mà khóa ghi đã chặn (hoặc "không có"), xác nhận đã đóng tab khảo sát.
