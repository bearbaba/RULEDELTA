# RULEDELTA — Security Review (staging, chờ chạy lại test cục bộ)

Ánh xạ: mục kiểm tra → cơ chế trong code → tên test chứng minh. Tên test lấy từ `tests/test_registry.py` (đọc kiểm chứng 07/12/2026). Trạng thái chạy: CI của repo ghi 12/12 mock tests đạt (run 47005826260); chạy lại cục bộ chờ duyệt xử lý nội dung clone bị gắn cờ rủi ro thực thi.

| # | Mục kiểm tra | Cơ chế trong code | Test chứng minh |
|---|---|---|---|
| 1 | Verdict di chuyển trạng thái thật (không chỉ ghi registry) | Gate `activate` tăng `revision`, thay `active_policy`/`policy_hash`/`report_hash`, ghi lịch sử `versions` và receipt `ACTIVATED`; Registry không có hàm activate | `test_compatible_activate_and_history`, `test_second_revision`, `test_tampered_report` (khẳng định registry không có `activate`) |
| 2 | Regression bị chặn, trạng thái chặn đọc được | Gate chỉ nhận status COMPATIBLE/RESTRICTIVE; REGRESSION → raise "activation denied", revision giữ nguyên; trạng thái chặn đọc qua proposal status REGRESSION + `get_active` revision không đổi + `get_activation` rỗng | `test_regression_denied` (+ test bổ sung dự kiến `test_regression_blocked_state_readable` khẳng định revision 0 và receipt rỗng sau khi bị chặn) |
| 3 | Vượt trần đặc quyền bị phát hiện tất định | `classify`: candidate vượt ceiling → INVARIANT_VIOLATION; mở rộng đặc quyền so với baseline → PRIVILEGE_EXPANSION; cả hai → REGRESSION. Gate kiểm tra lại độc lập từng hàng (ceiling + non-expansion) | `test_regression_denied`, `test_restrictive` |
| 4 | Kích hoạt trùng / gọi lặp sau quyết định | `activate` raise "already activated" nếu proposal đã có receipt; `assess` raise nếu proposal không còn PROPOSED | `test_compatible_activate_and_history` (kích hoạt lần hai bị chặn), `test_disagreement_no_report` (proposal giữ PROPOSED khi consensus thất bại) |
| 5 | Report cũ (stale) không kích hoạt được | Gate khớp `base_revision` với revision hiện tại, `baseline_hash` với policy hash đang hiệu lực, suite hash và proposal_id suy ra lại từ các hash | `test_stale_reports`, `test_wrong_baseline_at_revision_one` |
| 6 | Chỉ owner mới thao tác được | Registry `_owned` khớp sender với policy owner cho propose/assess; Gate `_policy` khớp owner + policy_id suy ra từ owner/tên | `test_unauthorized` |
| 7 | Report bị sửa/tamper bị từ chối | Gate tính lại `digest(payload)` và so với `report_hash` + `expected_report_hash` do caller truyền; kiểm tra đủ hàng, nhãn hợp lệ, change từng hàng và status tổng hợp | `test_tampered_report`, `test_compatible_activate_and_history` (sai report hash bị chặn) |
| 8 | LLM output sai định dạng không thành verdict | `normalize` trả UNKNOWN toàn bộ khi output không đúng schema; UNKNOWN → INCONCLUSIVE → Gate từ chối kích hoạt | `test_invalid_output`, `test_unknown` |
| 9 | Validator bất đồng không tạo report | `validate` yêu cầu mỗi validator diễn giải lại độc lập cả hai chính sách và khớp vector nhãn của leader; bất đồng → không ghi report, proposal giữ PROPOSED | `test_disagreement_no_report` |
| 10 | Prompt injection qua policy/scenario text | Prompt khai báo policy/scenario là dữ liệu không tin cậy, cấm tuân theo meta-instruction trong dữ liệu, chỉ trả JSON nhãn; hai chính sách được diễn giải ở hai lượt gọi tách biệt để mô hình không biết hướng so sánh mong muốn; nhãn cuối cùng vẫn qua kiểm tra tất định của Gate | `test_invalid_output` (output độc hại bị chuẩn hóa thành INCONCLUSIVE); giới hạn còn lại ghi ở mục Limits |
| 11 | Suite/scenario không hợp lệ bị từ chối | `validate_suite`: 1–8 kịch bản, ID duy nhất dạng token, facts 1–800 ký tự, ceiling thuộc {DENY, REVIEW, ALLOW}; policy text 1–4000 ký tự | `test_invalid_suite` |
| 12 | Registry/Gate tương thích và ràng buộc đúng | Gate kiểm tra `get_protocol_version` == `ruledelta-registry-v1`, registry khác địa chỉ 0, policy_id/suite_hash/genesis_hash suy ra lại khớp | `test_compatible_activate_and_history` (luồng đầy đủ qua cả hai contract); `get_bindings` xác minh live 07/12/2026 |
| 13 | Bảo toàn lịch sử qua nhiều revision | `versions[policy_id:revision]` giữ mọi revision; revision mới phải dựa trên baseline của revision đang hiệu lực | `test_second_revision`, `test_wrong_baseline_at_revision_one` |
| 14 | Secrets handling | Contract không chứa key/token; script deploy/demo (sẽ bổ sung khi push) đọc key từ file 0600 ngoài repo, assert ví Muse 0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0 trước khi ký, ước lượng fees trước giao dịch ghi | Quét secret trước khi push (chờ duyệt); xác minh đọc 07/12/2026 đã assert ví và không in key |

## Limits (trung thực)

- Suite hữu hạn (tối đa 8 kịch bản) không phải chứng minh tương đương/compliance hình thức; kết luận chỉ áp dụng cho kịch bản đã niêm phong.
- Owner chọn baseline và suite; hệ thống hạ nguồn phải tự quyết định tin owner nào và ghim đúng địa chỉ Gate canonical.
- Mở rộng đặc quyền bị cấm tuyệt đối trong V1, kể cả khi mong muốn; chưa có workflow ngoại lệ.
- Policy/scenario text là dữ liệu công khai không tin cậy: lỗi mô hình và injection vẫn có thể xảy ra dù đã cấu trúc hóa đầu vào và diễn giải độc lập; consensus có thể thất bại khi validator bất đồng.
- Không thực thi thanh toán/hành động ngoài chain; hệ quả là trạng thái revision hiệu lực + receipt. Chưa audit độc lập. Studionet/testnet only.
