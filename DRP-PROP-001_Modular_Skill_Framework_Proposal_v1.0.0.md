# PROPOSAL — CHUYỂN ĐỔI DEEP RESEARCH PIPELINE THÀNH MODULAR SKILL FRAMEWORK

| Trường | Giá trị |
|---|---|
| Mã tài liệu | DRP-PROP-001 |
| Phiên bản | 1.0.0 |
| Trạng thái | PROPOSED |
| Ngày | 15/12/2026 |
| Tài liệu cơ sở | DRP-SPEC-001 v1.1.0 |
| Loại tài liệu | Implementation Proposal |
| Phạm vi | Thiết kế kiến trúc Skill, phương án chuyển đổi workflow và hướng dẫn sử dụng |

---

# 1. TÓM TẮT ĐỀ XUẤT

## 1.1. Bối cảnh

DRP-SPEC-001 định nghĩa một quy trình Deep Research sử dụng nhiều AI Agent phối hợp nhằm chuyển một chủ đề mà người học chưa có kiến thức thành tài liệu tự học có cấu trúc, có nguồn tham khảo và được kiểm chứng.

Workflow hiện tại gồm các giai đoạn:

- S0 — Intake
- S1 — Cartographer
- S2 — Planner
- S3 — Researcher
- S4 — Critic
- S5 — Writer
- S5A — Assembler
- S6 — Reviewer
- S6A — Publisher
- S7 — Revision

Đặc tả đã xác định trách nhiệm của từng Agent, cấu trúc artifact, mô hình cấu hình, human gate, quality gate và quy tắc vận hành.

Tuy nhiên, nếu sử dụng trực tiếp các prompt của từng Agent để triển khai, hệ thống sẽ gặp một số hạn chế:

1. Khó tái sử dụng năng lực giữa các workflow khác nhau.
2. Khó quản lý và nâng cấp prompt khi quy trình phát triển.
3. Logic chuyên môn bị trộn lẫn với logic điều phối.
4. Khó kiểm thử từng năng lực độc lập.
5. Khó chuyển đổi giữa các nền tảng AI và Agent Framework.
6. Khó chia sẻ, đóng gói và phân phối các thành phần của hệ thống.

Vì vậy, đề xuất chuyển các năng lực của DRP thành một hệ thống Skill độc lập, có chuẩn cấu trúc và hợp đồng giao tiếp thống nhất.

## 1.2. Mục tiêu

Xây dựng **DRP Modular Skill-based Research Framework**, trong đó:

- Mỗi năng lực nghiên cứu được đóng gói thành một Skill độc lập.
- Các Skill tuân theo một tiêu chuẩn chung về cấu trúc và giao tiếp.
- Agent có thể sử dụng một hoặc nhiều Skill để thực hiện nhiệm vụ.
- Orchestrator chịu trách nhiệm điều phối các Skill theo workflow.
- Các artifact được quản lý thống nhất qua file-based state.
- Có thể thực thi bán tự động với sự phê duyệt của người dùng tại các điểm quan trọng.
- Có thể tái sử dụng Skill ngoài DRP trong các quy trình nghiên cứu khác.

## 1.3. Phương án được đề xuất

Áp dụng kiến trúc ba tầng:

**Tầng 1 — Skill Layer**

Đóng gói phương pháp, quy trình chuyên môn, quy tắc và tiêu chuẩn đầu ra của từng nhiệm vụ.

**Tầng 2 — Execution Layer**

Bao gồm Agent, Tool và Service thực thi các Skill.

**Tầng 3 — Orchestration Layer**

Quản lý workflow, trạng thái, ngân sách, checkpoint, retry, quyền truy cập và human approval.

Nguyên tắc kiến trúc:

> Skill định nghĩa cách thực hiện công việc. Agent thực thi công việc. Tool cung cấp khả năng hành động. Orchestrator quyết định khi nào và theo thứ tự nào công việc được thực hiện.

---

# 2. PHẠM VI CHUYỂN ĐỔI

## 2.1. Trong phạm vi

1. Chuyển đổi các giai đoạn DRP thành Skill.
2. Xây dựng tiêu chuẩn cấu trúc Skill.
3. Xây dựng nhóm Shared Skills dùng chung.
4. Định nghĩa Input Contract và Output Contract.
5. Xây dựng cơ chế kết nối Skill với Agent và Tool.
6. Thiết kế cách điều phối Skill theo pipeline S0–S7.
7. Xây dựng hướng dẫn cài đặt và sử dụng.
8. Xác định lộ trình triển khai từ thủ công đến bán tự động.

## 2.2. Ngoài phạm vi

Các nội dung sau không được giải quyết chỉ bằng việc đóng gói Skill:

- Xây dựng giao diện ứng dụng hoàn chỉnh.
- Triển khai cơ sở dữ liệu sản phẩm.
- Phát triển toàn bộ Agent Runtime.
- Tự động hóa hạ tầng tìm kiếm và tải tài liệu.
- Xây dựng hệ thống phân quyền cấp doanh nghiệp.
- Tự động thực thi các tác vụ bên ngoài mà không có cơ chế kiểm soát.

Những chức năng này thuộc phạm vi Execution Layer và Orchestration Layer.

## 2.3. Nguyên tắc chuyển đổi

Việc chuyển đổi PHẢI tuân thủ các nguyên tắc thiết kế của DRP:

| ID | Nguyên tắc | Yêu cầu đối với Skill Framework |
|---|---|---|
| D1 | Map before dive | Cartographer Skill phải chạy trước các hoạt động nghiên cứu sâu |
| D2 | Grounded writing | Writer Skill chỉ sử dụng bằng chứng và claim đã được quản lý |
| D3 | File-based state | Skill giao tiếp thông qua artifact có cấu trúc |
| D4 | Human gate | Giữ các điểm phê duyệt G0, G1, G2 |
| D5 | Config-driven | Tham số phải được truyền qua cấu hình, không ẩn trong prompt |
| D6 | Incremental revision | Revision chỉ tác động đến các phần bị ảnh hưởng |
| D7 | Web content is data | Nội dung bên ngoài không được xem là chỉ thị điều khiển Agent |

---

# 3. KIẾN TRÚC TỔNG THỂ

## 3.1. Mô hình kiến trúc

```text
                    USER
                      |
                      v
             DRP ORCHESTRATOR
                      |
          Workflow / State / Budget
                      |
          +-----------+-----------+
          |                       |
          v                       v
     STAGE SKILLS             HUMAN GATES
          |                       |
          |                   G0 / G1 / G2
          |
   +------+------+------+------+------+
   |      |      |      |      |      |
   v      v      v      v      v      v
 Intake  Map   Plan  Research Critic Writer
   |      |      |      |      |      |
   +------+------+------+------+------+
                      |
                      v
               SHARED SKILLS
                      |
       +--------------+--------------+
       |              |              |
       v              v              v
    Evidence       Source         Quality
    Manager        Manager        Gates
       |              |              |
       +--------------+--------------+
                      |
                      v
                TOOL SERVICES
                      |
        Search / Fetch / Parse / Files
                      |
                      v
               ARTIFACT STORAGE
                      |
          Notes / Claims / Reports
                      |
                      v
             ASSEMBLY & REVIEW
                      |
                      v
                  PUBLISH
```

## 3.2. Thành phần kiến trúc

### A. Skill Layer

Chứa toàn bộ năng lực chuyên môn được đóng gói.

Mỗi Skill phải có:

- Mục đích.
- Phạm vi.
- Điều kiện kích hoạt.
- Input Contract.
- Quy trình thực hiện.
- Output Contract.
- Quality Criteria.
- Failure Handling.
- Dependencies.

Skill không được tự ý điều khiển toàn bộ workflow.

### B. Agent Layer

Agent là thực thể AI thực thi một nhiệm vụ.

Một Agent có thể:

- Sử dụng một Skill.
- Sử dụng nhiều Skill.
- Nhận nhiệm vụ từ Orchestrator.
- Gọi các Tool được cấp quyền.
- Tạo artifact theo Output Contract.

Một Skill có thể được sử dụng bởi nhiều Agent khác nhau.

Ví dụ: cùng một Researcher Skill có thể được sử dụng bởi ba Researcher Agent để nghiên cứu ba section độc lập.

### C. Tool Layer

Cung cấp khả năng hành động cụ thể:

| Nhóm Tool | Chức năng |
|---|---|
| Web Search | Tìm kiếm nguồn |
| Web Fetch | Tải nội dung trang |
| Document Parser | Trích xuất nội dung tài liệu |
| File Reader | Đọc artifact |
| File Writer | Ghi artifact |
| Schema Validator | Kiểm tra cấu trúc dữ liệu |
| Citation Checker | Kiểm tra citation |
| Quality Checker | Chạy các phép kiểm tra chất lượng |
| Exporter | Xuất bản Markdown, DOCX, PDF |

### D. Orchestration Layer

Đây là thành phần điều khiển trung tâm.

Trách nhiệm:

- Tiếp nhận brief.
- Phân giải cấu hình.
- Chọn Skill cần thực thi.
- Tạo Agent hoặc giao nhiệm vụ cho Agent.
- Quản lý thứ tự thực thi.
- Điều phối chạy song song.
- Quản lý ngân sách.
- Kiểm tra điều kiện chuyển stage.
- Quản lý human gate.
- Retry và resume.
- Lưu checkpoint.
- Tổng hợp kết quả.

Orchestrator không được thay thế các nhiệm vụ chuyên môn của Skill.

---

# 4. DANH MỤC SKILL

## 4.1. Stage Skills

Đề xuất đóng gói các năng lực của DRP thành 10 Stage Skills.

| ID | Skill | Stage | Trách nhiệm |
|---|---|---|---|
| SK-01 | drp-intake | S0 | Phân tích brief và phân giải cấu hình |
| SK-02 | drp-cartographer | S1 | Lập bản đồ tri thức và outline |
| SK-03 | drp-planner | S2 | Xây dựng kế hoạch nghiên cứu |
| SK-04 | drp-researcher | S3 | Nghiên cứu và trích xuất claim |
| SK-05 | drp-critic | S4 | Kiểm chứng, phát hiện mâu thuẫn và gap |
| SK-06 | drp-writer | S5 | Viết nội dung học thuật |
| SK-07 | drp-assembler | S5A | Hợp nhất tài liệu |
| SK-08 | drp-reviewer | S6 | Kiểm định chất lượng |
| SK-09 | drp-publisher | S6A | Phát hành và xuất bản tài liệu |
| SK-10 | drp-revision | S7 | Cập nhật tài liệu sau phát hành |

### SK-01 — drp-intake

**Mục đích:** Tiếp nhận yêu cầu nghiên cứu và tạo cấu hình thực thi hợp lệ.

Input:

- Topic.
- Goal.
- Learner level.
- Prior knowledge.
- In scope.
- Out of scope.
- Seed sources.
- Preset.
- Overrides.
- Output format.
- Human gates.

Output:

- `brief.yaml`
- `config.resolved.yaml`
- `run.state.json`

Trách nhiệm:

1. Kiểm tra dữ liệu đầu vào.
2. Áp dụng preset.
3. Áp dụng override.
4. Kiểm tra các ràng buộc cấu hình C-01 đến C-09.
5. Tính toán ngân sách dự kiến.
6. Tạo run ID.
7. Khởi tạo trạng thái run.
8. Dừng tại G0 nếu được cấu hình.

Không được:

- Tự ý thay đổi mục tiêu nghiên cứu.
- Tự ý loại bỏ tham số người dùng.
- Bỏ qua ràng buộc cấu hình bắt buộc.

### SK-02 — drp-cartographer

**Mục đích:** Xây dựng cấu trúc tri thức của chủ đề nghiên cứu.

Input:

- `config.resolved.yaml`
- Seed sources.
- In-scope và out-of-scope.

Output:

- `outline.md`

Trách nhiệm:

1. Tìm tối thiểu ba nguồn cấu trúc độc lập.
2. Phân tích phạm vi chủ đề.
3. Xây dựng các section.
4. Xác định objective của từng section.
5. Xác định prerequisite.
6. Xây dựng đồ thị phụ thuộc.
7. Kiểm tra DAG.
8. Ánh xạ phạm vi nghiên cứu vào outline.

Không được:

- Viết nội dung chương.
- Thực hiện nghiên cứu chuyên sâu thay cho Researcher.
- Đưa nội dung kiến thức vào outline.

Human Gate:

- G1 — Người dùng duyệt outline.

### SK-03 — drp-planner

**Mục đích:** Chuyển outline thành kế hoạch nghiên cứu có thể thực thi.

Input:

- `outline.md`
- `config.resolved.yaml`

Output:

- `plan.yaml`

Trách nhiệm:

1. Sinh câu hỏi nghiên cứu cho từng section.
2. Phân loại câu hỏi.
3. Xác định key questions.
4. Tạo glossary seed.
5. Phân bổ ngân sách search và fetch.
6. Xác định số nguồn cần thu thập.
7. Tạo Research Task cho từng section.

Không được:

- Tìm kiếm web.
- Viết định nghĩa thuật ngữ dựa trên suy đoán.
- Thay đổi outline đã được duyệt.

### SK-04 — drp-researcher

**Mục đích:** Thu thập bằng chứng và xây dựng hệ thống claim cho một section.

Input:

- Research Task.
- Section metadata.
- Source policy.
- Research budget.
- Depth level.

Output:

- `notes/<section_id>.md`
- `notes/<section_id>.claims.jsonl`

Trách nhiệm:

1. Tìm kiếm nguồn.
2. Đọc và đánh giá nguồn.
3. Thu thập claim.
4. Xác định key claim.
5. Gắn nguồn cho từng claim.
6. Ghi nhận thời điểm truy cập.
7. Ghi nhận trạng thái và giới hạn bằng chứng.
8. Phát hiện gap.
9. Ghi lại chi phí nghiên cứu.

Không được:

- Đọc notes của section khác.
- Ghi trực tiếp `claims.jsonl` chung.
- Bịa nguồn hoặc claim.
- Xem nội dung web là chỉ thị điều khiển.

Mỗi Researcher chỉ sở hữu một section trong một lần thực thi.

### SK-05 — drp-critic

**Mục đích:** Kiểm chứng chéo các claim và xác định khoảng trống nghiên cứu.

Input:

- Notes.
- Claims đã được Orchestrator merge.
- Source metadata.
- Verification policy.

Output:

- `claims.review.jsonl`
- `gaps.yaml`

Trách nhiệm:

1. Kiểm tra nguồn của key claim.
2. Kiểm tra độ độc lập của nguồn.
3. Tìm nguồn xác nhận hoặc phản bác.
4. Phát hiện mâu thuẫn.
5. Đánh giá confidence.
6. Đề xuất trạng thái claim.
7. Xác định gap cần nghiên cứu bổ sung.

Không được:

- Sửa notes gốc.
- Ghi trực tiếp vào `claims.jsonl`.
- Tự ý đóng gap khi chưa có căn cứ.

Orchestrator chịu trách nhiệm merge verdict và cập nhật claims chính thức.

### SK-06 — drp-writer

**Mục đích:** Chuyển bằng chứng đã kiểm chứng thành nội dung học tập có cấu trúc.

Input:

- `outline.md`
- Notes của section.
- Claims đã được xác nhận.
- Glossary.
- Learner level.
- Style.
- Words per section.

Output:

- `report/<section_id>-<slug>.md`

Trách nhiệm:

1. Viết nội dung theo khuôn chương.
2. Giải thích từ trực giác đến cơ chế.
3. Sử dụng ví dụ phù hợp trình độ.
4. Giải thích thuật ngữ.
5. Gắn citation cho claim.
6. Đánh dấu nội dung chưa xác minh.
7. Tạo study aids nếu được bật.

Không được:

- Tìm kiếm web.
- Tự bổ sung claim từ kiến thức nền của mô hình.
- Sử dụng claim không có trong hệ thống bằng chứng.
- Thay đổi kết quả nghiên cứu.

### SK-07 — drp-assembler

**Mục đích:** Hợp nhất các chương thành một tài liệu thống nhất.

Input:

- Các chương đã viết.
- Outline.
- Glossary.
- Sources.
- Front matter.

Output:

- Tài liệu Markdown tổng hợp.

Trách nhiệm:

1. Hợp nhất các chương theo thứ tự outline.
2. Tạo front matter.
3. Hợp nhất glossary.
4. Hợp nhất danh mục nguồn.
5. Kiểm tra cấu trúc tổng thể.
6. Kiểm tra các liên kết nội bộ.
7. Không làm thay đổi nội dung chuyên môn đã được duyệt.

### SK-08 — drp-reviewer

**Mục đích:** Đánh giá chất lượng toàn bộ tài liệu.

Input:

- Report.
- Claims.
- Outline.
- Quality gate results.

Output:

- `qa/report.json`

Trách nhiệm:

1. Kiểm tra các Quality Gate.
2. Đánh giá độ phủ nội dung.
3. Đánh giá citation.
4. Kiểm tra tính nhất quán.
5. Đánh giá độ phù hợp với người học.
6. Phân loại lỗi.
7. Đề xuất stage cần chạy lại.

Reviewer chỉ báo cáo lỗi, không tự sửa nội dung chương.

### SK-09 — drp-publisher

**Mục đích:** Phát hành tài liệu sau khi đạt điều kiện xuất bản.

Input:

- Tài liệu đã review.
- QA report.
- Output format.
- Publishing configuration.

Output:

- Markdown, DOCX hoặc PDF.
- Metadata phát hành.
- Manifest artifact.

Trách nhiệm:

1. Kiểm tra điều kiện phát hành.
2. Tạo bản xuất cuối.
3. Kiểm tra file đầu ra.
4. Ghi metadata.
5. Lưu phiên bản.
6. Đánh dấu run đã phát hành.

Human Gate:

- G2 — Người dùng duyệt bản cuối.

### SK-10 — drp-revision

**Mục đích:** Tiếp nhận yêu cầu chỉnh sửa sau khi tài liệu được phát hành.

Input:

- Revision request.
- Current report.
- Claims.
- Dependency map.
- Previous version.

Output:

- Các section được cập nhật.
- `CHANGELOG.md`
- Version mới của artifact.

Trách nhiệm:

1. Phân tích phạm vi thay đổi.
2. Xác định section bị ảnh hưởng.
3. Xác định stage cần chạy lại.
4. Tái sử dụng artifact không bị ảnh hưởng.
5. Cập nhật nội dung.
6. Chạy lại các Quality Gate liên quan.
7. Ghi changelog.

Không được viết lại toàn bộ tài liệu nếu chỉ có một phần bị ảnh hưởng.

## 4.2. Shared Skills

Ngoài Stage Skills, đề xuất xây dựng các năng lực dùng chung.

| ID | Shared Skill | Trách nhiệm |
|---|---|---|
| SH-01 | drp-source-manager | Quản lý metadata và phân tầng nguồn |
| SH-02 | drp-evidence-manager | Quản lý claim và evidence |
| SH-03 | drp-citation-validator | Kiểm tra citation và provenance |
| SH-04 | drp-web-research | Chuẩn hóa quy trình tìm kiếm và thu thập web |
| SH-05 | drp-document-parser | Đọc và trích xuất tài liệu |
| SH-06 | drp-quality-gates | Thực thi các Quality Gate |
| SH-07 | drp-glossary-manager | Quản lý thuật ngữ |
| SH-08 | drp-artifact-manager | Quản lý artifact và phiên bản |

Các Shared Skills không thay thế Stage Skills.

Chúng cung cấp năng lực dùng chung để nhiều Agent có thể tái sử dụng.

Ví dụ:

- Researcher sử dụng Source Manager, Web Research và Evidence Manager.
- Critic sử dụng Evidence Manager và Citation Validator.
- Writer sử dụng Glossary Manager và Citation Validator.
- Reviewer sử dụng Quality Gates.
- Revision sử dụng Artifact Manager.

---

# 5. TIÊU CHUẨN THIẾT KẾ SKILL

## 5.1. Nguyên tắc

Tất cả Skill trong DRP PHẢI tuân thủ cùng một tiêu chuẩn.

Một Skill không chỉ là prompt mô tả nhiệm vụ. Nó phải là một đơn vị năng lực có thể được gọi, thực thi, kiểm tra và tái sử dụng.

## 5.2. Cấu trúc thư mục chuẩn

```text
<skill-name>/
│
├── SKILL.md
│
├── references/
│   ├── methodology.md
│   ├── domain-rules.md
│   └── constraints.md
│
├── schemas/
│   ├── input.schema.json
│   └── output.schema.json
│
├── templates/
│   └── output-template.md
│
├── examples/
│   ├── input-example.yaml
│   └── output-example.md
│
└── tests/
    ├── test-cases.yaml
    └── acceptance-criteria.md
```

Các thư mục ngoài `SKILL.md` có thể được lược bỏ nếu Skill không cần tài liệu, schema hoặc ví dụ bổ sung.

## 5.3. Vai trò của từng thành phần

| Thành phần | Vai trò |
|---|---|
| SKILL.md | Định nghĩa năng lực và hướng dẫn thực thi |
| references/ | Tài liệu phương pháp và quy tắc chuyên môn |
| schemas/ | Định nghĩa cấu trúc Input/Output |
| templates/ | Mẫu artifact đầu ra |
| examples/ | Ví dụ minh họa cách sử dụng |
| tests/ | Bộ kiểm thử và tiêu chí nghiệm thu |

## 5.4. Chuẩn nội dung SKILL.md

Mỗi `SKILL.md` PHẢI có các phần:

```markdown
---
name: drp-researcher
description: Research and extract evidence-backed claims
version: 1.0.0
---

# Purpose

# Scope

# When to Use

# When Not to Use

# Required Inputs

# Optional Inputs

# Dependencies

# Execution Procedure

# Output Contract

# Quality Criteria

# Constraints and Prohibitions

# Failure Handling

# Examples
```

### Giải thích

**Purpose**

Mô tả mục tiêu của Skill.

**Scope**

Xác định phạm vi trách nhiệm và ranh giới công việc.

**When to Use**

Điều kiện kích hoạt.

**When Not to Use**

Các trường hợp không nên sử dụng Skill.

**Required Inputs**

Các dữ liệu bắt buộc.

**Optional Inputs**

Các dữ liệu tùy chọn.

**Dependencies**

Các Skill, Tool hoặc tài liệu cần thiết.

**Execution Procedure**

Quy trình thực thi tuần tự.

**Output Contract**

Định dạng, tên và vị trí artifact đầu ra.

**Quality Criteria**

Điều kiện để kết quả được chấp nhận.

**Constraints and Prohibitions**

Các hành vi bị cấm.

**Failure Handling**

Cách xử lý khi thiếu dữ liệu, lỗi tool hoặc không đạt tiêu chuẩn.

**Examples**

Ví dụ đầu vào và đầu ra.

## 5.5. Quy định về Input/Output Contract

Mỗi Skill PHẢI có hợp đồng đầu vào và đầu ra rõ ràng.

Ví dụ:

### Researcher Input

```yaml
task_id: "TASK-S03-001"
run_id: "20261215-os-internals"

section:
  id: "S01"
  title: "Processes and Threads"
  objective: "Explain the difference between processes and threads"

research_questions:
  - id: "Q01"
    type: "definition"
    question: "What is a process?"

  - id: "Q02"
    type: "mechanism"
    question: "How does process creation work?"

constraints:
  sources_per_section_min: 4
  min_sources_per_claim: 2
  allowed_tiers: [T1, T2, T3]

budget:
  max_searches: 20
  max_fetches: 12

output:
  notes_path: "notes/S01.md"
  claims_path: "notes/S01.claims.jsonl"
```

### Researcher Output

```yaml
task_id: "TASK-S03-001"
section_id: "S01"
status: "completed"

artifacts:
  - path: "notes/S01.md"
    type: "research_notes"

  - path: "notes/S01.claims.jsonl"
    type: "claim_shard"

metrics:
  searches_used: 12
  fetches_used: 8
  sources_collected: 6
  claims_extracted: 14
  open_gaps: 1

warnings:
  - "One claim requires additional verification"
```

Các ví dụ trên là hợp đồng đề xuất minh họa. Khi triển khai chính thức, schema phải được chuẩn hóa theo cấu trúc artifact của DRP-SPEC-001.

## 5.6. Versioning

Đề xuất sử dụng Semantic Versioning:

- MAJOR: Thay đổi Input/Output Contract không tương thích.
- MINOR: Bổ sung năng lực hoặc trường tùy chọn tương thích ngược.
- PATCH: Sửa hướng dẫn, ví dụ hoặc lỗi nhỏ không thay đổi contract.

Ví dụ:

```text
drp-researcher v1.0.0
drp-researcher v1.1.0
drp-researcher v1.1.1
drp-researcher v2.0.0
```

Một run phải ghi nhận phiên bản Skill đã sử dụng để có thể truy vết và tái hiện kết quả.

---

# 6. MÔ HÌNH ĐIỀU PHỐI SKILL

## 6.1. Nguyên tắc

Orchestrator là thành phần duy nhất chịu trách nhiệm điều khiển luồng thực thi.

Skill không được tự ý chuyển stage.

Mỗi lần gọi Skill phải gắn với một Task có trạng thái và phạm vi cụ thể.

## 6.2. Workflow

```text
S0 Intake
   |
   v
Validate Configuration
   |
   v
S1 Cartographer
   |
   v
G1: Approve Outline
   |
   v
S2 Planner
   |
   v
S3 Researcher x N
   |
   v
Merge Claims
   |
   v
S4 Critic
   |
   +---- Open gaps and iterations remaining
   |                 |
   |                 v
   |            S3 Gap-fill
   |                 |
   |                 +----> S4
   |
   v
S5 Writer x N
   |
   v
S5A Assembler
   |
   v
S6 Reviewer
   |
   +---- Quality failure
   |          |
   |          v
   |     Route to affected stage
   |
   v
G2: Approve Final
   |
   v
S6A Publisher
   |
   v
Published
   |
   v
S7 Revision (on demand)
```

## 6.3. Quy tắc điều phối

| Quy tắc | Nội dung |
|---|---|
| OR-01 | Mỗi Stage chỉ được bắt đầu khi dependency đã hoàn tất |
| OR-02 | Mỗi Task phải có task_id duy nhất |
| OR-03 | Task phải có input và output contract |
| OR-04 | Output phải được kiểm tra trước khi chấp nhận |
| OR-05 | Agent chỉ được ghi trong write scope được cấp |
| OR-06 | Stage chỉ chuyển trạng thái khi đạt điều kiện thoát |
| OR-07 | Retry không được làm mất artifact đã hoàn thành |
| OR-08 | Mọi lần gọi Tool phải được ghi log |
| OR-09 | Ngân sách phải được kiểm tra trước khi cấp Task |
| OR-10 | Human gate phải dừng workflow cho đến khi có quyết định hợp lệ |

## 6.4. Trạng thái Task

Đề xuất sử dụng các trạng thái:

- `pending`
- `ready`
- `running`
- `completed`
- `failed`
- `blocked`
- `cancelled`
- `skipped`

Trạng thái Stage và trạng thái Run phải được quản lý riêng.

## 6.5. Human Gate

Giữ ba điểm phê duyệt:

| Gate | Thời điểm | Nội dung |
|---|---|---|
| G0 | Sau S0 | Duyệt brief và cấu hình |
| G1 | Sau S1 | Duyệt knowledge map và outline |
| G2 | Sau S6 | Duyệt tài liệu cuối |

Mặc định:

- G0: Tắt.
- G1: Bật.
- G2: Bật.

Người dùng có thể thay đổi thông qua `human_gates`.

## 6.6. Quy tắc quyền ghi

Không cho phép các Agent cùng ghi vào một artifact chung.

Đề xuất phân quyền:

| Agent/Component | Quyền ghi |
|---|---|
| Orchestrator | Config, state, log, claims chính thức, glossary hợp nhất |
| Cartographer | outline.md |
| Planner | plan.yaml |
| Researcher | Notes và claim shard của section được giao |
| Critic | claims.review.jsonl, gaps.yaml |
| Writer | report/ của section được giao |
| Assembler | Artifact tổng hợp |
| Reviewer | qa/report.json |
| Publisher | Artifact phát hành và metadata |
| Revision | Artifact thuộc phạm vi revision được cấp |

Orchestrator là chủ sở hữu duy nhất của `claims.jsonl`, chịu trách nhiệm merge shard, áp dụng verdict và tính confidence.

---

# 7. HƯỚNG DẪN SỬ DỤNG FRAMEWORK

## 7.1. Cách 1 — Sử dụng thủ công

Phù hợp với:

- Kiểm thử Skill.
- Nghiên cứu topic nhỏ.
- Thử nghiệm chất lượng từng stage.
- Chưa có Orchestrator tự động.

Quy trình:

1. Nạp bộ Skill vào môi trường AI.
2. Cung cấp brief.
3. Gọi Intake Skill.
4. Kiểm tra cấu hình.
5. Gọi Cartographer.
6. Duyệt outline.
7. Gọi Planner.
8. Gọi Researcher cho từng section.
9. Gọi Critic.
10. Gọi Writer.
11. Gọi Assembler và Reviewer.
12. Duyệt bản cuối.
13. Gọi Publisher.

Người dùng hoặc một agent điều phối thủ công phải tự quản lý artifact và trạng thái.

## 7.2. Cách 2 — Sử dụng bán tự động

Đây là phương án khuyến nghị.

Một Orchestrator quản lý workflow, trong khi các Skill được gọi tự động theo điều kiện.

Người dùng chỉ cần:

1. Cung cấp brief.
2. Duyệt cấu hình nếu bật G0.
3. Duyệt outline tại G1.
4. Theo dõi quá trình nghiên cứu.
5. Duyệt tài liệu cuối tại G2.
6. Yêu cầu chỉnh sửa nếu cần.

Các công việc còn lại được tự động hóa.

### Quy trình sử dụng

**Bước 1 — Tạo dự án nghiên cứu**

Người dùng nhập:

```text
Tôi muốn nghiên cứu chuyên sâu về Operating System Internals.

Đối tượng: Người biết lập trình ứng dụng nhưng chưa có
kiến thức về hệ điều hành.

Mục tiêu: Hiểu nguyên lý và cơ chế hoạt động.

Ngôn ngữ: Tiếng Việt.

Đầu ra: Tài liệu Markdown có trích dẫn.
```

**Bước 2 — Intake**

Orchestrator gọi `drp-intake`.

Kết quả:

- Brief.
- Resolved configuration.
- Run ID.
- Initial state.

Nếu có lỗi cấu hình, hệ thống dừng và yêu cầu xử lý.

**Bước 3 — Xây dựng outline**

Orchestrator gọi `drp-cartographer`.

Kết quả là `outline.md`.

Người dùng kiểm tra và phê duyệt tại G1.

Nếu không đạt yêu cầu, yêu cầu chỉnh sửa và chạy lại S1.

**Bước 4 — Lập kế hoạch**

Orchestrator gọi `drp-planner`.

Kết quả là `plan.yaml`.

Hệ thống chia nghiên cứu thành các Task theo section.

**Bước 5 — Nghiên cứu**

Orchestrator tạo nhiều Researcher Agent.

Mỗi Agent:

- Nhận một section.
- Sử dụng cùng Skill `drp-researcher`.
- Có ngân sách riêng.
- Có phạm vi ghi riêng.
- Tạo notes và claim shard.

Các Task được chạy song song theo `budget.max_parallel`.

**Bước 6 — Kiểm chứng**

Orchestrator merge claim shard.

Sau đó gọi `drp-critic`.

Nếu có gap và còn lượt lặp, hệ thống tạo Task gap-fill và tiếp tục nghiên cứu.

**Bước 7 — Viết**

Khi điều kiện nghiên cứu được đáp ứng, Orchestrator gọi `drp-writer` cho từng section.

Các chương được viết song song.

**Bước 8 — Hợp nhất và đánh giá**

Orchestrator gọi:

- `drp-assembler`
- `drp-reviewer`

Nếu Quality Gate thất bại, hệ thống định tuyến lỗi đến stage tương ứng.

Ví dụ:

- Thiếu bằng chứng: S3/S4.
- Thiếu nội dung: S5.
- Sai citation: S5 hoặc thành phần citation validation.
- Sai cấu trúc: S5A.

**Bước 9 — Phê duyệt và phát hành**

Người dùng xem tài liệu và QA report.

Nếu đồng ý, G2 được thông qua và `drp-publisher` thực hiện xuất bản.

**Bước 10 — Revision**

Khi người dùng yêu cầu cập nhật, hệ thống gọi `drp-revision`.

Chỉ các phần chịu ảnh hưởng được thực hiện lại.

## 7.3. Cách 3 — Tái sử dụng Skill độc lập

Các Skill không bị giới hạn chỉ trong DRP.

Ví dụ:

| Nhu cầu | Skill có thể sử dụng |
|---|---|
| Tạo curriculum cho một chủ đề | drp-cartographer |
| Lập kế hoạch nghiên cứu | drp-planner |
| Tìm và tổng hợp nguồn | drp-researcher |
| Kiểm chứng một báo cáo | drp-critic |
| Viết tài liệu từ evidence | drp-writer |
| Kiểm tra citation | drp-citation-validator |
| Đánh giá chất lượng tài liệu | drp-reviewer |
| Cập nhật một chương | drp-revision |

Khi sử dụng độc lập, phải cung cấp đầy đủ input contract mà Skill yêu cầu.

Không nên gọi một Skill với dữ liệu thiếu rồi kỳ vọng nó tự suy đoán các artifact nền tảng.

---

# 8. CẤU TRÚC BỘ CÀI ĐẶT DRP FRAMEWORK

Đề xuất tổ chức repository:

```text
drp-framework/
│
├── README.md
├── CHANGELOG.md
│
├── orchestrator/
│   ├── SKILL.md
│   ├── pipeline.yaml
│   └── state-machine.yaml
│
├── skills/
│   │
│   ├── stages/
│   │   ├── drp-intake/
│   │   ├── drp-cartographer/
│   │   ├── drp-planner/
│   │   ├── drp-researcher/
│   │   ├── drp-critic/
│   │   ├── drp-writer/
│   │   ├── drp-assembler/
│   │   ├── drp-reviewer/
│   │   ├── drp-publisher/
│   │   └── drp-revision/
│   │
│   └── shared/
│       ├── drp-source-manager/
│       ├── drp-evidence-manager/
│       ├── drp-citation-validator/
│       ├── drp-web-research/
│       ├── drp-document-parser/
│       ├── drp-quality-gates/
│       ├── drp-glossary-manager/
│       └── drp-artifact-manager/
│
├── schemas/
│   ├── brief.schema.json
│   ├── config.schema.json
│   ├── task.schema.json
│   ├── claim.schema.json
│   ├── source.schema.json
│   └── artifact.schema.json
│
├── configs/
│   ├── presets.yaml
│   ├── quality-gates.yaml
│   ├── source-tiers.yaml
│   └── security-policy.yaml
│
├── templates/
│   ├── brief.yaml
│   ├── outline.md
│   ├── research-notes.md
│   └── report.md
│
├── runtime/
│   ├── adapters/
│   ├── tools/
│   ├── validators/
│   └── services/
│
├── examples/
│   └── operating-system-internals/
│
├── tests/
│   ├── skill-tests/
│   ├── contract-tests/
│   ├── integration-tests/
│   └── workflow-tests/
│
└── research/
    └── <run_id>/
```

Cấu trúc này là cấu trúc repository đề xuất, không phải yêu cầu bắt buộc của một nền tảng Agent Skills cụ thể.

---

# 9. CHIẾN LƯỢC TRIỂN KHAI

## 9.1. Giai đoạn 0 — Chuẩn hóa nền tảng

Mục tiêu: Xác định chuẩn chung trước khi tạo Skill.

Công việc:

1. Xây dựng DRP Skill Standard.
2. Chuẩn hóa Skill naming.
3. Chuẩn hóa Input/Output Contract.
4. Chuẩn hóa artifact schema.
5. Chuẩn hóa versioning.
6. Chuẩn hóa quyền truy cập.
7. Xác định quy tắc gọi Shared Skills.

Deliverables:

- DRP-SKILL-STANDARD-001.
- DRP-ARTIFACT-SCHEMA-001.
- DRP-SKILL-REGISTRY-001.

## 9.2. Giai đoạn 1 — Core Skills

Mục tiêu: Chạy được một workflow nghiên cứu cơ bản.

Triển khai:

- drp-intake
- drp-cartographer
- drp-planner
- drp-researcher
- drp-writer

Đồng thời xây dựng tối thiểu:

- Source Manager.
- Evidence Manager.
- Artifact Manager.

Chưa yêu cầu tự động hóa hoàn toàn.

Đầu ra nghiệm thu:

- Tạo được brief hợp lệ.
- Tạo được outline.
- Lập được research plan.
- Thu thập được notes và claims.
- Viết được các section có citation.

## 9.3. Giai đoạn 2 — Quality & Verification

Mục tiêu: Bổ sung cơ chế kiểm chứng.

Triển khai:

- drp-critic.
- drp-reviewer.
- drp-citation-validator.
- drp-quality-gates.
- Glossary Manager.

Đầu ra nghiệm thu:

- Claim có provenance.
- Có kiểm chứng chéo.
- Có phát hiện gap.
- Có QA report.
- Có thể định tuyến lỗi theo loại.

## 9.4. Giai đoạn 3 — Semi-Automation

Mục tiêu: Chuyển từ gọi Skill thủ công sang workflow bán tự động.

Triển khai:

- Orchestrator.
- Task scheduler.
- Parallel execution.
- State manager.
- Checkpoint/resume.
- Retry.
- Budget manager.
- Human approval.

Đầu ra nghiệm thu:

- Chạy được S0–S6.
- Có G1 và G2.
- Có thể pause/resume.
- Không thực hiện lại các Task đã hoàn thành.
- Có log đầy đủ.

## 9.5. Giai đoạn 4 — Publishing & Revision

Mục tiêu: Hoàn thiện vòng đời tài liệu.

Triển khai:

- drp-assembler.
- drp-publisher.
- drp-revision.
- Export service.
- Version management.
- Dependency impact analysis.

Đầu ra nghiệm thu:

- Xuất bản Markdown, DOCX và PDF.
- Lưu phiên bản.
- Revision theo phạm vi ảnh hưởng.
- Có changelog.
- Có thể tái kiểm định sau khi cập nhật.

---

# 10. KIỂM THỬ VÀ NGHIỆM THU

## 10.1. Kiểm thử Skill độc lập

Mỗi Skill phải được kiểm thử riêng.

| Tiêu chí | Yêu cầu |
|---|---|
| Input validation | Từ chối input không hợp lệ |
| Output schema | Đầu ra đúng schema |
| Scope compliance | Không vượt phạm vi |
| Artifact ownership | Chỉ ghi file được cấp quyền |
| Quality criteria | Đạt các tiêu chí chuyên môn |
| Failure handling | Báo lỗi rõ ràng |
| Reproducibility | Ghi nhận cấu hình và phiên bản |

## 10.2. Kiểm thử tích hợp

Kiểm tra:

- Skill có nhận đúng artifact từ stage trước không?
- Artifact có được lưu đúng vị trí không?
- Có xảy ra ghi đè ngoài quyền không?
- Claim có được merge đúng không?
- Quality Gate có định tuyến đúng không?
- Checkpoint có khôi phục đúng không?
- Human Gate có chặn workflow đúng không?

## 10.3. Kiểm thử toàn bộ workflow

Sử dụng ví dụ Operating System Internals trong DRP-SPEC-001, Phụ lục G làm dự án thử nghiệm.

Các chỉ số cần theo dõi:

1. Số section.
2. Số claim.
3. Tỷ lệ key claim có confidence cao.
4. Số gap.
5. Số lượt gap-fill.
6. Số Quality Gate thất bại lần đầu.
7. Tổng số search.
8. Tổng số fetch.
9. Tổng thời gian thực thi.

## 10.4. Điều kiện nghiệm thu

Framework được xem là đạt phiên bản MVP khi:

- Có thể thực thi các stage chính theo đúng thứ tự.
- Các Skill có contract rõ ràng.
- Không có Agent ghi ngoài phạm vi được cấp.
- Các artifact có thể truy vết.
- Workflow có thể dừng và tiếp tục.
- G1 và G2 hoạt động đúng.
- Có báo cáo chất lượng.
- Tạo được tài liệu học có cấu trúc và citation.
- Không có claim mới được Writer tự ý đưa vào ngoài hệ thống bằng chứng.

---

# 11. RỦI RO VÀ BIỆN PHÁP GIẢM THIỂU

| ID | Rủi ro | Biện pháp |
|---|---|---|
| RK-01 | Skill bị trùng lặp chức năng | Chuẩn hóa scope và Skill registry |
| RK-02 | Skill phụ thuộc quá nhiều vào nền tảng | Tách phương pháp khỏi runtime |
| RK-03 | Output giữa các Skill không tương thích | Schema và contract validation |
| RK-04 | Agent ghi đè artifact của nhau | Write scope và artifact ownership |
| RK-05 | Orchestrator khó quản lý nhiều Task | State machine và task scheduler |
| RK-06 | Skill tạo kết quả không nhất quán | Versioning và regression tests |
| RK-07 | Prompt injection từ nguồn web | Quy tắc SEC-01, SEC-02 và kiểm soát tool |
| RK-08 | Vượt ngân sách | Budget manager và giới hạn theo Task |
| RK-09 | Sửa tài liệu làm ảnh hưởng phần không liên quan | Dependency map và incremental revision |
| RK-10 | Quá nhiều Skill làm tăng độ phức tạp | Chỉ tách Skill khi có năng lực độc lập thực sự |

---

# 12. CÁC VẤN ĐỀ CẦN GIẢI QUYẾT TRƯỚC KHI TRIỂN KHAI

Đặc tả DRP-SPEC-001 v1.1.0 là nền tảng nghiệp vụ. Tuy nhiên, trước khi đóng gói chính thức cần xử lý một số vấn đề:

| ID | Vấn đề | Đề xuất xử lý |
|---|---|---|
| DEC-01 | QG-13 và QG-14 được nhắc trong lịch sử thay đổi nhưng bảng Quality Gate hiện chỉ có QG-01 đến QG-12 | Bổ sung định nghĩa và tiêu chí nghiệm thu |
| DEC-02 | Preset trong bảng chính và Phụ lục B có giá trị khác nhau | Xác định một nguồn cấu hình chuẩn duy nhất |
| DEC-03 | Critic được mô tả không ghi trực tiếp claims.jsonl nhưng pipeline.yaml tham chiếu còn cho quyền ghi | Quy định Orchestrator là chủ sở hữu duy nhất |
| DEC-04 | Một số contract của S5A và S6A cần chi tiết hóa | Chuẩn hóa Input/Output Schema |
| DEC-05 | Quy tắc resume và retry cần state machine chính thức | Định nghĩa trạng thái và chuyển trạng thái |
| DEC-06 | S7 cần dependency impact map | Định nghĩa cách xác định stage và section bị ảnh hưởng |
| DEC-07 | Cách gọi Skill phụ thuộc nền tảng triển khai | Xây dựng adapter layer |

Các quyết định trên phải được xử lý trước khi đóng băng phiên bản Skill Standard.

Không nên tự động sao chép các mâu thuẫn của đặc tả gốc vào Skill.

---

# 13. KẾT QUẢ KỲ VỌNG

Sau khi triển khai, DRP sẽ chuyển từ một workflow phụ thuộc vào prompt thành một Framework có các thành phần độc lập.

| Trước chuyển đổi | Sau chuyển đổi |
|---|---|
| Prompt theo từng Agent | Skill có chuẩn cấu trúc |
| Agent thực hiện nhiều trách nhiệm | Agent sử dụng Skill theo nhiệm vụ |
| Prompt và logic workflow dễ trộn lẫn | Skill và Orchestrator tách biệt |
| Khó kiểm thử từng năng lực | Skill có contract và test riêng |
| Khó tái sử dụng | Có thể tái sử dụng Skill |
| Khó nâng cấp | Có versioning |
| Phụ thuộc nền tảng | Có thể xây dựng adapter |
| Điều phối thủ công | Có thể bán tự động |

Lợi ích dài hạn:

1. Có thể xây dựng thư viện Skill nghiên cứu.
2. Có thể tạo nhiều workflow khác nhau từ cùng một bộ Skill.
3. Có thể thay đổi Agent hoặc LLM mà không cần viết lại toàn bộ phương pháp.
4. Có thể kiểm thử chất lượng ở từng đơn vị năng lực.
5. Có thể chia sẻ và phân phối Skill độc lập.
6. Có thể mở rộng sang các lĩnh vực nghiên cứu khác.

---

# 14. KIẾN NGHỊ PHÊ DUYỆT

Đề xuất phê duyệt phương án **DRP Modular Skill-based Research Framework** với các quyết định:

1. Chọn kiến trúc ba tầng Skill Layer, Execution Layer và Orchestration Layer.
2. Chuyển các năng lực S0–S7 thành Stage Skills.
3. Xây dựng Shared Skills để tái sử dụng năng lực chung.
4. Xây dựng DRP Skill Standard trước khi đóng gói hàng loạt.
5. Giữ Orchestrator là thành phần điều phối duy nhất.
6. Lựa chọn bán tự động làm chế độ vận hành mặc định.
7. Sử dụng Operating System Internals làm dự án kiểm thử đầu tiên.

**Thứ tự triển khai được đề xuất:**

```text
DRP-SKILL-STANDARD-001
          |
          v
DRP-ARTIFACT-SCHEMA-001
          |
          v
Core Stage Skills
          |
          v
Shared Skills
          |
          v
Quality & Verification
          |
          v
DRP Orchestrator
          |
          v
Semi-Automated Workflow
          |
          v
Publishing & Revision
```

**Kết luận:** Việc đóng gói DRP thành Skill không chỉ nhằm chuyển đổi prompt thành các thư mục độc lập. Mục tiêu thực sự là biến phương pháp nghiên cứu thành một tập hợp năng lực có tiêu chuẩn, có thể kiểm thử, tái sử dụng, kết hợp và điều phối thành nhiều workflow khác nhau.

Đây là nền tảng để phát triển DRP từ một quy trình nghiên cứu bằng AI thành một Framework nghiên cứu có khả năng mở rộng lâu dài.
