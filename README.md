# UIKakashi (`ui-ux-library`)

Agent Skill giúp trích xuất **UI/UX, Business Rules trên các popup/picker, Responsive Mobile (375px), Design Tokens (W3C DTCG + `tokens.css`), Contrast Audit (WCAG AA) và Component Specs** từ bất kỳ website nào (công khai hoặc web nội bộ trên Chrome/Edge), lưu thành thư viện cá nhân và tự động dựng trang gallery `index.html` offline lấy cảm hứng từ Airbnb.

## Cấu trúc Skill

```text
.
├── SKILL.md                       # Hướng dẫn & quy trình 6 bước cho agent
├── references/
│   ├── extract-tokens.js          # Script đo DOM/CSS, WCAG contrast, spacing, motion, icons
│   └── study-template.md          # Mẫu tài liệu phân tích 10 mục chuẩn UI/UX & BA
└── scripts/
    └── build_library.py           # Script Python thuần sinh gallery index.html offline
```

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
- Kết quả mặc định lưu tại `~/Documents/UI-UX-Library/` gồm `index.html` (có nút **Copy Prompt (Antigravity)** và **Copy Prompt (Mọi AI khác)** để tái sử dụng nhanh).
