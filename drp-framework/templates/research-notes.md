---
section: S01
researcher_run: 1
searches_used: 0
fetches_used: 0
sources_collected: 0
claims_extracted: 0
open_gaps: 0
---

<!-- Mẫu notes/<section_id>.md theo DRP-SPEC-001 Phụ lục C.2. -->

## Q-S01-01 (definition): <câu hỏi>
- claim: <diễn giải bằng lời của agent>
  - key: true
  - sources: [{url: "https://...", tier: T1, accessed: 2026-12-15}]

## Q-S01-02 (mechanism): <câu hỏi>
- claim: <...>
  - key: false
  - sources: [{url: "https://...", tier: T2, accessed: 2026-12-15}]

<!--
Quy tắc claim:
- Mỗi claim: URL, tier, ngày truy cập, quote_words.
- Trích nguyên văn <= 15 từ, tối đa 1 trích/nguồn.
- Claim phụ thuộc phiên bản: thêm as_of.
- Section đạt >= sources_per_section_min nguồn độc lập, >= 2 domain gốc, >= 1 T1/T2.
- Thiếu nguồn sau 2 lần mở rộng: ghi gap insufficient_sources, không bịa.
-->
