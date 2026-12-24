# UIKakashi (`ui-ux-library`)

Agent Skill giúp trích xuất **UI/UX, Business Rules trên các popup/picker, Responsive Mobile (375px), Design Tokens (W3C DTCG + `tokens.css` + **`DESIGN.md`** theo chuẩn mở của Google Labs), Contrast Audit (WCAG AA) và Component Specs** từ bất kỳ website nào (công khai hoặc web nội bộ trên Chrome/Edge), lưu thành thư viện cá nhân và tự động dựng trang gallery `index.html` offline.

## Cấu trúc Skill

```text
.
├── SKILL.md                        # Quy trình cho agent
├── references/
│   ├── extract-tokens.js           # Đo DOM/CSS: màu (cả oklch/lab), WCAG contrast, spacing, motion, icon, component
│   ├── visual-check.js             # Ẩn chữ nằm trên ảnh/gradient để chụp nền phía sau
│   ├── write-guard.js              # Khóa ghi trên tab khảo sát: chặn POST/PUT/DELETE, form submit, tự trả lời "Hủy" cho confirm
│   ├── mask-sensitive.js           # Che email/SĐT/CCCD/số thẻ/số tiền trên màn hình trước khi chụp (web nội bộ)
│   └── study-template.md           # Mẫu tài liệu phân tích 10 mục UI/UX & BA
├── scripts/
│   ├── build_tokens.py             # Sinh tokens.json (DTCG) + tokens.css + palette trong meta.json từ số đo
│   ├── build_design_md.py          # Sinh DESIGN.md (chuẩn google-labs-code/design.md) từ tokens.json + meta.json
│   ├── contrast_on_image.py        # Đo tương phản chữ trên ảnh từ ảnh chụp PNG
│   ├── check_sensitive.py          # Quét study tìm dữ liệu cá nhân/bí mật trước khi lưu
│   └── build_library.py            # Sinh gallery index.html offline
└── evals/
    └── trigger-evals.json          # 22 câu lệnh kiểm tra skill có được gọi đúng lúc (định dạng skill-creator)
```

Tất cả script Python chỉ dùng thư viện chuẩn (Python 3.9+), không cần cài thêm gì.

## Yêu cầu trước khi dùng

Skill **không phụ thuộc skill nào khác**, nhưng AI cần điều khiển được trình duyệt để mở web, chụp ảnh và đo giao diện. Thiếu công cụ này, skill sẽ dừng và hướng dẫn cài thay vì đoán số liệu.

| Thành phần | Bắt buộc | Dùng để |
|---|---|---|
| `chrome-devtools` MCP + Google Chrome | Có | Mở trang, chạy script đo, chụp ảnh, giả lập mobile 375px |
| Python 3.9+ | Có | Sinh tokens, DESIGN.md, quét dữ liệu nhạy cảm, dựng gallery |
| Node.js 20.19+ / 22.12+ | Có nếu cài MCP qua `npx` | Chạy `chrome-devtools-mcp`, kiểm tra DESIGN.md (`npx @google/design.md lint`) |
| CLI `chrome-devtools` | Chỉ khi đọc tab trên Microsoft Edge | Kết nối tới Edge đang mở |

### Cài `chrome-devtools` MCP

**Claude Code:**
```bash
claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest
```

**Antigravity, Cursor và các AI dùng file cấu hình MCP** (Antigravity: `mcp_config.json`, ví dụ `~/.gemini/config/mcp_config.json`), thêm vào `mcpServers`:
```json
{
  "mcpServers": {
    "chrome-devtools": { "command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"] }
  }
}
```
Muốn AI đọc tab đang mở sẵn (web nội bộ đã đăng nhập), thêm `"--autoConnect"` vào `args` (cần Chrome 144+ và bật remote debugging tại `chrome://inspect/#remote-debugging`). Cài xong, mở phiên AI mới để công cụ được nạp.

### Python trên Windows
Windows thường không có lệnh `python3`. Skill tự thử `python3` → `py -3` → `python`. Nếu chưa có Python: `winget install Python.Python.3.12` (hoặc tải từ python.org, nhớ tick *Add python.exe to PATH*).

## Cài đặt vào Claude Code

### Linux / macOS
```bash
git clone https://github.com/badaoboy99/UIKakashi.git ~/.claude/skills/ui-ux-library
```

### Windows (PowerShell)
```powershell
git clone https://github.com/badaoboy99/UIKakashi.git "$env:USERPROFILE\.claude\skills\ui-ux-library"
```

## Cài đặt vào Antigravity

### Linux / macOS
```bash
git clone https://github.com/badaoboy99/UIKakashi.git ~/.gemini/config/skills/ui-ux-library
```

### Windows (PowerShell)
```powershell
git clone https://github.com/badaoboy99/UIKakashi.git "$env:USERPROFILE\.gemini\config\skills\ui-ux-library"
```

### Hoặc cài qua Skills CLI (cho các AI agent hỗ trợ chuẩn Agent Skills)
```bash
npx skills add https://github.com/badaoboy99/UIKakashi.git --skill ui-ux-library
```

## Cách sử dụng
- Mở cuộc hội thoại mới trong Antigravity và gõ:
  ```text
  /ui-ux-library https://example.com
  ```
- Hoặc với web nội bộ đang mở sẵn trên Chrome/Edge:
  ```text
  /ui-ux-library Trích xuất UI/UX tab "<tên tab>" đang mở trên Chrome/Edge (chế độ chỉ đọc)
  ```
- **An toàn với hệ thống đang chạy:** skill luôn khảo sát trên một tab riêng có khóa ghi (`write-guard.js` chạy trước code của trang, chặn mọi request ghi dữ liệu và tự trả lời "Hủy" cho hộp xác nhận), kèm danh sách nút/thao tác cấm bấm và giới hạn số trang. Báo cáo cuối liệt kê những thao tác ghi đã bị chặn. Nếu có tài khoản chỉ xem hoặc môi trường UAT, nên dùng chúng khi khảo sát web nội bộ.
- Mỗi website có thêm `studies/<slug>/DESIGN.md`: design system dạng YAML + markdown, đưa thẳng cho Google Stitch, Claude, Cursor… Kiểm tra theo chuẩn: `npx -y @google/design.md lint DESIGN.md`. Trong gallery, tab **DESIGN.md** có nút **Tải DESIGN.md** (tải file về máy) và Copy.
- Kết quả mặc định lưu tại `~/Documents/UI-UX-Library/` gồm `index.html` (có nút **Copy Prompt (Antigravity)** và **Copy Prompt (Mọi AI khác)** để tái sử dụng nhanh).
