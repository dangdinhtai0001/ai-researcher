# Hướng dẫn thực thi S3–S5 cho một section (DRP run 20261216-concurrency-research)

Bạn đóng hai vai liên tiếp cho **đúng một section**: `drp-researcher` (S3) rồi `drp-writer` (S5).
Không đụng section khác. Không ghi ra ngoài write scope được nêu ở mục 8.

## 1. Đọc trước (bắt buộc)

Từ thư mục gốc repo `/home/dangdinhtai/workspace/draft/ai-researcher`:

- `research/20261216-concurrency-research/outline.md` — chỉ phần `## Sxx` của bạn (objective, prerequisites, maps_to, kind, central_question, thesis, argument_steps).
- `research/20261216-concurrency-research/plan.yaml` — chỉ mục `sections` có `section_id` của bạn (10 câu hỏi, key_questions, constraints, budget) và `glossary_seed`.
- `research/20261216-concurrency-research/config.resolved.yaml` — depth 4, expert, report, numeric citation.
- `drp-framework/schemas/claim.schema.json`
- `drp-framework/skills/stages/drp-researcher/SKILL.md`
- `drp-framework/skills/stages/drp-writer/SKILL.md`
- `drp-framework/templates/report-chapter.md`
- `drp-framework/configs/block-policy.yaml` (profile `report`)
- `drp-framework/configs/source-tiers.yaml`

## 2. Nghiên cứu (S3)

1. Trả lời đủ 10 câu hỏi trong plan bằng nghiên cứu thực. Dùng `websearch`/`webfetch` nếu môi trường có.
2. Ưu tiên nguồn T1/T2: tài liệu chính thức, giáo trình, bài giảng đại học, spec. T4 (forum, wiki không kiểm soát) chỉ là manh mối, KHÔNG bao giờ là nguồn của claim.
3. Thu thập **≥ 12 nguồn độc lập** (khác domain gốc, không mirror/bản dịch của nhau) trên **≥ 2 domain gốc**, có **≥ 1 nguồn T1 hoặc T2**. Ghi rõ nếu không đạt và tạo gap thay vì bịa.
4. Mọi URL phải thực sự đã được đọc trong phiên này. Không bịa URL, tier, ngày.
5. Ngày truy cập: `2026-12-17`. Claim phụ thuộc phiên bản phải có `as_of`.

## 3. Notes + claim shard (S3)

Ghi `notes/<Sxx>.md` theo `drp-researcher` SKILL: frontmatter `section`, `researcher_run`, `searches_used`, `fetches_used`, `sources_collected`, `claims_extracted`, `open_gaps`; thân có mỗi câu hỏi `Q-Sxx-nn`, claim kèm `claim_id`, `key`, `sources`; khối `## Terms` cho thuật ngữ mới (`term_en`, `term_vi` đề xuất, `claim_id`).

Ghi `notes/<Sxx>.claims.jsonl`, mỗi dòng một JSON đúng `claim.schema.json`:

```json
{"claim_id":"C-Sxx-001","section":"Sxx","text":"...","key":true,"sources":[{"url":"https://...","tier":"T1","accessed":"2026-12-17","quote_words":0}],"confidence":0.9,"status":"verified","as_of":null}
```

- `claim_id` tăng dần `C-Sxx-001..`, không tái sử dụng.
- `text` là diễn giải bằng lời, ≥ 10 ký tự; trích nguyên văn ≤ 15 từ, tối đa 1 trích/nguồn.
- `key: true` cho claim trả lời trực tiếp objective/central question; khoảng 10–16 key claim.
- `confidence` ước lượng theo công thức 5.2 (T1=1.0, T2=0.8, T3=0.5; +0.1 mỗi nguồn độc lập thêm; −0.3 nếu mâu thuẫn mở).
- `status`: `verified` nếu đủ nguồn theo 5.2, `unverified` nếu chưa, `conflicted` nếu nguồn mâu thuẫn.

Chạy và phải pass:

```bash
python3 drp-framework/skills/stages/drp-researcher/scripts/validate_notes.py \
  --notes research/20261216-concurrency-research/notes/<Sxx>.md \
  --claims research/20261216-concurrency-research/notes/<Sxx>.claims.jsonl \
  --section <Sxx> --config research/20261216-concurrency-research/config.resolved.yaml
```

## 4. Viết chương (S5)

Ghi `report/<Sxx>-<slug>.md` (slug ASCII ngắn), tiếng Việt, `output_profile=report`, depth 4,
`learner_level=intermediate`, `style=intuition_first`, **1800–2500 từ** (đếm bỏ heading,
citation, code block, front matter).

- Dòng meta: `<!-- drp-meta: profile=report kind=<vai trò> -->`.
- Vai trò report do Orchestrator chỉ định trong prompt (scope | context | deep_dive | synthesis).
- **Heading của khối là H2 (`## <Tên khối>`)**, không phải H3; tiểu mục phân tích bên trong khối là H3 (`### ...`).
  Script `check_chapter.py` tách khối theo H2 nên `### Tên khối` sẽ bị báo thiếu khối.
- Khối bắt buộc theo `block-policy.yaml` profile `report` cho đúng vai trò:
  - `scope`: Mục tiêu & câu hỏi; Nguồn dữ liệu; Cách tiếp cận & hạn chế.
  - `context`: Hiện trạng; Xu hướng & biến động; Hệ quả cho câu hỏi chính.
  - `deep_dive`: Câu hỏi của nhánh; Phân tích chi tiết; Điểm nghẽn & rủi ro; nên có Bảng so sánh hoặc ma trận (caption "Bảng: ...") và Điều chỉnh nhận thức.
  - `synthesis`: Tóm tắt điều hành (có `Luận điểm: ...`); Trade-off; Khuyến nghị hành động; Câu hỏi mở / bước tiếp theo.
- Không dùng Mục tiêu học / Trực giác / Tự kiểm tra / Sai lầm thường gặp / Đọc thêm như tài liệu học;
  depth 4 vẫn phải thể hiện đủ 8 loại nội dung (định nghĩa, cơ chế, ví dụ, trade-off, sai lầm,
  lịch sử, so sánh, vấn đề mở) trong văn xuôi.
- Mỗi đoạn chứa claim phải có citation `[C-Sxx-nnn]` trỏ claim có thật trong shard.
  Mọi key claim phải được cite ít nhất một lần.
- Khối "Phân tích chi tiết" phải có ≥ 1 tiểu mục H3, và mỗi tiểu mục H3 phải có citation.
  Dùng các bước `argument_steps` của outline làm tiêu đề H3 để pass kiểm tra SPINE-02.
- Không trích nguyên văn: diễn giải lại; nếu buộc phải trích thì ≤ 15 từ.
- Đoạn nào cite claim có `status: unverified` phải chứa đúng cụm **"chưa xác minh"** trong cùng đoạn.
- Văn xuôi liên tục, tiểu mục 2–5 đoạn; heading tiểu mục là câu hỏi hoặc khẳng định có vị từ.
- Thuật ngữ: dùng đúng cặp EN↔VI trong `glossary_seed` của plan; thuật ngữ mới đề xuất ở notes,
  không in đậm như thuật ngữ chính thức nếu chưa chốt.
- Không tự đánh số chương/mục. Không viết `98-glossary.md`/`99-sources.md`.
- Claim `unverified` khi cite phải kèm **"chưa xác minh"** + lý do ngắn.

## 5. Tự kiểm chương

`check_chapter.py` cần `claims.jsonl` và `glossary.yaml` toàn run (có thể chưa tồn tại lúc bạn chạy).
Nếu thiếu, tự kiểm các điểm sau và ghi rõ trong báo cáo: đúng khối theo vai trò; 1800–2500 từ;
100% đoạn có claim đều có citation; mọi citation trỏ claim trong shard của bạn; key claim đều được cite;
meta comment đúng.

## 6. Chất lượng nội dung

- Mỗi luận điểm: bằng chứng → điều rút ra → câu hỏi mở ra bước sau.
- Ví dụ có bối cảnh, số liệu/trace, "Điều này cho thấy…", và phản chứng "Nếu đổi X thì…".
- Nêu mâu thuẫn giữa nguồn nếu có (cả hai phía), không làm phẳng.
- Không bịa số liệu, không suy đoán như sự thật; chỗ chưa chắc ghi là vấn đề mở.

## 7. Báo cáo trả về

Ngắn gọn: `section_id`, trạng thái, metrics (`searches_used`, `fetches_used`, `sources_collected`,
`claims_extracted`, `key_claims`, `open_gaps`), số từ chương, đường dẫn 3 tệp, hạn chế.

## 8. Write scope

Chỉ được ghi đúng ba tệp:

- `research/20261216-concurrency-research/notes/<Sxx>.md`
- `research/20261216-concurrency-research/notes/<Sxx>.claims.jsonl`
- `research/20261216-concurrency-research/report/<Sxx>-<slug>.md`

Không sửa `claims.jsonl`, `outline.md`, `plan.yaml`, `config.resolved.yaml`, `glossary.yaml`,
`run.state.json`, `run.log.jsonl`, hay bất kỳ section khác.
