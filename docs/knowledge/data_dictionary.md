# EduFlow Data Dictionary

Generated from the Gold layer and the early-warning feature contract.
All tables are derived from OULAD (CC BY 4.0).

## student_academic_profile

Rows: 32,593

| Column | Type |
|---|---|
| `enrollment_id` | str |
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `gender` | string |
| `region` | string |
| `highest_education` | string |
| `imd_band` | string |
| `age_band` | string |
| `disability` | string |
| `num_of_prev_attempts` | int16 |
| `studied_credits` | int32 |
| `date_registration` | Int64 |
| `date_unregistration` | Int64 |
| `module_presentation_length` | int64 |
| `historical_final_result` | string |
| `historical_outcome_note` | str |
| `assessments_submitted` | int64 |
| `mean_score` | float64 |
| `median_score` | float64 |
| `std_score` | float64 |
| `weighted_score` | float64 |
| `pass_rate` | float64 |
| `failed_assessments` | int64 |
| `late_submissions` | int64 |
| `early_assessments_submitted` | int64 |
| `early_mean_score` | float64 |
| `early_weighted_score` | float64 |
| `total_clicks` | float64 |
| `active_days` | float64 |
| `clicks_first_30` | float64 |
| `clicks_first_60` | float64 |
| `active_days_first_60` | float64 |
| `has_vle_activity` | bool |
| `weeks_active` | float64 |
| `distinct_activity_types` | float64 |
| `weekly_click_slope` | float64 |
| `early_engagement_percentile` | float64 |
| `rule_risk_score` | float64 |
| `rule_risk_band` | str |
| `success_score` | float64 |
| `success_band` | str |
| `risk_reasons` | str |
| `registration_lead_days` | Int64 |

## student_performance

Rows: 32,593

| Column | Type |
|---|---|
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `assessments_submitted` | int64 |
| `mean_score` | float64 |
| `median_score` | float64 |
| `std_score` | float64 |
| `min_score` | float64 |
| `max_score` | float64 |
| `failed_assessments` | int64 |
| `late_submissions` | int64 |
| `mean_late_days` | Float64 |
| `weighted_score` | float64 |
| `pass_rate` | float64 |
| `early_assessments_submitted` | int64 |
| `early_mean_score` | float64 |
| `early_failed` | int64 |
| `early_weighted_score` | float64 |

## assessment_performance

Rows: 206

| Column | Type |
|---|---|
| `id_assessment` | int64 |
| `code_module` | string |
| `code_presentation` | string |
| `assessment_type` | string |
| `date` | Int64 |
| `weight` | float64 |
| `submissions` | float64 |
| `mean_score` | float64 |
| `median_score` | float64 |
| `pass_rate` | float64 |
| `late_count` | Int64 |
| `missing_scores` | float64 |

## engagement_metrics

Rows: 32,593

| Column | Type |
|---|---|
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `total_clicks` | float64 |
| `active_days` | float64 |
| `clicks_per_active_day` | float64 |
| `distinct_sites` | float64 |
| `distinct_activity_types` | float64 |
| `activity_entropy` | float64 |
| `first_activity_day` | float64 |
| `last_activity_day` | float64 |
| `weeks_active` | float64 |
| `weekly_click_slope` | float64 |
| `clicks_first_30` | float64 |
| `active_days_first_30` | float64 |
| `clicks_first_60` | float64 |
| `active_days_first_60` | float64 |
| `clicks_last_14_in_window` | float64 |
| `has_vle_activity` | bool |

## dropout_indicators

Rows: 32,593

| Column | Type |
|---|---|
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `historical_withdrawn` | int64 |
| `historical_final_result` | string |
| `historical_outcome_note` | str |
| `date_unregistration` | Int64 |
| `early_engagement_percentile` | float64 |
| `clicks_first_60` | float64 |
| `active_days_first_60` | float64 |
| `early_assessments_submitted` | int64 |
| `early_mean_score` | float64 |
| `rule_risk_score` | float64 |
| `rule_risk_band` | str |
| `risk_reasons` | str |
| `unregistered_historically` | bool |
| `early_engagement_decile` | int64 |

## academic_risk

Rows: 32,593

| Column | Type |
|---|---|
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `enrollment_id` | str |
| `rule_risk_score` | float64 |
| `rule_risk_band` | str |
| `risk_reasons` | str |
| `success_score` | float64 |
| `success_band` | str |

## course_performance

Rows: 22

| Column | Type |
|---|---|
| `code_module` | str |
| `code_presentation` | str |
| `enrolled_students` | int64 |
| `enrollments` | int64 |
| `mean_weighted_score` | float64 |
| `mean_early_clicks` | float64 |
| `mean_active_days` | float64 |
| `high_risk_count` | int64 |
| `avg_success_score` | float64 |
| `withdrawal_rate` | double[pyarrow] |
| `pass_rate` | float64 |
| `distinction_rate` | double[pyarrow] |
| `fail_rate` | double[pyarrow] |
| `presentations` | int64 |
| `module_withdrawal_rate` | double[pyarrow] |

## student_success

Rows: 32,593

| Column | Type |
|---|---|
| `code_module` | object |
| `code_presentation` | object |
| `id_student` | int64 |
| `success_score` | float64 |
| `success_band` | str |
| `rule_risk_score` | float64 |
| `rule_risk_band` | str |
| `weighted_score` | float64 |
| `early_engagement_percentile` | float64 |
| `assessments_submitted` | int64 |
| `historical_final_result` | string |

## Early-warning feature contract

Prediction cutoff: day 60

Target: withdrawn (1 = OULAD final_result Withdrawn)

| Feature |
|---|
| `module_presentation_length_x` |
| `studied_credits` |
| `num_of_prev_attempts` |
| `registration_lead_days` |
| `module_presentation_length_y` |
| `early_clicks_total` |
| `early_active_days` |
| `early_distinct_sites` |
| `early_distinct_activity_types` |
| `early_weeks_active` |
| `first_activity_day` |
| `last_activity_day` |
| `early_clicks_per_active_day` |
| `days_since_last_activity` |
| `inactivity_flag` |
| `early_clicks_first_14` |
| `early_clicks_first_30` |
| `early_clicks_last_30` |
| `early_weekly_click_slope` |
| `share_forumng` |
| `share_homepage` |
| `share_oucontent` |
| `share_ouwiki` |
| `share_quiz` |
| `share_resource` |
| `share_subpage` |
| `share_url` |
| `activity_type_entropy` |
| `clicks_trend_ratio` |
| `early_assessments_submitted` |
| `early_mean_score` |
| `early_min_score` |
| `early_std_score` |
| `early_failed_assessments` |
| `early_late_submissions` |
| `early_mean_days_before_due` |
| `early_weighted_score` |
| `first_score` |
| `last_score` |
| `assessments_due_by_cutoff` |
| `submission_ratio` |
| `score_trend` |

Excluded protected attributes (fairness evaluation only): gender, disability, imd_band, age_band, region
