---
name: drp-evidence-manager
description: Own the claim lifecycle, merge shards and compute reproducible confidence
version: 1.0.0
---

# Purpose

Quản lý vòng đời claim từ shard tới `claims.jsonl` chính thức: validate schema, merge, hợp nhất provenance, đếm nguồn độc lập, tính `confidence` theo công thức chuẩn, áp verdict của Critic và ghi nhật ký merge. Chỉ Orchestrator được ghi `claims.jsonl`.

# Scope

Trong phạm vi: validate dòng claim, khử trùng, gộp nguồn, tính `independent_sources`, `best_weight`, `open_conflict`, `confidence`, chuyển trạng thái (`verified|unverified|conflicted|resolved`), kiểm chính sách key claim, áp verdict từ `claims.review.jsonl`, xuất merge report.

Ngoài phạm vi: thu thập claim (Researcher), kiểm chứng (Critic), viết chương (Writer), sửa nội dung nguồn.

# When to Use

- Sau S3: merge các claim shard thành `claims.jsonl`.
- Sau S4: áp verdict và tính lại confidence.
- Khi cần tái tính confidence tất định cho audit.
- Khi S7 thêm/bớt claim.

# When Not to Use

- Khi claim chưa được thu thập.
- Khi cần tìm thêm nguồn: dùng `drp-critic`/`drp-researcher`.
- Khi cần trình bày claim trong chương: dùng `drp-writer`.

# Required Inputs

```yaml
run_id: 20261215-os-internals
claim_shards: [notes/S01.claims.jsonl, notes/S02.claims.jsonl]
sources: sources.jsonl
policy: {min_sources_per_claim: 2, confidence_high: 0.8}
```

# Optional Inputs

```yaml
verdicts: claims.review.jsonl
previous_claims: claims.jsonl
gap_iterations_used: 1
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `drp-source-manager` | Metadata nguồn, domain gốc, tier |
| `drp-artifact-manager` | Ghi `claims.jsonl`, merge report |
| `drp-orchestrator` | Chủ sở hữu quyền ghi `claims.jsonl` |
| `scripts/merge_claims.py` | Merge shard, validate schema, tính confidence theo công thức |

**Script tất định:** chạy `python scripts/merge_claims.py <shards> --sources sources.jsonl --out claims.jsonl` trước khi báo hoàn tất; `--self-test` kiểm chính script. Không gán confidence bằng tay, không merge khi script fail.

# Execution Procedure

1. **Validate** từng dòng shard theo `schemas/claim.schema.json`. Dòng lỗi bị từ chối kèm lý do, không làm hỏng phần còn lại.
2. **Khử trùng.** Cùng section + cùng nội dung claim → gộp, hợp nhất danh sách nguồn.
3. **Cấp `claim_id`** nếu thiếu, không tái sử dụng id đã có.
4. **Hợp nhất provenance.** Dedupe nguồn theo canonical URL; giữ tier cao nhất đã xác nhận; không nâng tier.
5. **Đếm nguồn độc lập:** khác domain gốc và không trích cùng nguồn upstream.
6. **Tính confidence:**
   ```text
   confidence = min(1.0, best_weight + 0.1 × (independent_sources − 1)) − 0.3 × open_conflict
   ```
7. **Áp trạng thái:**
   - `verified`: key claim đạt nguồn (≥ min độc lập hoặc 1 T1) và confidence ≥ 0.8.
   - `unverified`: key claim còn < 0.8 sau khi hết lượt kiểm chứng.
   - `conflicted`: nguồn mâu thuẫn chưa giải quyết.
   - `resolved`: mâu thuẫn đã giải quyết kèm lý do.
   - Key claim KHÔNG ĐƯỢC có confidence < 0.5.
8. **Áp verdict** từ `claims.review.jsonl` (không tự tạo verdict).
9. **Ghi merge report:** thêm/gộp/cập nhật/từ chối, mâu thuẫn, số claim theo trạng thái.

# Output Contract

```json
// claims.jsonl
{"claim_id":"C-S02-014","section":"S02","text":"...","key":true,"sources":[{"url":"https://example.org/a","tier":"T1","accessed":"2026-12-15","quote_words":0}],"independent_sources":2,"confidence":0.9,"status":"verified","as_of":null}
```

```yaml
# merge-report.json
round: 1
shards_read: 18
claims_added: 120
claims_merged: 14
claims_updated: 9
claims_rejected: 2
conflicts_open: 1
by_status: {verified: 100, unverified: 4, conflicted: 1, resolved: 1}
```

# Quality Criteria

- Mọi claim có ≥ 1 nguồn hợp lệ.
- Confidence tái lập được từ nguồn + công thức.
- Không xóa claim im lặng; thay đổi trạng thái có lý do.
- Không có key claim `low` (< 0.5).
- `claims.jsonl` là JSONL hợp lệ, `claim_id` duy nhất.
- Merge idempotent: chạy lại cùng shard không tạo bản trùng.
- Hỗ trợ QG-05 (100% key claim ≥ 0.8 hoặc nhãn; ≤ 5% nhãn).

# Constraints and Prohibitions

- KHÔNG ĐƯỢC cho Agent khác ghi trực tiếp `claims.jsonl`.
- KHÔNG ĐƯỢC tạo claim không nguồn.
- KHÔNG ĐƯỢC gán confidence bằng tay.
- KHÔNG ĐƯỢC xóa claim; chỉ `deprecated` kèm lý do.
- KHÔNG ĐƯỢC dùng T4 làm nguồn duy nhất.
- KHÔNG ĐƯỢC nâng tier hoặc bịa nguồn.

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| Dòng shard sai schema | Từ chối dòng đó, ghi lý do, tiếp tục |
| Trùng claim khác nội dung | Tạo bản ghi `conflict` giữa hai biến thể, báo Critic |
| Nguồn không có trong registry | Từ chối claim, yêu cầu source-manager bổ sung |
| Shard hỏng toàn bộ | Không merge, yêu cầu Researcher chạy lại section |
| Verdict trỏ claim không tồn tại | Bỏ qua verdict, ghi cảnh báo |
| Confidence không tái lập | Dừng merge, audit nguồn/trọng số |

# Examples

Hai nguồn T2 + T3 độc lập: `best_weight=0.8`, `independent=2` → `0.8 + 0.1 = 0.9` → `verified`. Một claim mâu thuẫn chưa giải quyết: `open_conflict=1` → trừ 0.3 và trạng thái `conflicted`.
