# Frequently Asked Questions

**Is OULAD live data from The Open University?**
No. OULAD is an anonymized, historical research dataset released under CC BY
4.0. EduFlow AI is not connected to any university system, and The Open
University does not endorse it.

**How many students are in the dataset?**
32,593 enrollments belonging to 28,785 unique pseudonymous students, across 22
module presentations and seven modules.

**What does the risk probability mean?**
It is the model's estimated probability that a student enrollment will end in
withdrawal, using only information available by day 60. It is calibrated where
calibration improves the Brier score, and it always carries a model version and
SHAP factors. It is decision support, not a verdict.

**Does the LLM compute the risk score?**
Never. The Dropout Risk Agent calls the trained ML prediction service. The LLM,
when an OpenAI key is configured, only helps with narrative or draft text.

**Can the platform email a student automatically?**
No. The Academic Advisor prepares a draft, and an advisor or administrator must
approve it in the Student Success case review. Nothing is sent automatically.

**Why day 60?**
It is roughly a quarter into a ~240-day presentation: late enough to include
first assessments, early enough for an intervention to matter.

**How is the model validated?**
5-fold GroupKFold by student on 2013J + 2014B, plus a temporal holdout on
2014J. Metrics include ROC-AUC, PR-AUC, precision, recall, F1, Brier score and
subgroup breakdowns.

**Which technologies power the platform?**
FastAPI, LangGraph, PostgreSQL with pgvector, Redis, scikit-learn, XGBoost,
SHAP, MLflow, Next.js, React, TypeScript, Tailwind CSS and Recharts.

**Where is the dataset license?**
See DATA_LICENSE.md. OULAD is CC BY 4.0; the EduFlow source code is MIT.
