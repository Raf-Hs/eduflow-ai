# OULAD Dataset Overview

EduFlow AI is built on the **Open University Learning Analytics Dataset
(OULAD)**, created by The Open University (Milton Keynes, UK) and released
under the **Creative Commons Attribution 4.0 International license
(CC BY 4.0)**.

- Official dataset page: https://analyse.kmi.open.ac.uk/open_dataset
- UCI ML Repository: https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset
- Original paper: Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University
  Learning Analytics dataset. *Scientific Data*, 4, 170171.
  https://doi.org/10.1038/sdata.2017.171

The dataset is anonymized and historical. It is **not** a live institutional
information system, and The Open University does not endorse EduFlow AI.

## Tables

| Table | Rows | Grain | Description |
|---|---|---|---|
| courses | 22 | module + presentation | Module presentation length in days |
| studentInfo | 32,593 | student × module × presentation | Demographics, prior attempts, credits, final outcome |
| studentRegistration | 32,593 | student × module × presentation | Registration and unregistration dates (days relative to start) |
| assessments | 206 | assessment | Assessment type, due date, weight |
| studentAssessment | 173,912 | student × assessment | Submission date, score (0–100), banked flag |
| studentVle | 10,655,280 | student × site × date | Click counts on VLE resources |
| vle | 6,364 | VLE site | Resource metadata and activity type |

Presentations cover `2013J`, `2014B` and `2014J`. There are seven modules
(AAA–GGG) and 22 module presentations.

## Key caveats

- `final_result` is the recorded outcome: Pass, Fail, Withdrawn or Distinction.
  It is used for retrospective analytics and as the ML training target, never
  as a contemporaneous feature.
- `imd_band` and some other fields contain missing values (`?` in the raw CSV).
  The pipeline preserves them as nulls.
- Scores can be missing in `studentAssessment`. The pipeline never imputes
  them silently.
- `id_student` values are pseudonymous identifiers. No re-identification is
  attempted or supported.
