---
name: drp-source-manager
description: Maintain the source registry, deduplicate URLs and classify sources into trust tiers
version: 1.0.0
---

# Purpose

Là nơi duy nhất quản lý metadata nguồn trong một run: chuẩn hóa URL, khử trùng, phân tầng độ tin cậy (T1–T4), kiểm tra độ thời sự, theo dõi khả năng truy cập và thống kê đa dạng nguồn theo chương.

# Scope

Trong phạm vi: nhận nguồn ứng viên, chuẩn hóa canonical URL, khử trùng theo URL và content hash, gán tier kèm căn cứ, áp quy tắc T4, kiểm `recency_window_years`, ghi registry `sources.jsonl`, thống kê domain/tier cho từng section.

Ngoài phạm vi: tìm kiếm/fetch (drp-web-research), đọc nội dung (drp-document-parser), quyết định citation hợp lệ (drp-citation-validator), sửa claim.

# When to Use

- Mỗi khi một nguồn được thu thập hoặc đánh giá trong S1/S3/S4.
- Trước khi một claim được ghi để đảm bảo nguồn có trong registry.
- Khi cần tính đa dạng domain hoặc kiểm tra freshness.
- Khi S7 cập nhật nguồn sau phát hành.

# When Not to Use

- Khi cần tìm nguồn mới: dùng `drp-web-research`.
- Khi cần trích nội dung: dùng `drp-document-parser`.
- Khi cần kiểm citation trong báo cáo: dùng `drp-citation-validator`.

# Required Inputs

```yaml
run_id: 20261215-os-internals
candidate_source: {url: "https://...", accessed_at: "2026-12-15", title: "...", collected_for: S01}
source_policy:
  allowed_tiers: [T1, T2, T3]
  recency_window_years: null
```

# Optional Inputs

```yaml
registry: sources.jsonl        # registry hiện có
content_hash: sha256:...
published_at: 2024-01-01
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `drp-web-research` | Cung cấp URL, HTTP status, thời điểm fetch |
| `drp-document-parser` | Cung cấp metadata và hash nội dung |
| `drp-artifact-manager` | Ghi `sources.jsonl` đúng scope |
| `scripts/normalize_sources.py` | Kiểm tất định: canonical URL, khử trùng, tier/T4, thời sự |

**Script tất định:** chạy `python scripts/normalize_sources.py candidates.jsonl --out sources.jsonl` trước khi kết luận registry hợp lệ; `--self-test` kiểm chính script. LLM chỉ xử lý nguồn chưa xác định được tier và diễn giải cảnh báo.

# Execution Procedure

1. **Chuẩn hóa URL.** Lowercase host, bỏ fragment, bỏ tham số tracking, resolve redirect tới canonical URL.
2. **Khử trùng.** Nếu canonical URL đã có: hợp nhất metadata, cập nhật lần truy cập cuối. Nếu nội dung khác hash: giữ hai bản ghi với `variant_of`.
3. **Phân tầng** theo `configs/source-tiers.yaml`, ghi `tier_reason` (loại tài liệu, tổ chức phát hành). Không nâng tier khi thiếu căn cứ.
4. **Áp quy tắc T4.** T4 chỉ là manh mối; đánh dấu `clue_only: true`, không được là nguồn duy nhất của claim.
5. **Kiểm thời sự.** Nếu `recency_window_years` khác null và nguồn cũ hơn cửa sổ: đánh dấu `stale: true`, chỉ dùng cho nền tảng/lịch sử.
6. **Ghi registry** dòng `sources.jsonl` với `source_id` (`S-0001`), `domain`, `tier`, `accessed_at`, `status`, `used_by_claims`.
7. **Thống kê** cho từng section: số domain gốc, số nguồn theo tier, số T1/T2.

# Output Contract

```json
{"source_id":"S-0001","url":"https://example.org/a","canonical_url":"https://example.org/a","domain":"example.org","tier":"T1","tier_reason":"Tài liệu chính thức của nhà phát triển","title":"Docs","accessed_at":"2026-12-15","published_at":null,"stale":false,"clue_only":false,"status":"active","used_by_claims":["C-S01-001"]}
```

```yaml
# Section stats
S01: {sources: 6, root_domains: 4, tiers: {T1: 2, T2: 3, T3: 1}, t1_t2_present: true}
```

# Quality Criteria

- Mỗi canonical URL chỉ có một bản ghi active.
- 100% nguồn được claim sử dụng đều có trong registry.
- Tier có căn cứ; không nâng tier; T4 không phải nguồn duy nhất.
- Mọi bản ghi có `accessed_at`.
- Thống kê domain/tier khớp dữ liệu registry (hỗ trợ QG-06).
- Nguồn stale được đánh dấu trước khi dùng.

# Constraints and Prohibitions

- KHÔNG ĐƯỢC xóa nguồn còn được claim tham chiếu.
- KHÔNG ĐƯỢC nâng tier để đạt ngưỡng.
- KHÔNG ĐƯỢC coi T4 là bằng chứng.
- KHÔNG ĐƯỢC lưu thông tin cá nhân ngoài nhu cầu học thuật (SEC-07).
- KHÔNG ĐƯỢC ghi registry mà không có ngày truy cập.

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| URL không truy cập được | Giữ bản ghi kèm `status: unreachable`, không xóa provenance |
| Trùng URL khác metadata | Hợp nhất, giữ lịch sử biến thể |
| Không xác định được tier | `unclassified`, chặn claim dùng nguồn này đến khi xác định |
| Nguồn stale nhưng cần dùng | Đánh dấu và chỉ dùng cho nền tảng/lịch sử |
| Registry bị hỏng | Khôi phục từ manifest/checkpoint, ghi log |

# Examples

Hai URL `https://Example.org/a?utm_source=x#top` và `https://example.org/a` được chuẩn hóa về cùng canonical URL → một bản ghi `S-0001`, tier T1, dùng bởi `C-S01-001`, `C-S01-004`.
