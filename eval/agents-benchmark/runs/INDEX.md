# Benchmark runs

[Türkçe](INDEX.tr.md)

Every run has its own folder; a new run never changes an earlier one. Newest first.

| Run | Date | Agents | Models | Tasks | Runs | Mean score | Report |
|---|---|---|---|---|---|---|---|
| 2026-12-10_0420_after-findings-31-35 | 2026-12-10 04:20 | AI IQ 300 1.0.1 (`4107a34`), Cline 3.0.76 | nemotron-3-ultra-550b-a55b, nemotron-3.5-super-vl-120b-a12b | 12 | 48 | nemotron-3-ultra-550b-a55b: AI IQ 300 97.1, Cline 87.9<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 99.8, Cline 91.4 | [report](2026-12-10_0420_after-findings-31-35/report/REPORT.md) |
| 2026-12-10_0242_after-findings-1-30 | 2026-12-10 02:42 | AI IQ 300 1.0.1, Cline 3.0.76 | nemotron-3-ultra-550b-a55b, nemotron-3.5-super-vl-120b-a12b | 12 | 48 | nemotron-3-ultra-550b-a55b: AI IQ 300 96.6, Cline 87.7<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 94.3, Cline 93.8 | [report](2026-12-10_0242_after-findings-1-30/report/REPORT.md) |

## Notes

- **2026-12-10_0420_after-findings-31-35:** Run 4: after FINDINGS 31-35 were fixed. AI IQ 300 ran the code of commit 4107a34 (v1.1.0); VERSION still said 1.0.1 during the run, only the About page and docs changed after it.
- **2026-12-10_0242_after-findings-1-30:** Run 3: after FINDINGS 1-30 were fixed; its own findings are FINDINGS 31-35.

## Earlier runs (summary only, raw data not kept)

Runs 1 and 2 used the same 12 tasks and both Nemotron models, before the fixes in FINDINGS.md. Their results folders were deleted before run 3, so there is no report or raw data to keep; these are the mean scores their reports gave. Run 2 is described in detail in [FINDINGS.md](../FINDINGS.md).

| Run | Date | Mean score |
|---|---|---|
| Run 1 | 2026-12-09 | nemotron-3-ultra-550b-a55b: AI IQ 300 90.0, Cline 85.8<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 78.5, Cline 95.0 |
| Run 2 | 2026-12-10 | nemotron-3-ultra-550b-a55b: AI IQ 300 96.2, Cline 87.6<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 88.8, Cline 93.4 |
