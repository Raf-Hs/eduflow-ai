"""EduFlow AI data engineering package (Bronze -> Silver -> Gold)."""

from pipelines.paths import (  # noqa: F401
    BRONZE_DIR,
    GOLD_DIR,
    RAW_DIR,
    SILVER_DIR,
    ensure_data_dirs,
)
