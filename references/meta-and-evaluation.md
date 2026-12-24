# `meta.json`: các trường, đánh giá UI/UX và `designNotes`

`build_tokens.py` đã ghi sẵn `palette`, `typography`, `contrastSummary`: giữ nguyên, không sửa tay. Agent bổ sung phần mô tả, `evaluation` và (nên có) `designNotes`. `slug` phải trùng tên thư mục `studies/<slug>/`.

## Ví dụ đầy đủ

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

## Đánh giá UI/UX (`evaluation`, bắt buộc)

Hiện ở tab "Đánh giá UI/UX" khi xem chi tiết trong gallery. Chấm 5 tiêu chí theo bảng dưới, mỗi tiêu chí 0–2 điểm (cho phép bước 0.5). Tổng 10 điểm do `build_library.py` tự cộng từ `criteria` — `score` trong ví dụ chỉ để tham khảo, lệch thì script cảnh báo và dùng tổng tiêu chí.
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

## `designNotes` (tùy chọn, cho phần chữ của DESIGN.md)

Mọi trường đều tùy chọn. Viết để phần chữ của `DESIGN.md` có diễn giải thật thay vì chỉ có số đo:

```json
"designNotes": {
  "overview": "Cảm giác thương hiệu, đối tượng, độ dày đặc…",
  "colors": "…", "typography": "…", "layout": "…", "elevation": "…", "shapes": "…", "motion": "…", "components": "…",
  "voice": ["Giọng văn: …", "Nhãn nút: động từ + kết quả, vd. \"Đặt ngay\""],
  "dos": ["Chỉ dùng primary cho một hành động chính mỗi màn hình"],
  "donts": ["Không dùng chữ on-surface-variant dưới 14px"]
}
```

Không có `dos`/`donts` thì `build_design_md.py` lấy từ `evaluation` (điểm mạnh → Do, cải thiện → Do, điểm yếu → Don't). Không có `voice` thì bỏ mục Voice, không tự bịa.
