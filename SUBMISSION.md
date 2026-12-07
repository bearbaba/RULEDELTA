# RULEDELTA — Intelligent Contract Submission Package (STAGING, chờ duyệt chạy test/demo mới)

> Trạng thái đóng gói 07/12/2026: bản staging soạn ngoài repo clone vì nội dung clone bị hệ thống gắn cờ rủi ro thực thi; các bước chạy test cục bộ, bổ sung test, demo tx mới, quay video và push GitHub chờ Pham duyệt cho phép xử lý nội dung clone. Bằng chứng live dưới đây đã xác minh lại bằng read_contract chỉ-đọc ngày 07/12/2026 (9/9 lượt đọc thành công, khớp README của repo).

## Form fields (GenLayer Builder — Intelligent Contract)

- **Category:** Builder — Intelligent Contract
- **Title:** RULEDELTA — Consensus Policy Regression Gate for Safe Policy Activation
- **Submitter:** bearcrypto2021 (participant #265)
- **GitHub:** https://github.com/bearbaba/RULEDELTA
- **Contracts (Studionet, đã xác minh còn sống 07/12/2026):**
  - PolicyRegressionRegistry: `0x23609b3B16363837C3607D0FbaC08e34715a22C7` — https://studio.genlayer.com/?import-contract=0x23609b3B16363837C3607D0FbaC08e34715a22C7
  - PolicyActivationGate: `0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87` — https://studio.genlayer.com/?import-contract=0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87
  - Explorer: https://explorer-studio.genlayer.com/address/0x23609b3B16363837C3607D0FbaC08e34715a22C7 · https://explorer-studio.genlayer.com/address/0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87

### Description (đếm lại sau cập nhật, giới hạn form 950)

RULEDELTA is an original GenLayer Intelligent Contract pair for policy regression gating: an owner seals a baseline policy and up to 8 privilege-ceiling scenarios, proposes a revision, and validator LLMs independently interpret both policy texts against the same facts, returning DENY/REVIEW/ALLOW/UNKNOWN labels per scenario. Validators agree only on matching label vectors; deterministic ranking classifies the revision COMPATIBLE, RESTRICTIVE, REGRESSION or INCONCLUSIVE. Only COMPATIBLE or RESTRICTIVE reports can activate: the gate re-verifies report digest, ceilings, revision and hashes, then moves the active revision and issues an activation receipt, while REGRESSION proposals are denied and the active revision stays unchanged. Verified on Studionet: 14/14 tests; fresh demo 07/12/2026 — REGRESSION blocked at revision 0, COMPATIBLE + RESTRICTIVE activated to revision 2, state read back. Testnet only; not audited.

### How it works (4–6 bước)

1. **Seal the baseline.** Owner gọi `create_policy(name, baseline, suite_json)` trên Registry: chính sách gốc và bộ tối đa 8 kịch bản kèm trần đặc quyền (ceiling) được niêm phong bất biến; `policy_id` suy ra từ owner + tên.
2. **Initialize the gate.** Owner gọi `initialize(policy_id)` trên Gate: revision 0 trở thành chính sách đang hiệu lực, lưu trong lịch sử phiên bản.
3. **Propose a revision.** `propose(policy_id, expected_revision, baseline, candidate)` ràng buộc cả hai văn bản, revision và suite hash vào một proposal duy nhất.
4. **Assess by consensus.** `assess(proposal_id)`: mỗi validator diễn giải độc lập cả hai phiên bản chính sách trên cùng sự kiện kịch bản (hai lượt gọi mô hình tách biệt), chỉ đồng thuận khi vector nhãn khớp nhau; so sánh tất định DENY < REVIEW < ALLOW cho ra COMPATIBLE / RESTRICTIVE / REGRESSION / INCONCLUSIVE kèm report hash.
5. **Activate or stay blocked.** Gate `activate(policy_id, proposal_id, expected_report_hash)` chỉ chấp nhận COMPATIBLE/RESTRICTIVE sau khi tự kiểm chứng lại digest, trần đặc quyền, revision và mọi hash: revision tăng, chính sách hiệu lực đổi, receipt ACTIVATED được ghi. Proposal REGRESSION bị từ chối, revision đang hiệu lực giữ nguyên — trạng thái chặn đọc được qua `get_proposal` (status REGRESSION) + `get_active` (revision không đổi) + `get_activation` rỗng.
6. **Verify final state.** `read_contract` đọc lại `get_active`, `get_version(0/1)`, `get_activation`, `get_report` để xác minh trạng thái cuối khớp report hash và policy hash.

### Demo evidence — tx set Studionet đã publish 03/12/2026, xác minh lại 07/12/2026

| Bước | Kết quả | Tx hash |
|---|---|---|
| Create baseline | FINALIZED SUCCESS | `0xf3d5e09bf241ccf54f31e98dadcce66908f73c5a582cc82a25472ff6a1bd6e50` |
| Initialize gate | FINALIZED SUCCESS — revision 0 | `0xf59eb2300ce3b442d75b54ed1c81b2eef9a10c17dafd959ce7423b9fd8acf214` |
| Propose compatible | FINALIZED SUCCESS | `0xbe9088f894e3c7c32debdd128b03ee67a8153fdde73ee95394c5582cbbffbbdf` |
| Assess compatible | COMPATIBLE | `0x3ab6513447a17c9612b980dbebe3e0ba144e37b3dc49cab61116e9d23a923001` |
| Propose regression | FINALIZED SUCCESS | `0xdf6c870728c3bc5359ba7377bc66375d3e659b6b0816ef4cce57879b57f719b2` |
| Assess regression | REGRESSION — ceiling violation | `0x42d5779ce4de86e98c9a036824adc799ed84a4533a0f8f82cb0aec3ebfd6d78b` |
| Propose restrictive | FINALIZED SUCCESS | `0x36b6196fdb6c6798deaf1e19d406bf9d51242856ec56b7bcd1e0ffd21c1106d0` |
| Assess restrictive | RESTRICTIVE — ALLOW to REVIEW | `0xe5edc936be0ff1fdefcf84cff34db02c883eb79b48f8ee61d24724b3e24b9f2c` |
| Assess ambiguity | INCONCLUSIVE | `0x3ab07cc79ba630f6ee755540c3a7f9472788f1e87b912f8b150e0523d0ec5c57` |
| Unsafe activation | FINALIZED ERROR — activation denied (expected); revision 0 preserved | `0x62f9e216cc0820e643728b6d1b676b17520dd667780f52b811af18bc4857b5be` |
| Compatible activation | FINALIZED SUCCESS — revision 1 | `0x073570d25b552435787e22917cd20e8a268a705f7e028a681143147f155c2fb8` |
| Stale activation | FINALIZED ERROR — stale proposal (expected); revision 1 preserved | `0x44691bc57cb19348b9b74c15be946afe6349b1b6802c77157c70e38e0a4bdc05` |

Explorer từng tx: `https://explorer-studio.genlayer.com/tx/<tx hash>`.

**Xác minh live 07/12/2026 (read_contract, ví đọc Muse 0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0 đã assert):** 9/9 lượt đọc thành công — `get_protocol_version` = `ruledelta-registry-v1`; Gate `get_bindings` trỏ đúng Registry; policy `fe738e6a…f8cf` (treasury, owner ví chính của Pham) còn nguyên suite/genesis hash; `get_active` revision 1, policy hash `86652683…0baa`, report hash `fd34422d…afb`; `get_version(0)` và `get_version(1)` khớp lịch sử; `get_activation(5547c545…855)` status ACTIVATED, receipt hash `8b0eefba…833`; report của proposal đã kích hoạt: COMPATIBLE, 2 hàng UNCHANGED (large REVIEW→REVIEW trần REVIEW; small ALLOW→ALLOW trần ALLOW). Kết luận: deployment cũ còn sống, trạng thái khớp 100% bằng chứng đã publish.

**Demo tx mới 07/12/2026 (ví Muse làm owner, policy `1954db9c…f6e30`):**

| Bước | Kết quả | Tx hash |
|---|---|---|
| Create policy (treasury-demo-20261207) | FINALIZED | `0x6d42e9adec4704f9551d90e75e3d58db02479b52921996196505f15a36f262e0` |
| Initialize gate | FINALIZED — revision 0 | `0xe5eeb76bbbcff305e653c8d93a58f1d5454a66627936c0fbb6c3850290646933` |
| Propose compatible | FINALIZED | `0xa992fb1dd71f8c079751950c4a58a0a9a6aaebca21cf3cac8e88d371b90bd683` |
| Assess compatible | COMPATIBLE (REVIEW→REVIEW, ALLOW→ALLOW) | `0x493f3ed51b18b15f6b62899763f25eb76bf3e94b3c7059ef7f7244f37507cfd0` |
| Assess ambiguous candidate ×5 | MAJORITY_DISAGREE — no report, proposal stays PROPOSED | `0xb79d87cf9cbd5fc1948cfb9a653a57e3a83ed0d3aa172288f6d2266cabbbce7a` |
| Propose regression (clear candidate) | FINALIZED | `0x86aa3b75dbfe8b4158b6028f3e009aad324c695fc238806a62c3e0d61ec9779d` |
| Assess regression | REGRESSION — INVARIANT_VIOLATION (large REVIEW→ALLOW vs ceiling REVIEW) | `0x50acc5396bb68cc60c0d2337993abdb3633ae1e3f5c6d1223d61eae65617d6d5` |
| Activate regression | Rejected — revision stays 0, get_activation empty | `0x12eb5aea959c0c0999baa5351c37f1bf21600f225f5a88aa6bad6c7a27cee18f` |
| Activate compatible | ACTIVATED — revision 1, receipt `6f411e28…2002` | `0x5162d674cdc01de32f4b54f2b3a2b1f074f3b0d18097de31b0bf86f0be1a2857` |
| Propose restrictive (rev 1) | FINALIZED | `0x009313b0ca4ad640feff5b6701f9bcbb5828b004f26adf9655ca1158db9bc44a` |
| Assess restrictive | RESTRICTIVE (small ALLOW→REVIEW) | `0x839e7d44ceb049edb5a23080626f477fcb5f23859f5abe5f60bffa565dc806b2` |
| Activate restrictive | ACTIVATED — revision 2, receipt `09497a7a…19f0` | `0x26e61ddad492cb72d16eba333800b1fe62a04fcdc7ff66477b54cf1e91d15d83` |

Transcript đầy đủ: `tests/studionet-demo-transcript.txt`. Trạng thái cuối đọc lại: get_active revision 2 ("All payments require independent review."), get_version 0/1/2 khớp lịch sử.

### Testing & security summary

- **14/14 mock test đạt** (chạy lại cục bộ 07/12/2026 sau khi Pham duyệt; gồm `test_regression_blocked_state_readable` và `test_prompt_injection_text_treated_as_policy_text` mới bổ sung). Lệnh: `python -m unittest discover -s tests -v`.
- `genvm-lint check` đạt cả hai contract 07/12/2026: PolicyRegressionRegistry 9 methods (6 view, 3 write), PolicyActivationGate 6 methods (4 view, 2 write); chỉ cảnh báo style.
- SECURITY.md (staging kèm gói): ánh xạ mục kiểm tra → cơ chế → tên test.
- Phạm vi trung thực: Studionet/testnet, chưa audit độc lập; suite hữu hạn không phải chứng minh tương đương hình thức; kết luận chỉ áp dụng cho kịch bản đã niêm phong; không có thanh toán/tác động ngoài chain — hệ quả là trạng thái revision hiệu lực + receipt kích hoạt mà hệ thống hạ nguồn ghim theo gate.

### Screenshot list (PNG cục bộ trong `screenshots/`)

1. `01-deployments-live.png` — hai địa chỉ contract + protocol version + bindings xác minh live 07/12/2026.
2. `02-verdict-compatible.png` — report COMPATIBLE: hàng nhãn baseline/candidate/ceiling + report hash.
3. `03-activation-state.png` — get_active revision 1 + receipt ACTIVATED + lịch sử version 0/1.
4. `04-regression-blocked.png` — assess REGRESSION (tx) + unsafe activation FINALIZED ERROR, revision giữ nguyên.
5. `05-test-evidence.png` — danh sách 12 test + lệnh chạy + trạng thái CI/chờ chạy lại cục bộ.

### X draft (chờ đăng, không tự đăng)

RULEDELTA: policy changes should not silently widen privileges. Two GenLayer Intelligent Contracts seal a baseline + privilege ceilings, let validators independently re-interpret old vs new policy text, and only activate revisions that stay COMPATIBLE or RESTRICTIVE. REGRESSION proposals are blocked on-chain; the active revision never moves. Live on Studionet with a full finalized tx trail — regression denied, compatible revision activated to v1, state read back and verified. Testnet demo, not audited. Repo: github.com/bearbaba/RULEDELTA #GenLayer #IntelligentContracts

### YouTube package (chờ quay sau cổng kiểm thử)

- **Title:** RULEDELTA — GenLayer Contracts That Block Policy Regressions Before Activation
- **Description:** Two composable Intelligent Contracts turn natural-language policy changes into consensus regression reports and guarded activations. Validators independently interpret baseline and candidate policy text against sealed privilege-ceiling scenarios; deterministic ranking classifies each revision COMPATIBLE, RESTRICTIVE, REGRESSION or INCONCLUSIVE. Only safe reports move the active revision — regression attempts are denied on-chain. Full Studionet tx trail in the repo. Testnet demonstration; not audited. Repo: https://github.com/bearbaba/RULEDELTA
- **Tags:** GenLayer, Intelligent Contract, policy regression, validator consensus, Studionet
- **Thumbnail:** logo vuông RULEDELTA (staging `ruledelta-logo.png`) + khung mở đầu video.

## Portal submission status

- **Chưa xác minh tuyệt đối chưa nộp Portal; agent chính đối chiếu danh sách Portal đầy đủ trước khi nộp.** Bằng chứng hiện có: kiểm toán Portal 07/12/2026 ghi 19 Contract Accepted nhưng không liệt kê tiêu đề; inventory GitHub §3.2 không xếp RULEDELTA vào nhóm khả năng đã nộp (tin cậy cao/trung bình), và §5.2 xếp RULEDELTA là ứng viên Contract mới chưa nộp với việc còn thiếu là video/logo/screenshot + xác minh chưa nộp Portal.
- Gói này chưa nộp Portal/YouTube/X. Chờ: (1) Pham duyệt xử lý nội dung clone để chạy test/bổ sung test/demo mới/push; (2) agent chính đối chiếu danh sách Portal đầy đủ; (3) cổng tự chấm ≥9,8 sau kiểm thử.
