---
name: drp-glossary-manager
description: Manage the glossary lifecycle from seed to verified definitions and consistency checks
version: 1.0.0
---

# Purpose

Quản lý vòng đời glossary: khởi tạo seed, thay định nghĩa tạm thời bằng định nghĩa từ claim đã kiểm chứng, hợp nhất alias, giữ một thuật ngữ canonical cho mỗi khái niệm, kiểm tra thuật ngữ được dùng trước khi định nghĩa và hỗ trợ render `98-glossary.md`.

# Scope

Trong phạm vi: seed từ S2; merge sau S4; canonical EN–VI; `introduced_in`; `chapters_using`; kiểm QG-02 (thuật ngữ dùng trước chương định nghĩa, trừ dẫn "xem chương Sxx"); báo cáo glossary.

Ngoài phạm vi: viết chương, thu thập claim, tự sáng tác định nghĩa, phát hành.

# When to Use

- S2: chuẩn hóa glossary seed.
- Sau S4: hợp nhất định nghĩa đã kiểm chứng.
- S5: Writer tra cứu thuật ngữ và báo thuật ngữ mới.
- S5A: render glossary vào tài liệu.
- S7: đồng bộ sau thay đổi.

# When Not to Use

- Khi cần định nghĩa nhưng chưa có claim đã kiểm chứng (phải chờ hoặc dùng provisional có nhãn).
- Khi cần viết nội dung chương.

# Required Inputs

```yaml
run_id: 20261215-os-internals
glossary_seed: plan.yaml#glossary_seed
claims: claims.jsonl
outline: outline.md
chapters: report/S*.md
```

# Optional Inputs

```yaml
existing_glossary: glossary.yaml
canonical_overrides: {term: "Process", term_vi: "Tiến trình"}
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `drp-evidence-manager` | Claim đã kiểm chứng làm nguồn định nghĩa |
| `drp-quality-gates` | QG-02 |
| `drp-artifact-manager` | Ghi `glossary.yaml` |
| `drp-assembler` | Render `98-glossary.md` |
| `scripts/check_glossary.py` | Trùng term/alias, định nghĩa thiếu, forward reference, bold không glossary |

**Script tất định:** chạy `python scripts/check_glossary.py --glossary glossary.yaml --outline outline.md --report-dir report/`; lỗi cấu trúc do script quyết định, LLM chỉ chọn canonical term và viết định nghĩa dựa trên claim.

# Execution Procedure

1. **Khởi tạo seed:** nạp thuật ngữ, alias, định nghĩa ngắn `provisional: true`, `introduced_in`.
2. **Sau S4, thay định nghĩa:** với mỗi thuật ngữ, tìm claim `verified` định nghĩa nó; thay bằng định nghĩa + `source_claim_ids`. Không tìm được → giữ `status: pending`, không bịa.
3. **Canonical hóa:** một khái niệm chỉ một `term` canonical (EN) + `term_vi`; các cách gọi khác vào `aliases`.
4. **Kiểm thứ tự giới thiệu:** `introduced_in` tồn tại trong outline và tuân thứ tự tiền đề.
5. **Quét chương:** thuật ngữ in đậm lần đầu phải có mục glossary; thuật ngữ dùng trước chương định nghĩa → vi phạm QG-02, trừ khi có "xem chương Sxx".
6. **Cập nhật `chapters_using`:** danh sách chương dùng từng thuật ngữ.
7. **Xuất báo cáo:** tổng số thuật ngữ, pending, trùng, forward reference, alias chưa gán.
8. **Bàn giao render** cho Assembler.

# Output Contract

```yaml
# glossary.yaml
glossary:
  - term: "Process"
    term_vi: "Tiến trình"
    aliases: ["process", "tiến trình"]
    definition: "Chương trình đang thực thi, có không gian địa chỉ riêng."
    source_claim_ids: [C-S01-001, C-S01-002]
    introduced_in: S01
    chapters_using: [S01, S02, S03]
    status: verified          # verified | provisional | pending
  - term: "Context switch"
    term_vi: "Chuyển ngữ cảnh"
    aliases: ["context switch"]
    definition: null
    source_claim_ids: []
    introduced_in: S07
    chapters_using: [S07]
    status: pending
```

```yaml
# glossary-report
terms: 86
verified: 80
provisional: 4
pending: 2
duplicates: 0
forward_references: 1
  - {term: "TLB", used_in: S05, introduced_in: S08, has_pointer: false}
```

# Quality Criteria

- 100% thuật ngữ in đậm lần đầu có mục glossary.
- Không trùng khái niệm; alias được gán đúng.
- Sau S4, mọi định nghĩa truy vết được về claim verified.
- Một canonical term cho mỗi khái niệm.
- `introduced_in` hợp lệ theo thứ tự tiền đề.
- QG-02 đạt hoặc vi phạm được báo rõ.

# Constraints and Prohibitions

- KHÔNG ĐƯỢC tự sáng tác định nghĩa.
- KHÔNG ĐƯỢC có mục glossary không nguồn sau S4 (phải `pending`).
- KHÔNG ĐƯỢC đổi tên thuật ngữ canonical sau G1 mà không qua revision.
- KHÔNG ĐƯỢC xóa thuật ngữ đang được dùng.
- Chỉ Orchestrator được ghi glossary hợp nhất (không agent khác).

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| Thiếu định nghĩa đã kiểm chứng | `pending`, chặn dùng hoặc yêu cầu "xem chương Sxx" |
| Alias xung đột | Chọn canonical, giữ alias, ghi log |
| Trùng khái niệm | Gộp, giữ lịch sử |
| Dùng trước định nghĩa | Báo vị trí, route S5/S1 |
| Term đổi nghĩa giữa chương | Báo Reviewer/Critic, yêu cầu re-research |

# Examples

`Process/Tiến trình` có 2 claim verified → định nghĩa chính thức + nguồn. `TLB` được dùng ở S05 nhưng định nghĩa ở S08, không có dẫn → `forward_references: 1`, route S5 thêm "xem chương S08".
