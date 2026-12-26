# AI Usage Declaration

<!-- Owner: Kaan (K1, K4), 26 December 2026. Summary of docs/ai_usage_log.md; place at the end of the report. -->

Every use of an AI tool in this project is recorded, one row per task, in `docs/ai_usage_log.md` (44 entries from 9 to 26 December 2026). The six items below summarise that log.

**1. AI tools used.**
Claude Code (Anthropic; 16 entries: Kaan Efe Şahin 15, Osman Bahadır Maden 1), Claude on claude.ai (Anthropic; 8 entries, Osman Bahadır Maden) and ChatGPT (OpenAI; 20 entries: Halil Pehlivan 11, Sude Akat 9). Gamma (gamma.app) was used to lay out the presentation slides from text written for the team; it was set to keep the text unchanged and not to add AI images.

**2. Purpose of use.**
- Code: the data layer, special-code mapping, folds, preprocessing, clustering, Extension 1 and the figures (Kaan); the metrics, models, feature selection, cross-validation runner, experiment registry, sampling experiments and reproduction script (Osman); the data profile, leakage scan, Excel export and independent metric verification (Halil); the feature-type and data-dictionary scripts (Sude).
- Unit, integration and validation tests for this code.
- Documents: decision records (ADRs), work logs, drafts of the report sections, table and figure captions, task lists and the presentation text.
- Checks: comparing the numbers in the report with the result files and the method text with the code.

**3. Example prompts or requests** (translated from Turkish where needed).
- "Implement data loading and special-code mapping, record the raw data's fingerprint (SHA256), add tests, and write a complete work-log report." (Kaan, Claude Code)
- "Fill in configs/shared/base.yaml. This is the project's single shared configuration file." (Kaan, Claude Code)
- The day's task list as a text file, followed by "do it" and, after review, "commit it". (Osman, Claude)
- A request to recompute the classification metrics from the saved out-of-fold predictions. (Halil, ChatGPT)
- A request to reduce the data dictionary from 778 to 132 features for the new data version, remove the 18 duplicate columns and update the special codes. (Sude, ChatGPT)

**4. Code or text accepted from AI.**
Most of the code, the tests and the first drafts of the documents and report sections were generated with AI assistance. They were kept only after the responsible team member had read and checked them. The official experiments were run by team members, not by an AI tool.

**5. Code or text substantially modified by the team.**
The analytic decisions were made by the team, and the AI output was changed where it did not match them. Examples: dropping the 18 duplicate columns and keeping `ASDDrType_23` in the new data version; the 5% minimum cluster size and the shuffled-label reference in Extension 1 (Kaan); scoring all features as discrete in mutual information after an unstable trial run, and removing the support vector machine (Osman); adding the generated scripts to the project, editing their output and checking the counts against the raw data (Halil); standardising the domain names of the data dictionary and marking definitions not confirmed by an official source (Sude). The report text was revised after every number was rechecked, and the sections were merged and edited in Word by the team.

**6. How the team verified correctness.**
- Ruff and 326 unit, integration and validation tests run automatically on every push (GitHub Actions).
- The decision rules (ADR-003, ADR-004) were committed before the experiments they govern. Every official run is recorded in `experiments/registry.csv` with the code commit and the SHA256 checksums of the data, folds and configuration; a run is refused if the code has uncommitted changes.
- The classification metrics were recomputed from the out-of-fold predictions with independent code: 3 experiments × 840 values, 0 mismatches (`docs/validation/`). The clustering verdicts and Jaccard values were recomputed with separate code and gave the same results.
- The numbers in the analysis sections were compared with the result files; in the final Word report, 1,762 numbers were matched against the checked section drafts. The data counts were checked against the raw file, and `Data.xlsx` was compared cell by cell with the data produced by the code.
- The bibliographic entries give the DOI or URL of the original sources.
