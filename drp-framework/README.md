# DRP Modular Skill Framework

Bộ Skill chuẩn hóa cho quy trình Deep Research đa agent của DRP: biến một topic người học chưa có kiến thức thành tài liệu tự học có cấu trúc, có trích dẫn và có kiểm chứng.

## Nguồn gốc

| Tài liệu | Vai trò trong bộ Skill |
|---|---|
| `DRP-SPEC-001` v1.1.0 — Deep Research AI Agent Process Spec | Nguồn nghiệp vụ: pipeline S0–S7, mô hình cấu hình, quality gate QG-01..QG-14, chính sách nguồn, bảo mật SEC-01..SEC-10, Phụ lục H/I |
| `DRP-PROP-001` v1.0.0 — Modular Skill Framework Proposal | Nguồn kiến trúc: danh mục Skill, tiêu chuẩn Skill, mô hình điều phối, lộ trình |

Nguyên tắc kiến trúc:

> Skill định nghĩa cách thực hiện công việc. Agent thực thi công việc. Tool cung cấp khả năng hành động. Orchestrator quyết định khi nào và theo thứ tự nào công việc được thực hiện.

## Kiến trúc ba tầng

| Tầng | Thành phần | Trong repository này |
|---|---|---|
| Skill Layer | Stage Skills, Shared Skills, Orchestrator Skill | `skills/`, `orchestrator/` |
| Execution Layer | Agent, Tool, Service | Ngoài phạm vi — cung cấp bởi harness/runtime |
| Orchestration Layer | Workflow, state, budget, gate, retry | `orchestrator/pipeline.yaml`, `orchestrator/state-machine.yaml` |

## Cấu trúc repository

```text
drp-framework/
├── README.md
├── CHANGELOG.md
├── orchestrator/
│   ├── SKILL.md
│   ├── pipeline.yaml
│   ├── state-machine.yaml
│   ├── scripts/state_tool.py
│   └── tests/test-cases.yaml
├── skills/
│   ├── AUDIT-deterministic-first.md
│   ├── stages/          # 10 Stage Skills: SKILL.md + scripts/ + tests/
│   └── shared/          # 8 Shared Skills: SKILL.md + scripts/ + tests/ (+ references/)
├── schemas/             # brief, config, task, claim, source, artifact
├── configs/             # presets, quality-gates, source-tiers, security-policy
├── templates/           # brief, outline, research-notes, report, report-chapter, report-document, writer-instructions
└── examples/
    └── operating-system-internals/brief.yaml
```

Mỗi Skill gồm `SKILL.md` và, khi có kiểm tra tất định, `scripts/` + `tests/test-cases.yaml`; `references/` chỉ chứa tài liệu cần cho phần phán đoán còn lại. Các hợp đồng dùng chung (schema, config, template) nằm ở cấp framework (được phép theo DRP-PROP-001 §5.2).

## Danh mục Skill

### Stage Skills

| ID | Skill | Stage | Trách nhiệm |
|---|---|---|---|
| SK-01 | `drp-intake` | S0 | Phân tích brief, phân giải cấu hình, khởi tạo run |
| SK-02 | `drp-cartographer` | S1 | Lập bản đồ tri thức và outline (G1) |
| SK-03 | `drp-planner` | S2 | Kế hoạch nghiên cứu, glossary seed, ngân sách |
| SK-04 | `drp-researcher` | S3 | Nghiên cứu một section, trích claim có nguồn |
| SK-05 | `drp-critic` | S4 | Kiểm chứng chéo, mâu thuẫn, gap |
| SK-06 | `drp-writer` | S5 | Viết chương từ bằng chứng đã kiểm chứng |
| SK-07 | `drp-assembler` | S5A | Hợp nhất tài liệu, glossary, nguồn |
| SK-08 | `drp-reviewer` | S6 | Chạy quality gate, chấm QG-12 (G2) |
| SK-09 | `drp-publisher` | S6A | Xuất bản MD/DOCX/PDF, metadata |
| SK-10 | `drp-revision` | S7 | Chỉnh sửa tăng dần sau phát hành |

### Shared Skills

| ID | Skill | Trách nhiệm |
|---|---|---|
| SH-01 | `drp-source-manager` | Registry nguồn, phân tầng, khử trùng, freshness |
| SH-02 | `drp-evidence-manager` | Vòng đời claim, merge shard, công thức confidence |
| SH-03 | `drp-citation-validator` | Kiểm tra citation và provenance |
| SH-04 | `drp-web-research` | Tìm kiếm/fetch chuẩn hóa: log, ngân sách, retry, cache |
| SH-05 | `drp-document-parser` | Đọc và trích xuất tài liệu giữ provenance |
| SH-06 | `drp-quality-gates` | Thực thi QG-01..QG-14 (script đo subset tất định; phần ngữ nghĩa bàn giao Reviewer/Critic) |
| SH-07 | `drp-glossary-manager` | Vòng đời thuật ngữ, hợp nhất glossary |
| SH-08 | `drp-artifact-manager` | Artifact, phiên bản, write scope, checkpoint/resume |

### Orchestrator

`drp-orchestrator` là thành phần điều phối duy nhất: quản lý task, thứ tự stage, song song hóa, ngân sách, human gate, retry, checkpoint, merge `claims.jsonl` và glossary.

## Cách dùng

### 1. Thủ công (kiểm thử từng Skill)

1. Nạp `skills/stages/` và `skills/shared/` vào môi trường AI hỗ trợ skill.
2. Cung cấp `brief.yaml` (xem `templates/brief.yaml`).
3. Gọi lần lượt: `drp-intake` → `drp-cartographer` → duyệt G1 → `drp-planner` → `drp-researcher` cho từng section → `drp-critic` → `drp-writer` → `drp-assembler` → `drp-reviewer` → duyệt G2 → `drp-publisher`.
4. Người dùng tự quản lý artifact trong `research/<run_id>/`.

### 2. Bán tự động (khuyến nghị)

Nạp thêm `orchestrator/`. Orchestrator đọc `pipeline.yaml`, giao Task cho từng Skill, dừng tại G1/G2, lưu checkpoint và có thể resume. Trạng thái run được quản lý tất định bằng `orchestrator/scripts/state_tool.py` (init/transition/validate/next). Người dùng chỉ cần cung cấp brief, duyệt outline, theo dõi và duyệt bản cuối.

### 3. Tái sử dụng độc lập

Các Skill như `drp-cartographer`, `drp-planner`, `drp-researcher`, `drp-critic`, `drp-writer`, `drp-citation-validator` dùng được ngoài DRP, miễn là cung cấp đủ Input Contract. Không gọi Skill với dữ liệu thiếu rồi kỳ vọng Skill tự suy đoán artifact nền tảng.

## Chạy trên OpenCode

Repository đã cấu hình sẵn cho OpenCode:

- `opencode.json` đăng ký ba nguồn skill: `drp-framework/skills/stages`, `drp-framework/skills/shared` và `drp-framework/orchestrator`. Sau khi mở project, các skill xuất hiện với ID `drp-*` và `orchestrator` (tên hiển thị `drp-orchestrator`).
- Các lệnh có sẵn trong `.opencode/commands/`: `/drp-start`, `/drp-status`, `/drp-audit`, `/drp-selftest`.
- `AGENTS.md` được OpenCode nạp tự động làm instruction cho project.
- Frontmatter `name`/`description` của mọi `SKILL.md` theo định dạng skill phổ thông của OpenCode; `version` chỉ là metadata, runtime không diễn giải.
- Script đi kèm chạy qua shell tool; quyền thực thi do cấu hình permission của OpenCode quyết định.

## Quy ước artifact

- Mọi giao tiếp giữa Skill/Agent diễn ra qua tệp trong `research/<run_id>/` (D3).
- `claims.jsonl` chỉ do Orchestrator ghi (merge shard + verdict + confidence) — sai lệch có chủ đích so với SPEC §4.5, xem mục Đồng bộ bên dưới.
- Mỗi artifact có đúng một chủ sở hữu ghi tại một thời điểm (DRP-PROP-001 §6.6).
- Human gate: G0 (brief, mặc định tắt), G1 (outline, mặc định bật), G2 (bản cuối, mặc định bật).

## Kiểm thử

Mỗi script có self-test độc lập, không gọi mạng và dựng fixture trong bộ nhớ:

```powershell
Get-ChildItem orchestrator, skills -Recurse -Filter *.py |
  Where-Object { $_.DirectoryName -like '*\scripts' } |
  ForEach-Object { python $_.FullName --self-test }
```

Kết quả gần nhất: **19/19 script pass**. Danh sách case và tiêu chí nghiệm thu của từng script nằm trong `tests/test-cases.yaml` tương ứng.

## Versioning

Theo Semantic Versioning cho từng Skill:

- **MAJOR** — thay đổi Input/Output Contract không tương thích.
- **MINOR** — thêm năng lực hoặc trường tùy chọn tương thích ngược.
- **PATCH** — sửa hướng dẫn, ví dụ hoặc lỗi nhỏ không đổi contract.

Document version của framework theo R-S7-02: MAJOR khi outline đổi, MINOR khi thêm/viết lại nội dung chương, PATCH khi sửa chính tả/link/định dạng.

## Các quyết định thiết kế đã áp dụng

| ID | Vấn đề gốc | Cách xử lý trong bộ Skill |
|---|---|---|
| DEC-01 | QG-13/QG-14 từng thiếu định nghĩa | Đã đồng bộ với SPEC v1.1.0 §7.1: QG-13/14 là gate bắt buộc; `run_gates.py` đo mặc định (`--disable-extended` để tắt), phần ngữ nghĩa do Reviewer/Critic |
| DEC-02 | Preset lệch giữa bảng chính và Phụ lục B | Đã đồng bộ: `configs/presets.yaml` = Phụ lục B v1.1.0 đúng 1:1 (theo §3.3) |
| DEC-03 | Critic không được ghi `claims.jsonl` nhưng `pipeline.yaml` tham chiếu quyền ghi | Sai lệch có chủ đích: `drp-critic` ghi `claims.review.jsonl` + `gaps.yaml`; Orchestrator là chủ sở hữu duy nhất của `claims.jsonl` (SPEC §4.5 cho Critic cập nhật trực tiếp) |
| DEC-04 | Contract S5A/S6A chưa chi tiết | Chuẩn hóa trong `drp-assembler` và `drp-publisher` |
| DEC-05 | Resume/retry chưa có state machine chính thức | `orchestrator/state-machine.yaml` |
| DEC-06 | S7 cần dependency impact map | Quy trình impact analysis trong `drp-revision` |
| DEC-07 | Cách gọi Skill phụ thuộc nền tảng | Skill giữ trung lập nền tảng; adapter thuộc Execution Layer (ngoài phạm vi) |

## Đồng bộ với DRP-SPEC-001 v1.1.0

Bộ framework được đối chiếu với bản `DRP-SPEC-001` v1.1.0 trong repository:

- **Đã đồng bộ:** QG-13/QG-14 (§7.1), SEC-08..SEC-10 (§9), Phụ lục H (quy tắc đo) và Phụ lục I (truy vết review), preset Phụ lục B, mã ràng buộc C-01..C-08.
- **Sai lệch có chủ đích (đã đăng ký):**
  - `claims.jsonl` chỉ do Orchestrator ghi; Critic ghi `claims.review.jsonl`. SPEC §4.5 cho Critic cập nhật `claims.jsonl` sau merge; framework giữ một chủ sở hữu ghi để kiểm toán và tránh tranh chấp quyền ghi.
  - QG-14 do script chỉ đo subset tất định (truy vết claim, heuristic); mẫu fidelity ≥ 20% key claim với snapshot tại locator do Critic (full) hoặc Reviewer (lite) thực hiện theo §7.1.
  - QG-13 do script đo heuristic cấu trúc; Reviewer xác nhận ngữ nghĩa.
  - `FW-01` (cảnh báo độ dài tối thiểu theo depth) là ngưỡng của framework, ngoài SPEC.
- **Phần framework bổ sung ngoài SPEC (không phải sai lệch):** state machine resume/retry, schema `task`/`source`/`artifact`, impact analysis cho S7, contract S5A/S6A, adapter nền tảng.

## Lộ trình triển khai

| Giai đoạn | Nội dung | Trạng thái trong repo |
|---|---|---|
| 0 | Chuẩn hóa nền tảng | Skill Standard + schema + config đã có |
| 1 | Core Skills | 5 Stage Skills + 3 Shared Skills đã có |
| 2 | Quality & Verification | Critic, Reviewer, Citation Validator, Quality Gates, Glossary đã có |
| 3 | Semi-Automation | Orchestrator + pipeline + state machine đã có (runtime adapter ngoài phạm vi) |
| 4 | Publishing & Revision | Assembler, Publisher, Revision đã có |
