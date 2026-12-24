# Cài công cụ còn thiếu (Bước 0)

Chỉ đọc file này khi Bước 0 phát hiện thiếu công cụ. Cài xong, người dùng phải mở phiên AI mới để công cụ được nạp.

## Công cụ điều khiển trình duyệt: `chrome-devtools` MCP

Cần Node.js 20.19+ (hoặc 22.12+) và Google Chrome.

- **Claude Code:**
  ```bash
  claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest
  ```
- **Antigravity, Cursor và các AI dùng file cấu hình MCP** (với Antigravity là `mcp_config.json`, vd. `~/.gemini/config/mcp_config.json`): thêm vào `mcpServers`:
  ```json
  "chrome-devtools": { "command": "npx", "args": ["-y", "chrome-devtools-mcp@latest"] }
  ```
- Muốn đọc tab đang mở sẵn (web nội bộ đã đăng nhập): thêm `--autoConnect` vào `args`. Cách này cần Chrome 144+ và bật remote debugging tại `chrome://inspect/#remote-debugging`.
- Đọc tab trên Microsoft Edge: cần thêm CLI `chrome-devtools` (cài cùng gói `chrome-devtools-mcp`, kiểm tra bằng `command -v chrome-devtools`).

## Python 3.9+

- Linux/macOS: cài từ trình quản lý gói hoặc python.org.
- Windows: `winget install Python.Python.3.12`, hoặc tải từ python.org và tick *Add python.exe to PATH*. Nếu `python` mở Microsoft Store hoặc báo "Python was not found" thì máy chưa cài Python thật.
- Script chỉ dùng thư viện chuẩn, không cần `pip install`.

## Node.js

Cần cho `chrome-devtools` MCP khi cài qua `npx`, và để kiểm tra `DESIGN.md` bằng `npx -y @google/design.md lint`. Nếu công cụ trình duyệt đã chạy mà không có Node.js thì chỉ bỏ bước lint và ghi rõ trong báo cáo.
