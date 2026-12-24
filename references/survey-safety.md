# An toàn khi khảo sát (đọc hết trước khi bấm bất kỳ thứ gì trên web nội bộ)

Bắt buộc với web nội bộ và mọi trang đang đăng nhập; nên làm cả với web công khai. AI dùng chính phiên đăng nhập (và quyền, kể cả quyền admin) của người dùng, nên mọi cú bấm đều là thao tác thật trên hệ thống đang chạy.

## 1. Mở tab khảo sát có khóa ghi ngay từ lần tải đầu

[write-guard.js](write-guard.js) chặn ngay trong tab mọi request ghi (POST/PUT/PATCH/DELETE qua fetch/XHR, sendBeacon, WebSocket.send), form submit không phải GET, và tự trả lời "Hủy" cho `confirm()`/`prompt()`. Đọc vẫn chạy bình thường. Khóa chỉ có tác dụng khi được cài **trước code của trang**, qua `initScript` của `navigate_page`.

`new_page` không có `initScript`: mở thẳng URL bằng `new_page` thì lần tải đầu **không có khóa**, và trang gửi được request ghi ngay khi khởi động (ghi nhận "đã xem", tự lưu nháp, analytics). Vì vậy luôn mở tab theo 2 bước:

1. `new_page` với `url: "about:blank"`, `background: true` (**không** dùng `isolatedContext`, để giữ phiên đăng nhập).
2. `navigate_page` tới URL thật với `initScript` = `"(" + <nội dung write-guard.js> + ")();"` (đọc file rồi bọc như vậy).

CLI `chrome-devtools` (Edge):
```bash
chrome-devtools new_page about:blank --background --sessionId=<uuid>
chrome-devtools navigate_page <pageId> --url "<URL>" --sessionId=<uuid> \
  --initScript "$(printf '(%s)();' "$(cat "<SKILL_DIR>/references/write-guard.js")")"
```

Kiểm tra ngay sau khi mở: `evaluate_script` với `sourcePath` = write-guard.js trả về trạng thái. Phải có `mode: "before-page-scripts"`; nếu không thì mở lại theo 2 bước trên trước khi làm gì khác.

## 2. Giữ khóa trong suốt phiên

- Mở một link (trang chi tiết, trang khác): đọc `href` rồi `navigate_page` + `initScript`, không click vào link, để trang mới có khóa ngay từ đầu.
- Tải lại trang: `navigate_page` với `type: "reload"` kèm `initScript`.
- Lỡ bấm làm trang chuyển hoặc tải lại thì trang mới **không còn khóa**: chạy lại write-guard.js để kiểm tra; `mode` không phải `before-page-scripts` thì mở lại trang bằng `navigate_page` + `initScript` trước khi bấm tiếp.
- Công cụ trình duyệt không có `initScript`: được xem, cuộn, chụp và đo, nhưng **không bấm** bất kỳ điều khiển nào trên web nội bộ.
- Sau mỗi thao tác, xem `blocked` (chạy lại write-guard.js). Có mục bị chặn nghĩa là thao tác vừa rồi là **ghi dữ liệu**: không thử lại, không tìm cách vượt, ghi vào `study.md` như một quan sát ("nút X gửi POST /path"). Mục bị chặn ngay lúc tải trang (analytics, "đã xem") chỉ cần liệt kê trong báo cáo.
- Tìm kiếm/lọc bị chặn vì trang dùng POST để đọc (vd. GraphQL): ghi nhận và bỏ qua; chỉ tắt khóa cho đúng trang đó khi người dùng đồng ý rõ ràng.

## 3. Hộp thoại

Mọi `evaluate_script` trên web nội bộ dùng `dialogAction: "dismiss"` (mặc định của công cụ là `accept`); hộp thoại hiện ra sau khi bấm thì `handle_dialog` với `dismiss`. Hộp hỏi "Bạn có chắc…?" xuất hiện = vừa bấm vào hành động ghi: hủy và không bấm lại.

## 4. Được làm

Cuộn, hover, mở/đóng menu, dropdown, tab, popup, drawer, date picker (chỉ xem rồi đóng bằng Esc/"Hủy"/"Đóng"), đổi trang danh sách, sắp xếp/lọc/tìm kiếm trên trang danh sách, mở trang chi tiết bằng link xem.

## 5. Không được làm (kể cả khi khóa ghi đang bật)

- Bấm nút hành động: Lưu, Cập nhật, Gửi, Duyệt, Từ chối, Xóa, Hủy đơn, Xuất bản, Kích hoạt, Đồng bộ, Import, Export/Tải báo cáo, Chạy/Run job, Gửi thông báo/email, Thanh toán, Đăng xuất.
- Đổi giá trị trong form sửa bản ghi có sẵn, công tắc bật/tắt (thường tự lưu ngay), sửa trực tiếp trong bảng, kéo thả sắp xếp, tải file lên.
- Phím có thể kích hoạt hành động: Enter trong ô nhập của form, Delete/Backspace khi đang chọn dòng, Ctrl+S. Chỉ dùng Esc, Tab, phím mũi tên bên trong picker đang mở.
- Mở link có dạng hành động (`/delete`, `/logout`, `?action=`, `/approve`, `/export`…), vì link GET không bị khóa ghi chặn.
- Vào khu vực quản trị hệ thống: người dùng & phân quyền, cấu hình, tích hợp/API key, thanh toán — trừ khi người dùng yêu cầu rõ ràng, và khi đó chỉ xem.
- Picker/stepper chỉ thử trong màn hình **tạo mới** hoặc bộ lọc; đóng bằng "Hủy" hoặc đóng tab, không lưu nháp.

**Không chắc một nút có ghi dữ liệu hay không: không bấm, hỏi người dùng.**

## 6. Giới hạn, khuyến nghị, kết thúc

- Tối đa khoảng 15 lần mở trang trên web nội bộ cho một study; cần nhiều hơn thì hỏi người dùng. Không mở hàng loạt trang chi tiết.
- Nếu người dùng có tài khoản chỉ xem hoặc môi trường staging/UAT thì khuyên dùng chúng thay cho tài khoản thật có quyền ghi.
- Kết thúc: đóng tab khảo sát (cùng mọi tab tạm), `stop` phiên CLI nếu dùng. Không để tab nào còn đang thu nhỏ kích thước, ẩn chữ hay che dữ liệu.
- Báo cáo cuối liệt kê các thao tác ghi đã bị chặn (hoặc "không có") và xác nhận đã đóng tab khảo sát.
