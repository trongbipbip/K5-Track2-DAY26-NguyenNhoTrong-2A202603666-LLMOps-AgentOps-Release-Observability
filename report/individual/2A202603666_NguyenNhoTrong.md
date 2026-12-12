# Báo cáo cá nhân · Day26 Release gate — Nguyễn Nho Trọng

## 1. Thông tin

- Họ tên: Nguyễn Nho Trọng
- MSSV: `2A202603666` (trùng `student.yaml`)
- Email: chưa cung cấp
- Repository: https://github.com/trongbipbip/K5-Track2-DAY26-NguyenNhoTrong-2A202603666-LLMOps-AgentOps-Release-Observability
- Dataset chính: `ds-3dbc24500a`, 20 ticket; dữ liệu cao điểm: `ds-1b5ccae622`
- Môi trường: Windows PowerShell, Python 3.12.10, `.venv`
- Trạng thái nộp: phần chạy local, trace và hai PR/Actions đã có; ảnh UI Langfuse, ảnh PR/Actions và link LMS còn chờ thao tác trên tài khoản.

## 2. CP1 — Trace agent ADK

Script `src/part1_adk_tracing.py` chạy hết bằng `gemini-3.5-flash-lite` và in `Scored trace_id: 79e4319381e03cc978668ce7e2cdf896`. [Log xác minh qua Langfuse API](../../submission/evidence/cp1-langfuse-api-verification.txt):

| Ví dụ | Trace ID | Bằng chứng |
|---|---|---|
| 1 | `2f69c33419dba6fc32f6fc6e80531727` | Có `say_hello` TOOL và hai generation. |
| 2 | `391d704f05d9c533756cbc9cccac2878` | `trace_name=hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example=named-trace`. |
| 3 | `61019cd3bf115e22e35553bc5ed59288` | Workflow có span riêng `researcher`, `writer`; writer tóm tắt đúng hai thông tin researcher trả về. |
| 4 | `79e4319381e03cc978668ce7e2cdf896` | Có `adk-request` SPAN và score `user-feedback=1`, `NUMERIC`. |

Example 2 dùng `run_async()` trong `propagate_attributes(...)` để OpenTelemetry giữ context qua các lượt `await` của agent; nhờ đó tên, tag và metadata gắn vào trace `391d...`. Nếu gọi `run()` trong luồng sync riêng, context này có thể không đi cùng các span con. Chưa có ảnh chụp UI để nộp; log API ở trên xác minh dữ liệu đã được gửi.

## 3. CP2 — Release unit và baseline

v1 là `sha256:417e8368e80dc27a`, `production -> v1` sau `init`. Digest băm JSON chuẩn hóa của bốn trường `model`, `params`, `prompt`, `tools`, với key được sắp xếp cả ở cấp lồng nhau. `name`, `description`, `commit_message` không quyết định hành vi nên không đổi digest. Sau khi đăng ký, CLI so digest file với registry trước khi eval; nếu file v1 đổi, lệnh dừng thay vì âm thầm dùng cùng version cho nội dung khác. Không sửa file v1 của đề bài để thử vì `RULES.md` cấm sửa file đó.

[Report baseline v1](../../submission/reports/eval-v1-417e8368.json): n=20, judge coverage 100%, score 65%, category 90%, priority 55%, **escalate 50%**, JSON valid 95%, tool error 0%, p95 1084 ms, cost/item 0,000064 USD (mô phỏng). Field yếu nhất là `escalate`.

Hai trace v1 trên cùng dataset và version `v1-417e8368`: T004 `7004cb6403c3f9d044221c447596fb77` và T008 `8789d456c37d2d94e71f9cb83fffcf32`. Cả hai output dự đoán `escalate=true` trong khi gold là `false`; xem [log xác minh trace](../../submission/evidence/cp2-cp5-trace-verification.txt). 20/20 item của report có trace ID.

## 4. CP3 — Eval gate

- [Lần thiếu mẫu](../../submission/evidence/cp3-gate-inconclusive.txt): baseline v1 đủ 20 ticket; candidate là `eval --bundle release/bundles/v1.yaml --limit 10`, chỉ 10 ticket < `min_samples=15`, nên `INCONCLUSIVE`. [Gate JSON](../../submission/reports/gate-limit10.json).
- [Bản thử temperature](../../submission/evidence/cp3-gate-scratch.txt): `scratch/v1-temp.yaml` tăng temperature 0.2 → 1.0, score 65% → 60%. `score_drop=0.05` > 0.02 nên `FAIL`, dù JSON valid 95%, tool error 0%, p95 ratio 1.0 và cost ratio 1.0156 đều đạt. [Gate JSON](../../submission/reports/gate-scratch-temp.json).

`INCONCLUSIVE` nghĩa là thiếu bằng chứng để kết luận, còn `FAIL` là đủ bằng chứng nhưng có check không đạt; cả hai đều không thể promote theo policy. So `score_drop` với baseline v1 bắt được mức giảm 5 điểm % dù score 60% vẫn có thể vượt một ngưỡng tuyệt đối thấp.

## 5. CP4 — Candidate và phát hành

Trong [v2.yaml](../../release/bundles/v2.yaml), tôi giữ `logix-mini`, temperature 0.2 và schema `order_id`, thêm quy tắc `escalate` cùng quy tắc P1–P3 và một ví dụ. Điều này nhắm vào `escalate` 50% và `priority` 55% của v1. [Gate v1 → v2](../../submission/evidence/cp4-gate-v1-v2.txt) PASS đủ 5 check.

| Metric | v1 | v2 |
|---|---:|---:|
| score | 65,0% | 88,3% |
| category / priority / escalate | 90 / 55 / 50% | 95 / 90 / 80% |
| JSON valid / tool error | 95 / 0% | 95 / 0% |
| p95 latency | 1084 ms | 1121 ms |
| cost/item mô phỏng | 0,000064 USD | 0,000078 USD |

Latency tăng 37 ms, ratio 1,0339 < giới hạn 1,3. Cost/item tăng khoảng 0,000014 USD, ratio 1,2188 < giới hạn 2.0. Cùng T004, trace v1 `7004cb6403c3f9d044221c447596fb77` dự đoán `escalate=true` sai, trace v2 `3f6efe08db3381541e74f2613f0cf189` dự đoán `false` đúng. T008 vẫn sai, nên cải thiện chưa triệt để.

- Release `rel-7de1055ae0`: `paused` vì judge coverage 65% < 90%; [gate report](../../submission/reports/rel-7de1055ae0-gate.json).
- Release `rel-74fe32b0ab`: `promoted` vì coverage 100% và gate PASS; [gate report](../../submission/reports/rel-74fe32b0ab-gate.json).
- [PR v2 #1](https://github.com/trongbipbip/K5-Track2-DAY26-NguyenNhoTrong-2A202603666-LLMOps-AgentOps-Release-Observability/pull/1) đã merge sau khi workflow `eval-gate` trên sự kiện `pull_request` PASS ([run 48990198702](https://github.com/trongbipbip/K5-Track2-DAY26-NguyenNhoTrong-2A202603666-LLMOps-AgentOps-Release-Observability/actions/runs/48990198702), [log check](../../submission/evidence/cp4-pr-green.txt)). Ảnh UI PR và ảnh so trace vẫn cần chụp.

## 6. CP5 — Báo cáo sự cố hotfix

**Timeline (UTC+7, 12/12/2026):** `make-fault` tạo v3 digest `sha256:19f2c7b21e153937`; 21:49:30 `rel-370fbd97fd` bị `blocked`; 21:49:44 `rel-8f725ee491` được `override-promoted`; sau eval production v3 cho tool error 100%; 21:50:16 `rel-64a8e77087` rollback về v2. [Audit log](../../release/audit_log.jsonl) có đủ ba hành động.

[Diff v2/v3](../../submission/evidence/cp5-hotfix-diff.txt): chỉ `tools` đổi, tham số `lookup_order.parameters.order_id` bị đổi thành `orderId`. Backend vẫn yêu cầu `order_id`, nên [CI local](../../submission/evidence/cp5-local-ci-fail.txt) và [gate release](../../submission/reports/rel-370fbd97fd-gate.json) FAIL: tool error 1.0 > 0.05, score drop 0.083333 > 0.02, p95 ratio 1.9097 > 1.3. Score 88,3% → 80%, priority 90% → 65%, p95 1121 → 2141 ms; cost/item vẫn 0,000078 USD.

Hai tool span xác minh qua Langfuse API: T005 `65e990d6d0414a74713bf5cbeedd8852` và T010 `3b8378ee5c1a77a7cd59df96a527ef41`, cùng lỗi `400 Bad Request: missing required parameter 'order_id'`. T005 dự đoán P3, T010 P1, gold của cả hai là P2; xem [log trace](../../submission/evidence/cp2-cp5-trace-verification.txt). Vì vậy nguyên nhân là schema tool không tương thích, không phải thay đổi model hay prompt.

Nếu chỉ có ngưỡng tuyệt đối hiện tại (`json_valid_rate >= 0.95`, `tool_error_rate <= 0.05`), lỗi **vẫn bị bắt** do tool error 100%; ngưỡng JSON 95% thì vẫn đạt. Check tương đối bổ sung tín hiệu score giảm 8,33 điểm % và latency tăng 1,91 lần.

Override dùng tên `emergency-promotion-v1`, reason `Sales yeu cau mo khan cap de xac nhan su co; rollback ngay sau quan sat`, ticket `INC-20261212-01`. Trong vận hành thật, cần người duyệt độc lập, giới hạn thời gian/traffic và cảnh báo theo version trước khi override; lab chỉ mô phỏng bằng nhãn registry local. Rollback dùng `rollback --to-version 2` với cùng ticket và reason ghi lỗi schema. Từ override đến audit rollback là 32 giây; bản thân lệnh rollback hoàn tất khoảng 1,7 giây trong lần chạy này. Nó nhanh vì chỉ dời nhãn `production` về digest v2 đã đăng ký, không build hoặc deploy lại code.

Phòng ngừa: kiểm tra hợp đồng schema `lookup_order` với backend trong PR, giữ gate score/latency tương đối, bắt buộc ticket và người phê duyệt khi override. [PR hotfix #2](https://github.com/trongbipbip/K5-Track2-DAY26-NguyenNhoTrong-2A202603666-LLMOps-AgentOps-Release-Observability/pull/2) vẫn mở, không merge; workflow `eval-gate` trên sự kiện `pull_request` FAIL ([run 48990588229](https://github.com/trongbipbip/K5-Track2-DAY26-NguyenNhoTrong-2A202603666-LLMOps-AgentOps-Release-Observability/actions/runs/48990588229), [log check](../../submission/evidence/cp5-pr-red.txt)). Ảnh UI PR và hai trace lỗi vẫn cần chụp.

## 7. Bonus

**B1 — Canary:** [hai test tự viết](../../tests/test_my_canary.py) kiểm tra cohort không đổi khi tăng 0% → 100%, và abort trả danh sách session canary để drain trong khi session mới đi stable. Hash theo `session_id` chỉ cho bucket cố định; nếu mỗi lượt so bucket với tỷ lệ canary mới, session cũ vẫn có thể đổi cohort. Router phải lưu assignment lần đầu.

**B2 — Drift:** [log PSI](../../submission/evidence/b2-drift.txt) cho `PSI=1.1022`, mức `drift` (>0.2). Tỷ trọng `giao_tre` tăng 40% → 57,5%, `hang_hong` giảm 25% → 5%. Cùng v2 trên [report peak](../../submission/reports/eval-v2-peak-bed39f4e.json), score 88,3% → 83,3%, category 95% → 80%, JSON valid 95% → 90%; bundle không đổi nhưng đầu vào đã khác. Đề xuất cảnh báo `watch` khi PSI >= 0.1, `drift` khi > 0.2, yêu cầu hai cửa sổ liên tiếp và kiểm tra n >= 20 để giảm báo động giả; đồng thời theo dõi score/JSON valid vì PSI không tự chứng minh chất lượng giảm.

## 8. Khó khăn và cách xử lý

- Pytest trên Windows không truy cập được thư mục tạm mặc định; dùng `--basetemp .pytest_tmp` trong workspace, 11/11 test PASS.
- Sandbox chặn kết nối PyPI và Langfuse; sau khi được cấp quyền mạng, cài dependencies vào `.venv` và chạy trace thành công.
- CP1 gặp Gemini `429` với model ban đầu; thử `gemini-2.5-flash-lite` thì API trả `404` vì không còn cho tài khoản mới; đổi sang `gemini-3.5-flash-lite` và script chạy hết.
- CLI dùng cùng tên report v2 cho dataset main và peak; đã lưu report peak dưới tên riêng, rồi chạy lại eval main để giữ đủ hai report do CLI tạo.

## 9. Tự đánh giá

Tạm tính theo rubric với bằng chứng hiện có: C1 4/10, C2 11/15, C3 25/25, C4 20/20, C5 18/20, C6 6/10 = **84/100**; bonus B1 5/5, B2 5/5 = **+10**. Đây là tự đánh giá thận trọng, chưa phải điểm coach; phần bị trừ chủ yếu vì thiếu ảnh UI và link LMS chưa nộp. Bài học chính là gate phải kiểm tra cả độ đầy đủ bằng chứng lẫn độ tụt so với baseline; override cần audit và rollback về digest đã biết.

## 10. Tài liệu tham khảo

- README, RULES, CHECKPOINTS, RUBRIC và mã nguồn trong repo đề bài Day26.
- [Langfuse Google ADK integration](https://langfuse.com/integrations/frameworks/google-adk), [Langfuse Observations API v2](https://langfuse.com/docs/api-and-data-platform/features/public-api), [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md).
- ChatGPT/Codex: hỗ trợ đọc đặc tả, cài TODO, chạy kiểm thử, phân tích report và viết báo cáo; số liệu và trace ID lấy từ lần chạy của MSSV này.
