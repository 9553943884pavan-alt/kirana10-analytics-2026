# Competition Rules, Rubric & Timeline

## 1. Eligibility & Conduct
- Team size: 1 to 4 members (one team per person, one account per person).
- Tools: Any tool, language, or library is allowed, including AI assistants.
- Explainability: Shortlisted teams can be asked to walk through their code.
- Anti-plagiarism: Do not share answers, code, or dataset with other teams or online before results are announced.
- Data scope: Use only the provided dataset (`data/raw/`). Assumptions are permitted if explicitly stated.
- No late submissions. Jury decisions are final.

## 2. Submission Package (Due Wed 30 Dec 2026, 11:59 PM IST)
1. **Single PDF** named `<TeamName>_Round1.pdf`:
   - **Page 1:** Answer Sheet (exact table format from PDF page 10 with Team name, Team code, Code link, and A1–A10 answers).
   - **Pages 2–13 (up to 12 pages):** Board Report answering CEO Ananya Rao's 6 questions.
   - **Optional Appendix:** Does not count toward the 12-page limit.
2. **Reproducible Code Link:** Public GitHub repo, Kaggle, or Colab notebook reproducing all Part A answers from raw files. *(Mandatory for shortlisting.)*
3. **Optional Interactive Dashboard Link:** Earns up to +5 bonus marks.

## 3. Scoring Rubric (100 Marks + 5 Bonus)
- **Part A — Answer Sheet (40 marks):** 10 questions × 4 marks.
  - Numeric tolerance: **±0.5%** of hidden answer key.
  - Percentage tolerance: **±0.2 percentage points**.
  - Partial marks for multi-part answers; A7 marked on overlap with true group.
- **Part B — Board Report (60 marks):**
  - Diagnosis: **20 marks** (found real causes including unmentioned ones; separated data issues from business issues).
  - Quantification: **15 marks** (margin bridge adds up; ₹ values not adjectives; correct IST, duplicates, units, test data).
  - Recommendations: **15 marks** (specific, prioritized, sized in ₹, measurable, Monday-actionable).
  - Communication: **10 marks** (clear story, honest charts without truncated axes/3D pies, 10-minute executive read).
- **Bonus (up to 5 marks):** Working interactive dashboard linked in submission.

## 4. Local Project Workflow Overrides (User-Specified)
- Dataset is small (~55 MB CSVs): use **reusable local Python scripts** under `src/kirana10/` and `scripts/` (no Colab notebooks).
- Do not use Google Drive, Google Docs, or Google Sheets; keep all tracking, research, and documentation as **Markdown (`.md`) files under `docs/`** and project root.
