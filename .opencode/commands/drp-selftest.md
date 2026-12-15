---
description: Chạy toàn bộ self-test của DRP framework
---
Chạy trong shell:

```powershell
Get-ChildItem drp-framework/orchestrator, drp-framework/skills -Recurse -Filter *.py |
  Where-Object { $_.DirectoryName -like '*\scripts' } |
  ForEach-Object { python $_.FullName --self-test }
```

Báo cáo số script pass/fail. Không bỏ qua script fail; nêu tên và output lỗi.
