---
name: drp-artifact-manager
description: Track artifacts, versions and hashes while enforcing write scopes and checkpoints
version: 1.0.0
---

# Purpose

Quản lý vòng đời artifact trong một run: khởi tạo cây thư mục chuẩn, đăng ký artifact, version/hash, cưỡng chế write scope, cập nhật checkpoint và hỗ trợ resume/idempotency.

# Scope

Trong phạm vi: tạo run tree; kiểm quyền ghi trước khi nhận write; đăng ký `artifact.manifest.json`; tính sha256; versioning; checkpoint sau stage/section; resume (bỏ qua đơn vị đã hoàn tất, `running → ready`); dọn cache sau phát hành; hỗ trợ changelog S7.

Ngoài phạm vi: sửa nội dung, lập lịch (orchestrator), quyết định gate, kiểm claim.

# When to Use

- Mọi lần đọc/ghi artifact trong DRP run.
- Khởi tạo run (S0), checkpoint/resume, phát hành (S6A), revision (S7).

# When Not to Use

- Khi thao tác ngoài run directory được cấp.
- Khi cần sửa nội dung tài liệu.

# Required Inputs

```yaml
run_id: 20261215-os-internals
request: {agent: researcher, task_id: TASK-S03-001, action: write, path: notes/S01.md, type: research_notes}
write_scopes: orchestrator/pipeline.yaml#write_scopes
```

# Optional Inputs

```yaml
supersedes: notes/S01.md@v1
retention_policy: {cache_after_publish: delete}
expected_sha256: ...
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `orchestrator/state-machine.yaml` | Trạng thái run/task hợp lệ |
| `schemas/artifact.schema.json` | Cấu trúc bản ghi manifest |
| Filesystem | Đọc/ghi trong run directory |
| `scripts/artifact_tool.py` | Init run tree, register/version/hash, write scope, checkpoint, resume, verify |

**Script tất định:** dùng `python scripts/artifact_tool.py init|register|check|checkpoint|resume|verify ...` thay cho thao tác tay; script quyết định allow/deny write và phát hiện hash mismatch.

# Execution Procedure

1. **Khởi tạo run tree** theo DRP-SPEC-001 §2.4 nếu chưa có.
2. **Pre-write check:** agent có `path` trong write scope không? Có lock của agent khác không? Vi phạm → từ chối và ghi log.
3. **Versioning:** nếu path đã tồn tại và không phải `supersedes` hợp lệ → tạo version mới hoặc từ chối; không ghi đè im lặng.
4. **Ghi artifact** (hoặc cho phép write) sau khi cấp quyền.
5. **Hậu kiểm:** tính sha256, so với manifest; cập nhật bản ghi `{artifact_id, path, type, producer, task_id, version, sha256, created_at, supersedes, status}`.
6. **Checkpoint** sau stage/section/gate: cập nhật `run.state.json` nguyên tử.
7. **Resume:** đọc state, xác thực hash artifact đã completed; Task `running` chuyển `ready`; bỏ qua đơn vị completed; không chạy lại.
8. **Retention:** cache chỉ được xóa sau khi đã phát hành và không còn tham chiếu.
9. **Phục vụ S7:** giữ lịch sử version để so sánh, tái sử dụng artifact không đổi theo hash.

# Output Contract

```json
// artifact.manifest.json
{
  "run_id": "20261215-os-internals",
  "artifacts": [
    {"artifact_id": "ART-0042", "path": "notes/S01.md", "type": "research_notes", "producer": "researcher", "task_id": "TASK-S03-001", "version": 1, "sha256": "...", "created_at": "2026-12-15T11:20:00Z", "supersedes": null, "status": "active"}
  ]
}
```

```yaml
# Quyết định ghi
decision: allow            # allow | deny | version_required
reason: "within scope"
assigned_version: 1
```

# Quality Criteria

- Mọi artifact có bản ghi manifest.
- Hash khớp nội dung; không có artifact mồ côi.
- 0 ghi ngoài scope; 0 hai agent ghi cùng artifact.
- Resume idempotent, không chạy lại đơn vị completed.
- Version tăng đơn điệu; bản đã phát hành bất biến.
- State luôn khôi phục được từ checkpoint.

# Constraints and Prohibitions

- KHÔNG ĐƯỢC cho ghi ngoài write scope.
- KHÔNG ĐƯỢC ghi đè im lặng.
- KHÔNG ĐƯỢC xóa artifact còn được tham chiếu.
- KHÔNG ĐƯỢC để agent không phải Orchestrator sửa `run.state.json`.
- KHÔNG ĐƯỢC lưu secret/PII trong artifact (SEC-07).
- KHÔNG ĐƯỢC dọn cache khi chưa phát hành.

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| Vi phạm write scope | Từ chối, ghi log, báo Orchestrator |
| Hash mismatch | Đánh dấu `corrupt`, yêu cầu chạy lại stage |
| State hỏng | Khôi phục checkpoint gần nhất |
| Ghi đồng thời | Khóa hoặc từ chối bên thứ hai |
| Hết dung lượng | Dừng run, báo người dùng |
| Resume thiếu artifact completed | Đánh dấu task `ready`, chạy lại |

# Examples

Researcher xin ghi `notes/S01.md`: trong scope → `allow`, version 1, manifest `ART-0042`. Writer xin ghi `claims.jsonl`: ngoài scope → `deny`. Resume sau crash: Task S05 đang `running` chuyển `ready`, các Task completed được bỏ qua theo hash.
