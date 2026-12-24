# UIKakashi (`ui-ux-library`)

Agent Skill giúp trích xuất **UI/UX, Business Rules trên các popup/picker, Responsive Mobile (375px), Design Tokens (W3C DTCG + `tokens.css` + **`DESIGN.md`** theo chuẩn mở của Google Labs), Contrast Audit (WCAG AA) và Component Specs** từ bất kỳ website nào (công khai hoặc web nội bộ trên Chrome/Edge), lưu thành thư viện cá nhân và tự động dựng trang gallery `index.html` offline.

## Cấu trúc Skill

```text
.
├── SKILL.md                        # Quy trình cho agent
├── references/
│   ├── extract-tokens.js           # Đo DOM/CSS: màu (cả oklch/lab), WCAG contrast, spacing, motion, icon, component
│   ├── visual-check.js             # Ẩn chữ nằm trên ảnh/gradient để chụp nền phía sau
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
- Mỗi website có thêm `studies/<slug>/DESIGN.md`: design system dạng YAML + markdown, đưa thẳng cho Google Stitch, Claude, Cursor… Kiểm tra theo chuẩn: `npx -y @google/design.md lint DESIGN.md`. Trong gallery, tab **DESIGN.md** có nút Copy.
- Kết quả mặc định lưu tại `~/Documents/UI-UX-Library/` gồm `index.html` (có nút **Copy Prompt (Antigravity)** và **Copy Prompt (Mọi AI khác)** để tái sử dụng nhanh).
