# Mẫu tài liệu phân tích UI/UX & BA (`study.md`)

> Kết hợp chiều sâu hệ thống thiết kế của `ui-ux-pro-max` (Style, Pattern, Semantic Tokens, Component CSS Specs, Motion, Anti-Patterns, Checklist) với góc nhìn nghiệp vụ BA (Luồng, Quy tắc biên, Microcopy, Trạng thái). Chỉ ghi các số liệu thực sự đo/quan sát được.

```markdown
# [Tên Website] — Phân tích UI/UX & BA

- **URL:** [https://...]
- **Lĩnh vực / UI Category:** [Ví dụ: Marketplace đặt phòng / SaaS / B2B Admin]
- **Chế độ bề mặt (Mode) & Mật độ (Density):** [Operate / Persuade / Read / Experience · Spacious / Standard / Dense]
- **Phong cách chủ đạo (UI Style):** [Ví dụ: Minimalism + Card-first Search, Light Mode]
- **Ngày trích xuất:** [YYYY-MM-DD]
- **Màn hình & Trạng thái đã khảo sát:** [Desktop Trang chủ, Popup Search/Date/Guest, Bộ lọc, Trang chi tiết, Mobile 375px]

---

## 1. Tóm tắt điều hành (Executive Summary)
[2-3 câu: Sản phẩm giải quyết bài toán gì? Chiến lược chuyển đổi/thao tác cốt lõi là gì? Điểm đáng học nhất?]

---

## 2. Kiến trúc thông tin (IA), Page Pattern & Luồng người dùng chính
- **Page Pattern & Thứ tự khối (Section Order):** [Header → Search/Filter → Carousel/Grid → Floating Banner → Footer]
- **Vị trí CTA & Chiến lược chuyển đổi:** [Ví dụ: Sticky Booking Card bên phải, nút Search pill nổi bật]
- **Cấu trúc điều hướng:** [Tab cấp 1, Menu tài khoản, Breadcrumb/Back]
- **Luồng chính (Primary Flow):**
  1. [...]
  2. [...]
  3. [...]
- **Phân tầng độ phức tạp (Progressive Disclosure):** [Ẩn phần nặng vào Modal/Drawer nào?]

---

## 3. Khảo sát chi tiết Popup, Picker, Bộ lọc & Trạng thái tương tác
> Bắt buộc mở trực tiếp các popup/modal chính để ghi nhận UI và Business Rules.

- **Popup Tìm kiếm / Chọn đối tượng:** [Cách highlight ô active, gợi ý mặc định, icon phân loại]
- **Bộ chọn Ngày / Tháng / Thời gian:** [Lịch 1 hay 2 tháng, tab Linh hoạt, disabled ngày quá khứ, phím tắt, chip ± ngày]
- **Bộ đếm / Nhập liệu có điều kiện:** [Stepper min/max, quy tắc độ tuổi/điều kiện kèm microcopy giải thích]
- **Modal Bộ lọc (Filter Modal) / Trang kết quả (nếu có):** [Phân nhóm lọc, nút đếm kết quả realtime *"Hiển thị X chỗ ở"*, nút Xóa tất cả]
- **Trạng thái tương tác:** [Hover, Focus-visible, Disabled, Loading/Skeleton, Error, Empty state]

---

## 4. Bố cục, Grid & Responsive (`Desktop` vs `Mobile 375px`)
- **Desktop (`1440px+`):** [Header height, padding, container max-width, số cột grid, vùng sticky]
- **Mobile (`375px`):** [Thanh tìm kiếm thu gọn ra sao, số cột card (1 cột hay 2 cột), nút chuyển bản đồ/bộ lọc, bottom bar, touch target >=44px]
- **Giải phẫu Component trung tâm (vd: Card sản phẩm / Bảng dữ liệu):** [Thứ tự thị giác từ trên xuống, mật độ dòng text]

---

## 5. Design Tokens & Semantic CSS Variables
*(Tệp đầy đủ: `tokens.json` và `tokens.css`)*

| Nhóm | Token / Giá trị đo được | Tương phản / Ghi chú sử dụng |
|---|---|---|
| **Primary / Accent** | `[#HEX]` (`--color-accent`) | Nút CTA chính, active pill |
| **Background / Surface** | `[#HEX]` / `[#HEX]` (`--color-bg`, `--color-surface`) | Nền trang / nền phụ / card |
| **Text Primary / Muted** | `[#HEX]` / `[#HEX]` (`--color-text`, `--color-muted`) | Tỷ lệ tương phản đo được (vd: `15.9:1 AA`) |
| **Font Family** | `[Tên font]` | |
| **Typography Scale** | `H1 [px] / H2 [px] / Body [px] / Caption [px]` | kèm `line-height` & `font-weight` |
| **Spacing & Gap Scale** | `[px]` (`gap`, `padding` đo được) | Mức mật độ (Spacious / Standard / Dense) |
| **Border Radius** | `[Card / Button / Input / Pill]` | |
| **Shadow & Border** | `[Giá trị]` | |
| **Motion / Transitions** | `[Duration ms + Easing]` | Hiệu ứng hover/mở popup |

---

## 6. Component Specs (CSS Blueprint tham khảo)
[Ghi lại 3–4 block CSS ngắn gọn đo từ component thật: `.btn-primary`, `.card`, `.input`, `.popover` để tái sử dụng nhanh]

---

## 7. Iconography, Hình ảnh & Microcopy / Trust Signals
- **Iconography:** [Vector SVG hay 3D/Minh họa? Kích thước chuẩn `16px/20px/24px`, `stroke-width`]
- **Hình ảnh:** [Tỷ lệ khung `aspect-ratio`, bo góc, xử lý placeholder/lazy load]
- **Microcopy & Trust Signals:** [Câu chữ minh bạch giá, chính sách hủy, social proof]

---

## 8. Đánh giá UI/UX & chấm điểm (Heuristic Nielsen/Krug + WCAG 2.1 AA)
> Cùng nội dung với `evaluation` trong `meta.json` (tab "Đánh giá UI/UX" của gallery). Mỗi ý phải có bằng chứng đo/quan sát.

**Tổng điểm: [x]/10 · Có thể đạt: [y]/10 sau khi cải thiện**

| Tiêu chí | Điểm | Lý do (bằng chứng) |
|---|---|---|
| Phân cấp thị giác & IA | [0–2] | [...] |
| Popup/Picker & Business Rules | [0–2] | [...] |
| Tính nhất quán token | [0–2] | [...] |
| Accessibility | [0–2] | [Cặp trong `contrastFailures`, kết quả chữ trên ảnh, focus ring, aria-label] |
| Mobile 375px | [0–2] | [...] |

- **Điểm mạnh:** [2–5 ý, vd. skip link, `aria-live`, keyboard nav, contrast 15.9:1 cho chữ chính]
- **Điểm yếu:** [2–5 ý, vd. contrast trên ảnh sáng, vùng chạm nhỏ ở mobile, thiếu thông báo rõ]
- **Cần cải thiện để tăng điểm:**
  1. [Việc cụ thể] — tiêu chí [tên], +[điểm], ưu tiên [Cao/Trung bình/Thấp]
  2. [...]

---

## 9. Anti-Patterns cần tránh (Do NOT Use)
- ❌ [Những thứ không nên làm nếu muốn đạt chuẩn như web này]
- ❌ [Những điểm của web này KHÔNG phù hợp khi áp dụng sang hệ thống nội bộ / B2B]

---

## 10. Bài học áp dụng & Pre-Delivery Checklist
### Bài học áp dụng cho BA / Product
1. **[Bài học 1]:** [...]
2. **[Bài học 2]:** [...]

### Checklist kiểm tra nhanh khi áp dụng
- [ ] Tương phản chữ thường `>= 4.5:1`, icon/viền `>= 3:1`
- [ ] Tất cả nút icon có `aria-label`; có focus ring rõ cho bàn phím
- [ ] Touch target trên mobile `>= 44×44px`, không tràn ngang ở `375px`
- [ ] Hiển thị đủ trạng thái Empty / Loading / Error / Disabled rõ ràng
```
