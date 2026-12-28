"""Classes from the independent audit of 28 December 2026 (audits/audit_2026-12-28.md, Section 4).
Generated from that report's tables once; the report is the source. id -> (class, evidence)."""

AUDIT_2026_12_28 = {
    "N1": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N2": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N3": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N4": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N5": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N6": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "N7": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "API-01": (
        "PASS",
        "ACs: 1 real; e.g. the_specification_is_generated_and_lists_every_endpoint_un",
    ),
    "API-02": (
        "PASS",
        "ACs: 1 real; e.g. every_error_has_code_message_and_request_id_and_unversione",
    ),
    "API-03": (
        "PASS",
        "ACs: 1 real; e.g. every_error_has_code_message_and_request_id_and_unversione",
    ),
    "API-04": (
        "PASS",
        "ACs: 1 real; e.g. each_prediction_endpoint_returns_the_envelope_and_the_as_o",
    ),
    "API-05": (
        "PASS",
        "ACs: 1 real; e.g. history_has_the_realised_outcome_or_pending_and_is_paginat",
    ),
    "API-06": ("PASS", "ACs: 1 real; e.g. every_path_but_health_refuses_a_request_without_a_token"),
    "API-07": ("PASS", "ACs: 1 real; e.g. over_the_limit_a_request_gets_429_with_retry_after"),
    "EP-01": (
        "PASS",
        "ACs: 1 real; e.g. the_latest_prediction_has_the_envelope_and_a_separate_labe",
    ),
    "EP-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ep_02_ac1_get_v1_predictions_ticker_sector_peer_list (placeholder: not built)",
    ),
    "EP-03": (
        "PASS",
        "ACs: 1 real; e.g. a_complete_explanation_shows_verified_claims_with_the_stor",
    ),
    "EP-04": (
        "PASS",
        "ACs: 1 real; e.g. a_request_makes_one_pending_row_queues_it_and_answers_fast",
    ),
    "EP-05": (
        "PASS",
        "ACs: 1 real; e.g. a_job_has_a_status_and_an_unknown_job_is_404_in_the_error_",
    ),
    "EP-06": (
        "PASS",
        "ACs: 1 real; e.g. history_has_the_realised_outcome_or_pending_and_is_paginat",
    ),
    "EP-07": ("PASS", "ACs: 1 real; e.g. a_model_with_no_stored_report_is_404"),
    "EP-08": (
        "PASS",
        "ACs: 1 real; e.g. health_lists_the_latest_transcript_date_per_ticker_and_the",
    ),
    "EP-09": ("PASS", "ACs: 1 real; e.g. metrics_count_by_route_template_and_never_name_a_ticker"),
    "EP-10": ("PASS", "ACs: 1 real; e.g. the_universe_lists_the_tickers_held_today_with_names"),
    "ER-01": ("PASS", "ACs: 2 real; e.g. er_01_no_transcript"),
    "ER-02": ("PASS", "ACs: 2 real; e.g. er_02_ticker_not_in_universe"),
    "ER-03": ("PASS", "ACs: 2 real; e.g. er_03_a_bad_ticker_is_refused_before_any_call"),
    "ER-04": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. er_04_a_failed_refresh_is_noted_beside_the_stored_result",
    ),
    "ER-05": ("PASS", "ACs: 2 real; e.g. er_05_rate_limit_message_and_retry_after"),
    "ER-06": ("PASS", "ACs: 2 real; e.g. every_warning_in_the_envelope_is_shown_none_collapsed"),
    "ER-07": ("PASS", "ACs: 2 real; e.g. every_warning_in_the_envelope_is_shown_none_collapsed"),
    "ER-08": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. er_08_ac1_user_sees_insufficient_peers_in_the_sector (placeholder: not built)",
    ),
    "ER-09": ("PASS", "ACs: 2 real; e.g. every_warning_in_the_envelope_is_shown_none_collapsed"),
    "ER-10": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. the_history_table_shows_date_class_confidence_outcome_and_",
    ),
    "ER-11": ("PASS", "ACs: 2 real; e.g. a_partially_verified_explanation_says_so_at_the_top"),
    "ER-12": (
        "PASS",
        "ACs: 2 real; e.g. a_failed_job_shows_the_stated_message_and_reason_and_keeps",
    ),
    "ER-13": (
        "PASS",
        "ACs: 2 real; e.g. er_13_artefact_fault_is_the_one_503_message_with_no_detail",
    ),
    "ER-14": (
        "PASS",
        "ACs: 2 real; e.g. er_14_every_other_failure_is_the_same_message_and_shows_no",
    ),
    "EX-01": ("PASS", "ACs: 1 real; e.g. each_kind_of_wrong_claim_is_caught_by_its_check"),
    "EX-02": (
        "PASS",
        "ACs: 1 real; e.g. some_failed_claims_are_removed_logged_and_the_rest_marked_",
    ),
    "EX-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ex_03_ac1_rank_agreement_test_on_the_evaluation_sample (no test runs; needs person or measurement)",
    ),
    "EX-04": (
        "PASS",
        "ACs: 1 real; e.g. with_no_matching_sentence_the_no_evidence_message_is_retur",
    ),
    "EX-05": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. ex_05_ac1_agreement_statistic_exists_for_the_sample (no test runs; needs person or measurement)",
    ),
    "FR-01": (
        "PARTIAL",
        "AC3 test asserts the error text only, not that no class is shown; AC1 is split over two tests with seeded values (carried from 24 Dec)",
    ),
    "FR-02": (
        "PASS",
        "ACs: 2 real; e.g. events_carry_three_dates_and_a_route_and_a_late_transcript",
    ),
    "FR-03": (
        "PASS",
        "ACs: 2 real; e.g. fr_03_ac1_a_training_row_dated_after_2021_fails_and_is_nam",
    ),
    "FR-04": (
        "PASS",
        "ACs: 2 real; e.g. three_features_largest_first_and_the_evidence_base_of_the_",
    ),
    "FR-05": ("PASS", "ACs: 2 real; e.g. the_displayed_excerpt_is_the_stored_text_byte_for_byte"),
    "FR-06": (
        "PARTIAL",
        "ACs: 2 real, 1 NOT IMPLEMENTED; e.g. the_t1_result_has_its_own_labelled_table_with_the_same_row",
    ),
    "FR-07": (
        "PARTIAL",
        "AC1 now maps only to a test of the warning; retry, dead-letter, run record, no partial event and /health parts have no test (ER-04-AC2 is NOT IMPLEMENTED)",
    ),
    "FR-08": (
        "PASS",
        "ACs: 1 real; e.g. scr_02_the_card_shows_class_probabilities_confidence_evide",
    ),
    "FR-09": (
        "PASS",
        "ACs: 2 real; e.g. history_has_the_realised_outcome_or_pending_and_is_paginat",
    ),
    "FR-10": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. fr_10_ac1_given_the_evaluation_page_then_a_calibration (placeholder: not built)",
    ),
    "FR-11": (
        "PASS",
        "ACs: 1 real; e.g. a_stored_prediction_names_a_registered_model_and_the_featu",
    ),
    "FR-12": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. fr_12_ac1_srs_01_to_srs_14_pass (placeholder: not built)",
    ),
    "FR-13": (
        "PASS",
        "ACs: 2 real; e.g. loading_is_idempotent_counts_empty_rows_and_keeps_the_earl",
    ),
    "FR-14": (
        "PASS",
        "ACs: 2 real; e.g. a_new_estimate_from_the_capture_adds_a_row_and_leaves_the_",
    ),
    "FR-15": (
        "PASS",
        "ACs: 2 real; e.g. sections_are_stored_apart_and_a_call_without_a_boundary_ha",
    ),
    "FR-16": (
        "PASS",
        "ACs: 2 real; e.g. scoring_twice_writes_nothing_and_scores_no_sentence_again",
    ),
    "FR-17": ("PASS", "ACs: 2 real; e.g. the_uncertainty_score_is_hedge_words_over_words"),
    "FR-18": (
        "PASS",
        "ACs: 3 real; e.g. the_surprise_is_the_distance_from_the_four_earlier_calls_i",
    ),
    "FR-19": (
        "PASS",
        "ACs: 3 real; e.g. a_request_makes_one_pending_row_queues_it_and_answers_fast",
    ),
    "FR-20": (
        "PASS",
        "ACs: 2 real; e.g. no_transcript_unknown_ticker_and_bad_format_have_their_mes",
    ),
    "FR-21": (
        "PASS",
        "ACs: 1 real; e.g. three_features_largest_first_and_the_evidence_base_of_the_",
    ),
    "FR-22": (
        "PASS",
        "ACs: 2 real; e.g. a_t0_input_dated_on_or_after_the_cutoff_is_refused_and_a_t",
    ),
    "FR-23": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. fr_23_ac1_given_the_evaluation_page_then_the_thresholds (placeholder: not built)",
    ),
    "FR-24": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. every_feature_of_the_fr_24_table_is_registered_with_a_sour",
    ),
    "FR-25": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. fr_25_ac1_given_the_evaluation_report_then_it_contains (no test runs; needs person or measurement)",
    ),
    "FR-26": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. fr_26_ac1_given_the_evaluation_page_then_it_shows (no test runs; needs person or measurement)",
    ),
    "FR-27": (
        "UNVERIFIED",
        "ACs: 4 NEEDS MEASUREMENT; e.g. fr_27_ac1_given_the_benchmark_then_the_tabular_only (no test runs; needs person or measurement)",
    ),
    "FR-28": (
        "PASS",
        "ACs: 2 real; e.g. the_notice_is_shown_on_a_first_visit_and_can_be_reopened_f",
    ),
    "FR-29": (
        "PASS",
        "ACs: 2 real; e.g. the_t1_result_has_its_own_labelled_table_with_the_same_row",
    ),
    "ML-01": (
        "PASS",
        "ACs: 1 real; e.g. two_runs_give_the_same_model_and_the_run_records_what_made",
    ),
    "ML-02": (
        "PASS",
        "ACs: 1 real; e.g. the_test_years_are_read_once_and_the_log_shows_that_one_re",
    ),
    "ML-03": ("PASS", "ACs: 1 real; e.g. an_altered_artefact_fails_to_load_with_a_checksum_error"),
    "ML-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ml_04_ac1_explainer_and_model_share_the_artefact_identifie (placeholder: not built)",
    ),
    "ML-05": (
        "PASS",
        "ACs: 1 real; e.g. registration_fails_without_the_stored_report_and_then_succ",
    ),
    "ML-06": (
        "PASS",
        "ACs: 1 real; e.g. promotion_needs_the_report_the_test_read_and_a_signoff_by_",
    ),
    "MR-01": (
        "PASS",
        "ACs: 1 real; e.g. every_registered_version_has_an_inventory_entry_and_a_mode",
    ),
    "MR-02": (
        "PASS",
        "ACs: 1 real; e.g. every_registered_version_has_an_inventory_entry_and_a_mode",
    ),
    "MR-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. mr_04_ac1_rolling_outcome_table_exists (placeholder: not built)",
    ),
    "MR-05": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. mr_05_ac1_drift_report_runs_on_the_schedule (placeholder: not built)",
    ),
    "MR-06": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. mr_06_ac1_rank_change_flag_fires_on_a_planted (placeholder: not built)",
    ),
    "NFR-01": (
        "FAIL",
        "[reads a stored record or file] newest full-data load record (load-test-spread-limited-full.json) has p95 752.2 ms against 500 ms; the passing test hard-codes six older synthetic-data reports and omits it",
    ),
    "NFR-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. nfr_02_ac1_under_10_s_or_returned_as_pending (no test runs; needs person or measurement)",
    ),
    "NFR-03": (
        "PASS",
        "ACs: 1 real; e.g. the_schedule_file_lists_the_four_daily_jobs_with_the_appro",
    ),
    "NFR-04": ("PASS", "ACs: 1 real; e.g. all_ok_returns_200"),
    "NFR-07": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. nfr_07_ac1_automated_check_passes (placeholder: not built)",
    ),
    "NFR-08": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. nfr_08_ac1_no_horizontal_scrolling_on_prediction_card (no test runs; needs person or measurement)",
    ),
    "NFR-09": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. nfr_09_ac1_completes_within_24_hours (no test runs; needs person or measurement)",
    ),
    "NFR-11": (
        "PASS",
        "ACs: 1 real; e.g. nfr_11_ac1_every_request_is_logged_with_id_latency_and_sta",
    ),
    "NFR-12": ("PASS", "ACs: 1 real; e.g. metrics_count_by_route_template_and_never_name_a_ticker"),
    "NFR-13": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. nfr_13_ac1_five_minutes (no test runs; needs person or measurement)",
    ),
    "NG1": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "NG2": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "NG3": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "NG4": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "NG5": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-1": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-2": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-3": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-4": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-5": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PG-6": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "PL-01": ("PASS", "ACs: 1 real; e.g. each_run_produces_a_queryable_row"),
    "PL-02": (
        "PASS",
        "ACs: 1 real; e.g. an_injected_failure_gives_three_retries_and_one_dead_lette",
    ),
    "PL-03": (
        "PASS",
        "ACs: 1 real; e.g. health_lists_the_latest_transcript_date_per_ticker_and_the",
    ),
    "PL-04": (
        "PASS",
        "ACs: 1 real; e.g. short_history_is_rejected_with_its_reason_and_a_failed_bui",
    ),
    "PL-05": (
        "PASS",
        "ACs: 1 real; e.g. pl_05_ac1_migration_history_matches_the_deployed_schema_on",
    ),
    "PL-06": ("PASS", "ACs: 1 real; e.g. the_raw_text_hash_is_identical_before_and_after_cleaning"),
    "SCR-01": ("PASS", "ACs: 1 real; e.g. er_03_a_bad_ticker_is_refused_before_any_call"),
    "SCR-02": (
        "PASS",
        "ACs: 1 real; e.g. scr_02_the_card_shows_class_probabilities_confidence_evide",
    ),
    "SCR-03": (
        "PASS",
        "ACs: 1 real; e.g. scr_03_horizontal_bars_by_direction_and_the_same_numbers_a",
    ),
    "SCR-04": (
        "PASS",
        "ACs: 1 real; e.g. each_claim_shows_its_label_reason_cited_sentence_date_and_",
    ),
    "SCR-05": (
        "PASS",
        "ACs: 1 real; e.g. a_history_failure_is_the_one_message_and_an_empty_history_",
    ),
    "SCR-06": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. scr_06_ac1_baseline_comparison_table_with_confidence_inter (placeholder: not built)",
    ),
    "SCR-07": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. scr_07_ac1_peer_list_and_statistics_srs_12 (placeholder: not built)",
    ),
    "SM-01": (
        "UNVERIFIED",
        "ACs: 3 NEEDS MEASUREMENT; e.g. sm_01_ac1_f1_and_auc_difference_reported_with_95 (no test runs; needs person or measurement)",
    ),
    "SM-02": (
        "UNVERIFIED",
        "ACs: 4 NEEDS MEASUREMENT; e.g. sm_02_ac1_reported_beside_the_sae_fire_xgboost_baseline (no test runs; needs person or measurement)",
    ),
    "SM-03": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. sm_03_ac1_reported_no_target_until_baseline_known (no test runs; needs person or measurement)",
    ),
    "SM-04": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. sm_04_ac1_at_least_90_of_predictions_have_a (no test runs; needs person or measurement)",
    ),
    "SM-05": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. sm_05_ac1_100_verified_or_flagged (no test runs; needs person or measurement)",
    ),
    "SM-06": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. sm_06_ac1_reported_on_held_out_sample (no test runs; needs person or measurement)",
    ),
    "SM-07": (
        "UNVERIFIED",
        "ACs: 2 NEEDS MEASUREMENT; e.g. sm_07_ac1_reported_per_explanation (no test runs; needs person or measurement)",
    ),
    "SM-08": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. sm_08_ac1_all_complete_j1_without_help (no test runs; needs person or measurement)",
    ),
    "SRS-01": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_01_ac1_data_vl_11_a_company_reclassified_in (placeholder: not built)",
    ),
    "SRS-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_02_ac1_a_test_date_in_2015_resolves_to (placeholder: not built)",
    ),
    "SRS-03": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. srs_03_ac1_unit_test_on_a_fixed_date_with (placeholder: not built)",
    ),
    "SRS-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_04_ac1_test_a_peer_announcing_on_d_is (placeholder: not built)",
    ),
    "SRS-05": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_05_ac1_test_a_peer_event_with_5_prior (placeholder: not built)",
    ),
    "SRS-06": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_06_ac1_fixture_with_four_eligible_peers_returns_insuff (placeholder: not built)",
    ),
    "SRS-07": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. srs_07_ac1_test_with_a_planted_extreme_peer_sue (placeholder: not built)",
    ),
    "SRS-08": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. srs_08_ac1_data_vl_03_peer_set_replay_matches (placeholder: not built)",
    ),
    "SRS-09": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. srs_09_ac1_feature_matrix_schema_test_no_column_is (placeholder: not built)",
    ),
    "SRS-10": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_10_ac1_recomputing_the_statistics_from_the_stored_peer (placeholder: not built)",
    ),
    "SRS-11": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_11_ac1_ui_test_covers_all_three_states (placeholder: not built)",
    ),
    "SRS-12": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. srs_12_ac1_the_view_lists_exactly_the_peers_stored (placeholder: not built)",
    ),
    "SRS-13": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. srs_13_ac1_coverage_table_exists_in_the_evaluation_report (no test runs; needs person or measurement)",
    ),
    "SRS-14": (
        "PASS",
        "ACs: 1 real; e.g. with_sector_scoring_switched_off_no_sector_column_exists_a",
    ),
    "ST-01": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "ST-02": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "ST-03": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "ST-04": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "ST-05": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "TR-01": (
        "PASS",
        "ACs: 1 real; e.g. a_stored_value_without_an_interval_is_shown_as_having_none",
    ),
    "TR-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. tr_02_ac1_the_evaluation_page_states_the_variant_count (placeholder: not built)",
    ),
    "TR-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. tr_04_ac1_per_year_table_exists_and_a_per (placeholder: not built)",
    ),
    "TR-05": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. tr_05_ac1_decile_calibration_plot_exists (placeholder: not built)",
    ),
    "TR-06": (
        "PASS",
        "ACs: 1 real; e.g. every_model_and_both_baselines_are_scored_on_the_same_even",
    ),
    "UI-01": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ui_01_ac1_typing_two_letters_shows_matching_tickers (placeholder: not built)",
    ),
    "UI-02": (
        "PASS",
        "ACs: 1 real; e.g. scr_03_horizontal_bars_by_direction_and_the_same_numbers_a",
    ),
    "UI-03": (
        "PASS",
        "ACs: 1 real; e.g. each_claim_shows_its_label_reason_cited_sentence_date_and_",
    ),
    "UI-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ui_04_ac1_view_lists_every_peer_used_in_the (placeholder: not built)",
    ),
    "UI-05": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ui_05_ac1_keyboard_only_walkthrough_completes_journey_j1 (no test runs; needs person or measurement)",
    ),
    "AE-01": (
        "PASS",
        "ACs: 2 real; e.g. every_event_with_an_announced_quarter_keeps_the_filing_of_",
    ),
    "AE-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ae_02_ac1_at_least_98_agreement_on_a_sample (no test runs; needs person or measurement)",
    ),
    "AE-03": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. every_row_has_a_filing_date_and_the_eps_basis_is_one_value",
    ),
    "AE-04": (
        "PASS",
        "ACs: 1 real; e.g. first_filed_value_survives_a_restatement_and_the_as_of_rea",
    ),
    "CE-01": (
        "PASS",
        "ACs: 1 real; e.g. a_planted_snapshot_captured_after_the_announcement_never_r",
    ),
    "CE-02": (
        "PASS",
        "ACs: 2 real; e.g. a_planted_snapshot_captured_after_the_announcement_never_r",
    ),
    "CE-03": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ce_03_ac1_basis_test_vl_07_passes (placeholder: not built)",
    ),
    "CE-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ce_04_ac1_exclusion_count_is_reported_per_year (placeholder: not built)",
    ),
    "CE-05": (
        "PASS",
        "ACs: 2 real; e.g. the_event_table_refuses_missing_dates_unmarked_and_a_made_",
    ),
    "CE-06": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. ce_06_ac1_test_a_planted_forecast_dated_d_or (placeholder: not built)",
    ),
    "DV-01": (
        "PASS",
        "ACs: 1 real; e.g. failing_rows_are_quarantined_once_and_kept_and_extreme_lab",
    ),
    "DV-02": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. the_three_date_fields_have_no_nulls_in_usable_events_and_g",
    ),
    "DV-03": (
        "PASS",
        "ACs: 1 real; e.g. an_event_is_unique_on_company_quarter_and_announcement_dat",
    ),
    "DV-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. dv_04_ac1_flagged_rows_have_a_reviewer_note_before (no test runs; needs person or measurement)",
    ),
    "DV-05": (
        "PASS",
        "ACs: 1 real; e.g. date_order_errors_are_listed_and_calls_before_the_filing_a",
    ),
    "DV-06": (
        "PASS",
        "ACs: 1 real; e.g. fiscal_periods_map_to_calendar_quarters_for_five_non_calen",
    ),
    "DV-07": ("PASS", "ACs: 1 real; e.g. a_timestamp_without_a_time_zone_is_refused"),
    "DV-08": (
        "PASS",
        "ACs: 1 real; e.g. building_events_twice_from_the_same_rows_gives_the_same_ta",
    ),
    "FD-01": (
        "PARTIAL",
        "ACs: 1 real, 1 NEEDS MEASUREMENT; e.g. every_row_has_a_filing_date_and_the_eps_basis_is_one_value",
    ),
    "FD-02": (
        "PASS",
        "ACs: 1 real; e.g. a_filing_dated_d_or_later_is_not_visible_to_a_prediction_a",
    ),
    "FD-03": (
        "PASS",
        "ACs: 1 real; e.g. first_filed_value_survives_a_restatement_and_the_as_of_rea",
    ),
    "FD-04": (
        "PASS",
        "ACs: 1 real; e.g. fiscal_periods_map_to_calendar_quarters_for_five_non_calen",
    ),
    "GATE-1": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "GATE-2": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "GATE-3": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "GATE-4": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "GATE-5": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "GS-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. gs_01_ac1_sign_off_exists_before_the_dataset_is (no test runs; needs person or measurement)",
    ),
    "GS-02": (
        "PASS",
        "ACs: 1 real; e.g. the_data_card_states_coverage_sources_gaps_and_that_it_is_",
    ),
    "IM-01": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. company_counts_recomputed_from_the_fixtures_are_within_fiv",
    ),
    "IM-02": (
        "PASS",
        "ACs: 2 real; e.g. removed_companies_cover_every_year_and_carry_a_date_and_a_",
    ),
    "IM-03": (
        "PASS",
        "ACs: 1 real; e.g. join_on_company_id_across_ten_renames_gives_one_continuous",
    ),
    "LB-01": ("PASS", "ACs: 1 real; e.g. sue_matches_a_hand_calculation_to_four_decimals"),
    "LB-02": (
        "PASS",
        "ACs: 2 real; e.g. too_little_history_or_zero_variance_gives_an_unavailable_l",
    ),
    "LB-03": (
        "PASS",
        "ACs: 2 real; e.g. a_quarter_not_reported_on_its_own_is_the_difference_of_cum",
    ),
    "LB-04": (
        "PASS",
        "ACs: 1 real; e.g. the_label_agrees_with_the_database_as_of_rule_and_ignores_",
    ),
    "LB-05": (
        "PASS",
        "ACs: 1 real; e.g. a_split_inside_the_window_gives_the_same_sue_as_the_unspli",
    ),
    "LB-06": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. the_frozen_record_of_the_real_data_exists_and_no_year_has_",
    ),
    "LB-07": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. lb_07_ac1_prospective_table_has_both_labels_per_event (placeholder: not built)",
    ),
    "LB-08": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. lb_08_ac1_report_exists_with_all_three_measures_and (no test runs; needs person or measurement)",
    ),
    "PX-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. px_01_ac1_20_sampled_announcement_day_closes_match_a (no test runs; needs person or measurement)",
    ),
    "PX-02": ("PASS", "ACs: 1 real; e.g. a_planted_future_price_never_reaches_the_momentum_window"),
    "PX-03": ("PASS", "ACs: 1 real; e.g. a_series_that_mixes_adjusted_and_raw_prices_fails"),
    "SEC-01": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. sec_01_ac1_test_vl_11_a_company_reclassified_in (placeholder: not built)",
    ),
    "SEC-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. sec_02_ac1_unit_test_on_a_fixed_date_with (placeholder: not built)",
    ),
    "SR-01": ("PASS", "ACs: 1 real; e.g. sr_01_ac1_register_has_one_row_per_dataset_each"),
    "SR-02": (
        "PASS",
        "ACs: 2 real; e.g. every_column_of_a_record_has_a_registry_entry_with_a_sourc",
    ),
    "SR-03": (
        "PASS",
        "ACs: 2 real; e.g. the_demo_bundle_manifest_lists_every_dataset_with_its_sour",
    ),
    "SR-04": (
        "PASS",
        "ACs: 1 real; e.g. the_hash_of_each_stored_raw_payload_matches_the_hash_recor",
    ),
    "SR-05": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. sr_05_ac1_written_answer_or_dated_refusal_on_file (no test runs; needs person or measurement)",
    ),
    "SR-06": (
        "FAIL",
        "ACs: 1 xfail; e.g. sr_06_ac1_register_lists_a_fallback_per_dataset_and (strict xfail, NOT SATISFIED)",
    ),
    "SR-07": ("PASS", "ACs: 2 real; e.g. a_request_log_line_is_written_for_each_source_call"),
    "SR-08": (
        "PASS",
        "ACs: 1 real; e.g. sr_08_ac1_snapshot_rows_without_capture_time_or_before_sta",
    ),
    "SR-09": ("PASS", "ACs: 1 real; e.g. sr_09_ac1_source_register_has_a_cost_column_and"),
    "SR-10": (
        "PARTIAL",
        "ACs: 1 NEEDS MEASUREMENT, 1 real; e.g. sr_10_ac1_job_log_shows_a_successful_daily_run",
    ),
    "SR-11": (
        "PASS",
        "ACs: 1 real; e.g. a_cited_sentence_over_the_display_limit_is_clipped_and_not",
    ),
    "TH-01": ("PASS", "ACs: 1 real; e.g. the_coverage_gate_reports_a_miss_and_keeps_the_threshold"),
    "TH-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. th_02_ac1_at_least_95 (placeholder: not built)",
    ),
    "TH-03": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. th_03_ac1_at_least_98_within_0_5 (placeholder: not built)",
    ),
    "TH-04": ("FAIL", "ACs: 1 NOT IMPLEMENTED; e.g. th_04_ac1_3 (placeholder: not built)"),
    "TH-05": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. company_counts_recomputed_from_the_fixtures_are_within_fiv",
    ),
    "TH-06": (
        "PASS",
        "ACs: 1 real; e.g. the_threshold_in_the_code_is_the_one_recorded_in_the_decis",
    ),
    "TH-07": (
        "PASS",
        "ACs: 1 real; e.g. class_shares_are_listed_by_year_with_every_year_under_ten_",
    ),
    "TH-08": ("FAIL", "ACs: 1 NOT IMPLEMENTED; e.g. th_08_ac1_at_most_2 (placeholder: not built)"),
    "TH-09": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. th_09_ac1_4_weeks_20_tickers_daily (placeholder: not built)",
    ),
    "TH-10": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. th_10_ac1_28_of_30_events_agree_within_1 (placeholder: not built)",
    ),
    "TH-11": ("PASS", "ACs: 1 real; e.g. sue_matches_a_hand_calculation_to_four_decimals"),
    "TH-12": (
        "PASS",
        "ACs: 1 real; e.g. the_derived_quarter_comparison_lists_every_difference_abov",
    ),
    "TH-13": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. th_13_ac1_reported_no_pass_mark (placeholder: not built)",
    ),
    "TH-14": ("PASS", "ACs: 1 real; e.g. th_14_ac1_zero"),
    "TH-15": (
        "PASS",
        "ACs: 1 real; e.g. the_three_date_fields_have_no_nulls_in_usable_events_and_g",
    ),
    "TX-01": (
        "PASS",
        "ACs: 2 real; e.g. a_transcript_row_needs_a_company_a_call_date_and_its_raw_t",
    ),
    "TX-02": (
        "PASS",
        "ACs: 1 real; e.g. a_call_before_the_release_is_noted_and_one_far_after_it_is",
    ),
    "TX-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. tx_03_ac1_on_a_hand_labelled_sample_of_50 (no test runs; needs person or measurement)",
    ),
    "TX-04": (
        "PASS",
        "ACs: 1 real; e.g. the_coverage_report_lists_every_missing_release_and_counts",
    ),
    "TX-05": (
        "PASS",
        "ACs: 2 real; e.g. loading_is_idempotent_counts_empty_rows_and_keeps_the_earl",
    ),
    "TX-06": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. tx_06_ac1_sample_of_20_transcripts_has_labels_on (no test runs; needs person or measurement)",
    ),
    "TX-07": (
        "PASS",
        "ACs: 1 real; e.g. the_coverage_report_lists_every_missing_release_and_counts",
    ),
    "VL-01": (
        "PASS",
        "ACs: 2 real; e.g. a_planted_snapshot_captured_after_the_announcement_never_r",
    ),
    "VL-02": (
        "PASS",
        "ACs: 2 real; e.g. records_rebuilt_without_anything_from_the_cutoff_on_match_",
    ),
    "VL-03": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. vl_03_ac1_recomputed_values_match_stored_values (placeholder: not built)",
    ),
    "VL-04": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. vl_04_ac1_counts_and_date_ranges_match_the_definitions (placeholder: not built)",
    ),
    "VL-05": (
        "PARTIAL",
        "ACs: 1 NEEDS MEASUREMENT, 1 real; e.g. vl_05_ac1_a_persistent_gap_above_a_threshold_set",
    ),
    "VL-06": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. the_frozen_record_of_the_real_data_exists_and_no_year_has_",
    ),
    "VL-07": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. vl_07_ac1_zero_mismatches_or_every_mismatch_is_corrected (no test runs; needs person or measurement)",
    ),
    "VL-08": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. vl_08_ac1_20_of_20_stored_eps_values_match (no test runs; needs person or measurement)",
    ),
    "VL-09": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. vl_09_ac1_error_rate_at_or_below_2 (no test runs; needs person or measurement)",
    ),
    "VL-10": (
        "UNVERIFIED",
        "ACs: 5 NEEDS MEASUREMENT; e.g. vl_10_ac1_results_are_recorded (no test runs; needs person or measurement)",
    ),
    "VL-11": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. vl_11_ac1_every_sampled_company_shows_the_sector_that (no test runs; needs person or measurement)",
    ),
    "VL-12": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON, 1 NEEDS MEASUREMENT; e.g. vl_12_ac1_at_least_28_of_30_estimates_agree (no test runs; needs person or measurement)",
    ),
    "AI-01": ("PASS", "ACs: 1 real; e.g. a_job_runs_once_and_every_field_of_the_run_is_stored"),
    "AI-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ai_02_ac1_regression_report_exists_for_each_change (no test runs; needs person or measurement)",
    ),
    "AI-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ai_03_ac1_results_table_shows_three_values_per_metric (no test runs; needs person or measurement)",
    ),
    "ASM-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. asm_01_ac1_traceability_matrix_do_03_has_no_requirement (no test runs; needs person or measurement)",
    ),
    "ASM-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. asm_02_ac1_claim_checklist_is_complete_before_submission (no test runs; needs person or measurement)",
    ),
    "ASM-03": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. asm_03_ac1_novelty_register_has_an_entry_for_each (no test runs; needs person or measurement)",
    ),
    "ASM-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. asm_04_ac1_summary_is_reviewed_at_ss_03 (no test runs; needs person or measurement)",
    ),
    "ASM-05": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. asm_05_ac1_change_entry_exists_ss_04 (no test runs; needs person or measurement)",
    ),
    "ASM-06": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. asm_06_ac1_methodology_section_and_results_tables_name_the (no test runs; needs person or measurement)",
    ),
    "C1": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C2": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C3": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C4": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C5": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C6": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C7": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C8": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C9": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C10": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C11": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C12": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C13": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C14": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C15": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C16": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C17": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C18": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C19": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "C20": ("UNVERIFIED", "no acceptance check; no test required by the matrix"),
    "DO-01": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_01_ac2_a_timed_start_from_a_clean_checkout_is_recorded_",
    ),
    "DO-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. do_02_ac1_adr_list_is_complete_before_week_6 (placeholder: not built)",
    ),
    "DO-03": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. do_03_ac1_no_requirement_without_evidence_at_submission (placeholder: not built)",
    ),
    "DO-04": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_succe",
    ),
    "DO-05": ("PASS", "ACs: 1 real; e.g. do_05_ac1_the_id_checker_reports_no_duplicate_definition"),
    "EQ-01": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. eq_01_ac1_merge_is_blocked_by_a_planted_failing (placeholder: not built)",
    ),
    "EQ-02": (
        "UNVERIFIED",
        "ACs: 1 none; e.g. a_planted_style_error_fails_the_command_the_lint_job_runs (no test runs; needs person or measurement)",
    ),
    "EQ-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. eq_03_ac1_branch_protection_is_on_in_the_repository (no test runs; needs person or measurement)",
    ),
    "EQ-04": (
        "PARTIAL",
        "ACs: 1 NOT IMPLEMENTED, 1 real; e.g. eq_04_ac1_build_succeeds_on_a_fresh_clone_in",
    ),
    "EQ-05": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. eq_05_ac1_100_concurrent_requests_all_succeed_with_p95_und",
    ),
    "EQ-06": (
        "UNVERIFIED",
        "ACs: 1 skipped here; e.g. a_killed_worker_a_restarted_database_and_an_unavailable_re (skipped in my run, needs the worker image or Docker; or needs person or measurement)",
    ),
    "EQ-07": ("PASS", "ACs: 1 real; e.g. eq_07_ac1_every_registered_task_has_a_run_twice_test"),
    "EQ-08": (
        "PASS",
        "ACs: 1 real; e.g. eq_08_ac1_a_vulnerability_scan_job_runs_on_every_pull_requ",
    ),
    "EQ-09": (
        "PARTIAL",
        "[reads a stored record or file] test only greps ci.yml for --fail-under=80; coverage was not measured by me or by any test",
    ),
    "ET-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. et_01_ac1_approval_reference_on_file (no test runs; needs person or measurement)",
    ),
    "ET-02": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. et_02_ac1_documents_on_file (no test runs; needs person or measurement)",
    ),
    "ET-03": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. et_03_ac1_register_is_complete_before_the_demo (placeholder: not built)",
    ),
    "ET-04": (
        "PASS",
        "ACs: 2 real; e.g. no_text_the_dashboard_or_the_api_can_show_uses_buy_sell_ho",
    ),
    "ET-05": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. et_05_ac1_written_confirmation_of_the_tier_and_declaration (no test runs; needs person or measurement)",
    ),
    "OR-01": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_04_ac1_the_restore_record_shows_every_table_with_matchi",
    ),
    "OR-02": (
        "PARTIAL",
        "ACs: 1 real, 1 NOT IMPLEMENTED; e.g. or_02_ac1_source_register_shows_zero_cost_for_every",
    ),
    "OR-03": (
        "PASS",
        "ACs: 1 real; e.g. the_api_role_cannot_write_any_table_of_the_evaluation_or_t",
    ),
    "PD-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_01_ac1_capacity_check_is_recorded_at_each_milestone (no test runs; needs person or measurement)",
    ),
    "PD-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_02_ac1_drop_order_is_dated_and_approved_at (no test runs; needs person or measurement)",
    ),
    "PD-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_03_ac1_milestone_checklist_signed_off (no test runs; needs person or measurement)",
    ),
    "PD-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_04_ac1_decision_log_entry_exists_for_each_slip (no test runs; needs person or measurement)",
    ),
    "PD-05": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_05_ac1_dated_review_entries (no test runs; needs person or measurement)",
    ),
    "PD-06": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. pd_06_ac1_dated_drop_order_list_approved_at_ss (no test runs; needs person or measurement)",
    ),
    "SC-01": (
        "PARTIAL",
        "[reads a stored record or file] ACs: 1 real, 1 NOT IMPLEMENTED; e.g. sc_01_ac1_adr_records_celery_with_redis_as_accepted",
    ),
    "SC-02": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. sc_02_ac1_adr_records_streamlit_as_accepted",
    ),
    "SC-03": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. sc_03_ac1_review_checklist_includes_the_five_items (no test runs; needs person or measurement)",
    ),
    "SC-04": (
        "PARTIAL",
        "ACs: 1 NOT IMPLEMENTED, 1 real; e.g. sc_04_ac1_reported_tables_state_their_data_source",
    ),
    "SC-05": (
        "PASS",
        "ACs: 1 real; e.g. no_rouge_or_bertscore_measure_or_threshold_exists_in_the_c",
    ),
    "SC-06": (
        "FAIL",
        "ACs: 1 xfail; e.g. sc_06_ac1_an_adr_records_plain_sql_retrieval_with_the_lice (strict xfail, NOT SATISFIED)",
    ),
    "SC-07": ("PASS", "ACs: 2 real; e.g. sc_07_ac1_an_adr_records_the_label_route"),
    "SP-01": ("PASS", "ACs: 1 real; e.g. sp_01_ac1_loader_test_with_a_pickle_file_fails"),
    "SP-02": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. sp_02_ac1_review_checklist_is_signed_off_before_release (no test runs; needs person or measurement)",
    ),
    "SP-03": ("PASS", "ACs: 1 real; e.g. every_one_of_the_twenty_planted_cases_is_stopped"),
    "SP-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. sp_04_ac1_register_entry_exists_for_each_provider (no test runs; needs person or measurement)",
    ),
    "SP-05": (
        "PARTIAL",
        "ACs: 1 real, 1 skipped here; e.g. sp_05_ac1_the_request_log_holds_only_the_allowed_fields",
    ),
    "SP-06": (
        "PARTIAL",
        "ACs: 1 real, 1 skipped here; e.g. sp_06_ac1_a_secret_scanner_runs_in_continuous_integration",
    ),
    "SS-01": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. ss_01_ac1_action_list_exists_for_each_meeting (no test runs; needs person or measurement)",
    ),
    "SS-02": (
        "UNVERIFIED",
        "ACs: 2 NEEDS PERSON; e.g. ss_02_ac1_each_item_is_closed_or_has_a (no test runs; needs person or measurement)",
    ),
    "SS-03": (
        "BLOCKED",
        "ACs: 1 BLOCKED; e.g. ss_03_ac1_sign_off_record_on_file (cannot run here)",
    ),
    "SS-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS PERSON; e.g. ss_04_ac1_change_log_is_complete (no test runs; needs person or measurement)",
    ),
    "FE-01": (
        "UNVERIFIED",
        "ACs: 2 skipped here; e.g. a_known_text_gives_the_known_number_of_sentences_every_tim (skipped in my run, needs the worker image or Docker; or needs person or measurement)",
    ),
    "FE-02": (
        "PASS",
        "ACs: 1 real; e.g. the_hedge_count_is_the_same_with_and_without_the_safe_harb",
    ),
    "FE-03": (
        "UNVERIFIED",
        "ACs: 1 skipped here; e.g. every_sentence_is_found_in_the_cleaned_text_by_exact_match (skipped in my run, needs the worker image or Docker; or needs person or measurement)",
    ),
    "FE-04": (
        "PASS",
        "ACs: 1 real; e.g. without_speaker_roles_there_is_no_delta_and_mean_sentiment",
    ),
    "FE-05": (
        "PASS",
        "ACs: 2 real; e.g. scoring_twice_writes_nothing_and_scores_no_sentence_again",
    ),
    "FE-06": (
        "PASS",
        "ACs: 2 real; e.g. batches_keep_each_score_with_its_sentence_and_read_the_lab",
    ),
    "FE-07": (
        "PASS",
        "ACs: 1 real; e.g. call_scores_are_the_plain_mean_of_the_sentences_that_count",
    ),
    "FE-08": ("PASS", "ACs: 2 real; e.g. the_trajectory_is_the_second_half_minus_the_first"),
    "FE-09": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. the_score_command_takes_up_where_it_stopped_and_records_sp",
    ),
    "FE-10": ("PASS", "ACs: 2 real; e.g. known_sentences_give_their_known_hedge_counts"),
    "FE-11": ("PASS", "ACs: 1 real; e.g. the_word_list_is_registered_pinned_and_never_committed"),
    "FE-12": ("PASS", "ACs: 1 real; e.g. a_known_sentence_gives_its_known_word_count"),
    "FE-13": (
        "UNVERIFIED",
        "ACs: 1 skipped here; e.g. the_real_parser_gives_the_known_negation_and_word_counts (skipped in my run, needs the worker image or Docker; or needs person or measurement)",
    ),
    "FE-14": ("PASS", "ACs: 1 real; e.g. four_flagged_of_twenty_sentences_give_a_fifth"),
    "FE-15": ("PASS", "ACs: 1 real; e.g. five_analyst_questions_are_counted_as_five"),
    "FE-16": (
        "PASS",
        "ACs: 1 real; e.g. question_and_answer_sentiment_and_hedge_rate_use_the_whole",
    ),
    "FE-17": ("PASS", "ACs: 2 real; e.g. the_delta_is_analyst_questions_minus_management_answers"),
    "FE-18": (
        "PASS",
        "ACs: 1 real; e.g. the_surprise_is_the_distance_from_the_four_earlier_calls_i",
    ),
    "FE-19": (
        "PASS",
        "ACs: 1 real; e.g. revenue_growth_is_against_the_same_quarter_a_year_earlier",
    ),
    "FE-20": (
        "PASS",
        "ACs: 1 real; e.g. a_company_without_gross_profit_has_no_gross_margin_not_a_z",
    ),
    "FE-21": ("PASS", "ACs: 2 real; e.g. rising_surprises_give_a_positive_slope"),
    "FE-22": ("PASS", "ACs: 2 real; e.g. momentum_is_the_total_return_over_63_sessions"),
    "FE-23": ("PASS", "ACs: 1 real; e.g. a_t0_record_holds_nothing_from_the_events_own_transcript"),
    "FE-24": (
        "PASS",
        "ACs: 2 real; e.g. predictions_have_three_probabilities_in_the_recorded_class",
    ),
    "FE-25": ("PASS", "ACs: 1 real; e.g. only_the_training_window_enters_the_freeze"),
    "FE-26": (
        "PASS",
        "ACs: 1 real; e.g. no_record_dated_on_or_after_the_cutoff_changes_any_column",
    ),
    "FE-27": (
        "PASS",
        "ACs: 1 real; e.g. every_column_of_a_record_has_a_registry_entry_with_a_sourc",
    ),
    "FE-28": ("PASS", "ACs: 2 real; e.g. changing_any_part_gives_a_new_version"),
    "FE-29": ("PASS", "ACs: 1 real; e.g. storing_twice_leaves_the_same_rows"),
    "FE-30": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. fe_30_ac1_the_feature_set_version_in_the_test (placeholder: not built)",
    ),
    "FE-31": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. the_class_shares_table_and_the_report_with_its_baseline_ex",
    ),
    "FE-32": (
        "PASS",
        "ACs: 2 real; e.g. the_notebook_runs_and_a_planted_2023_row_changes_nothing_i",
    ),
    "AG-01": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ag_01_ac1_trace_of_a_run_shows_the_order (placeholder: not built)",
    ),
    "AG-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ag_02_ac1_the_agent_s_role_fails_an_update (placeholder: not built)",
    ),
    "AG-03": (
        "PASS",
        "ACs: 2 real; e.g. tied_shap_values_give_the_same_three_every_time_broken_by_",
    ),
    "AG-04": ("PASS", "ACs: 2 real; e.g. every_registered_feature_has_an_evidence_entry"),
    "AG-05": (
        "PASS",
        "ACs: 2 real; e.g. every_query_is_a_fixed_template_and_the_check_catches_a_bu",
    ),
    "AG-06": ("PASS", "ACs: 1 real; e.g. each_text_rule_returns_the_expected_sentences_in_order"),
    "AG-07": (
        "PASS",
        "ACs: 2 real; e.g. a_call_dated_on_or_after_the_t0_cutoff_never_gives_a_sente",
    ),
    "AG-08": ("PASS", "ACs: 1 real; e.g. no_evidence_gives_the_message_and_makes_no_call"),
    "AG-09": ("PASS", "ACs: 2 real; e.g. the_prompt_file_has_a_version"),
    "AG-10": ("PASS", "ACs: 2 real; e.g. a_second_try_that_is_valid_is_accepted"),
    "AG-11": ("PASS", "ACs: 2 real; e.g. an_id_that_was_not_sent_is_rejected"),
    "AG-12": ("PASS", "ACs: 2 real; e.g. advice_targets_and_causes_are_caught_and_fail_the_output"),
    "AG-13": ("PASS", "ACs: 2 real; e.g. an_alias_or_unversioned_model_is_refused"),
    "AG-14": ("PASS", "ACs: 1 real; e.g. a_correct_claim_passes_every_check"),
    "AG-15": ("PASS", "ACs: 1 real; e.g. a_summary_with_a_number_that_matches_no_value_is_dropped"),
    "AG-16": (
        "PASS",
        "ACs: 1 real; e.g. html_links_and_images_in_model_text_come_out_as_plain_text",
    ),
    "AG-17": ("PASS", "ACs: 1 real; e.g. every_one_of_the_twenty_planted_cases_is_stopped"),
    "AG-18": ("PASS", "ACs: 2 real; e.g. the_request_holds_only_the_minimum_fields"),
    "AG-19": (
        "PASS",
        "ACs: 1 real; e.g. no_fixture_exceeds_the_recorded_excerpt_limit_and_every_fi",
    ),
    "AG-20": (
        "PASS",
        "ACs: 1 real; e.g. a_call_that_could_pass_the_cap_is_not_made_and_spend_is_re",
    ),
    "AG-21": ("PASS", "ACs: 1 real; e.g. a_job_that_is_not_pending_makes_no_second_provider_call"),
    "AG-22": ("PASS", "ACs: 1 real; e.g. a_429_is_retried_with_backoff_then_succeeds"),
    "AG-23": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. ag_23_ac1_prompt_version_in_the_evaluation_record_is (placeholder: not built)",
    ),
    "AG-24": (
        "BLOCKED",
        "ACs: 1 BLOCKED; e.g. ag_24_ac1_protocol_file_exists_and_is_dated_before (cannot run here)",
    ),
    "AG-25": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ag_25_ac1_results_table_has_all_three_values_per (no test runs; needs person or measurement)",
    ),
    "AG-26": ("PASS", "ACs: 1 real; e.g. a_job_runs_once_and_every_field_of_the_run_is_stored"),
    "DB-01": (
        "PASS",
        "ACs: 2 real; e.g. db_01_ac1_the_code_uses_no_database_other_than_postgresql",
    ),
    "DB-02": (
        "FAIL",
        "ACs: 1 xfail; e.g. db_02_ac1_each_role_is_tested_for_one_allowed (strict xfail, NOT SATISFIED)",
    ),
    "DB-03": ("PASS", "ACs: 2 real; e.g. db_03_ac1_a_load_fixture_with_more_clients_than"),
    "DB-04": (
        "PASS",
        "ACs: 1 real; e.g. join_on_company_id_across_ten_renames_gives_one_continuous",
    ),
    "DB-05": (
        "PASS",
        "ACs: 1 real; e.g. a_second_row_with_the_same_key_is_refused_by_the_database_",
    ),
    "DB-06": (
        "PASS",
        "ACs: 1 real; e.g. an_out_of_range_or_malformed_probability_is_refused_and_a_",
    ),
    "DB-07": ("PASS", "ACs: 1 real; e.g. db_07_ac1_schema_query_finds_no_timestamp_without_zone"),
    "DB-08": (
        "PASS",
        "ACs: 1 real; e.g. the_worker_role_cannot_update_or_delete_an_append_only_tab",
    ),
    "DB-09": ("PASS", "ACs: 2 real; e.g. a_planted_version_dated_d_or_later_is_not_returned"),
    "DB-10": ("PASS", "ACs: 2 real; e.g. an_overlapping_membership_insert_fails"),
    "DB-11": (
        "PASS",
        "ACs: 1 real; e.g. rebuilding_the_tables_from_the_stored_payload_gives_identi",
    ),
    "DB-12": ("PASS", "ACs: 1 real; e.g. a_record_needs_a_version_a_known_point_and_a_free_key"),
    "DB-13": (
        "PASS",
        "ACs: 2 real; e.g. short_history_is_rejected_with_its_reason_and_a_failed_bui",
    ),
    "DB-14": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. db_14_ac1_explain_output_for_each_named_query_is (placeholder: not built)",
    ),
    "DB-15": (
        "PASS",
        "ACs: 1 real; e.g. the_size_report_keeps_measured_and_estimated_figures_apart",
    ),
    "DB-16": (
        "PASS",
        "ACs: 1 real; e.g. db_16_ac1_the_test_configuration_refuses_to_start_against",
    ),
    "DB-17": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. db_17_ac1_section_11_matches_the_migrated_schema",
    ),
    "UX-01": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. the_dashboard_container_has_no_database_credentials_and_no",
    ),
    "UX-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ux_02_ac1_one_test_per_error_state_er_01 (placeholder: not built)",
    ),
    "UX-03": (
        "PASS",
        "ACs: 1 real; e.g. a_job_that_completes_after_six_seconds_shows_the_three_sta",
    ),
    "UX-04": ("PASS", "ACs: 1 real; e.g. a_partially_verified_explanation_says_so_at_the_top"),
    "UX-05": ("PASS", "ACs: 1 real; e.g. every_warning_in_the_envelope_is_shown_none_collapsed"),
    "UX-06": (
        "PASS",
        "ACs: 1 real; e.g. t0_and_t1_are_two_labelled_cards_and_the_t1_one_says_it_is",
    ),
    "UX-07": (
        "PASS",
        "ACs: 1 real; e.g. a_full_model_that_loses_to_the_baseline_is_stated_in_plain",
    ),
    "UX-08": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. usage_statistics_are_off_where_the_dashboard_runs",
    ),
    "UX-09": (
        "PASS",
        "ACs: 1 real; e.g. a_cited_sentence_over_the_display_limit_is_clipped_and_not",
    ),
    "UX-10": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. the_usability_task_script_is_on_file_dated_and_before_any_",
    ),
    "UX-11": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. the_dashboard_service_is_pinned_started_by_the_readme_comm",
    ),
    "UX-12": (
        "PASS",
        "ACs: 1 real; e.g. the_card_notes_missing_inputs_and_whether_the_company_left",
    ),
    "UX-13": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ux_13_ac1_placeholder (placeholder: not built)",
    ),
    "IG-01": (
        "PASS",
        "ACs: 2 real; e.g. running_the_same_tasks_twice_gives_an_identical_table_hash",
    ),
    "IG-02": (
        "PASS",
        "ACs: 1 real; e.g. an_injected_failure_gives_three_retries_and_one_dead_lette",
    ),
    "IG-03": ("PASS", "ACs: 2 real; e.g. each_run_produces_a_queryable_row"),
    "IG-04": (
        "UNVERIFIED",
        "ACs: 1 NEEDS MEASUREMENT; e.g. ig_04_ac1_the_longest_task_in_the_100_company_run (no test runs; needs person or measurement)",
    ),
    "IG-05": (
        "PASS",
        "ACs: 2 real; e.g. the_schedule_file_lists_the_four_daily_jobs_with_the_appro",
    ),
    "IG-06": (
        "PASS",
        "ACs: 1 real; e.g. a_four_day_capture_gap_is_reported_and_the_events_in_it_ar",
    ),
    "IG-07": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ig_07_ac1_test_with_a_mocked_clock_shows_no_more (placeholder: not built)",
    ),
    "IG-08": (
        "PASS",
        "ACs: 1 real; e.g. with_the_contact_unset_the_client_raises_and_sends_nothing",
    ),
    "IG-09": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. ig_09_ac1_backfill_of_the_100_company_subset_uses_the_bulk (placeholder: not built)",
    ),
    "IG-10": (
        "PASS",
        "ACs: 1 real; e.g. a_filing_is_fetched_once_stored_and_then_read_from_the_sto",
    ),
    "IG-11": (
        "PASS",
        "ACs: 1 real; e.g. loading_is_idempotent_counts_empty_rows_and_keeps_the_earl",
    ),
    "IG-12": ("PASS", "ACs: 2 real; e.g. the_whole_test_run_has_no_outside_network"),
    "IG-13": (
        "PASS",
        "ACs: 2 real; e.g. join_on_company_id_across_ten_renames_gives_one_continuous",
    ),
    "IG-14": (
        "PASS",
        "ACs: 2 real; e.g. a_call_is_linked_to_the_release_filed_within_three_days_or",
    ),
    "IG-15": (
        "PASS",
        "ACs: 1 real; e.g. a_call_before_the_filing_and_one_after_both_give_the_earli",
    ),
    "IG-16": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. ig_16_ac1_the_spike_result_is_in_data_section_12",
    ),
    "IG-17": ("PASS", "ACs: 2 real; e.g. the_raw_text_hash_is_identical_before_and_after_cleaning"),
    "IG-18": (
        "PARTIAL",
        "ACs: 1 NEEDS PERSON, 1 real; e.g. ig_18_ac1_on_50_hand_labelled_calls_at_least",
    ),
    "IG-19": (
        "PASS",
        "ACs: 2 real; e.g. running_the_transcript_event_price_and_gate_stages_again_c",
    ),
    "IG-20": (
        "PASS",
        "ACs: 1 real; e.g. a_planted_restatement_or_future_filing_does_not_change_the",
    ),
    "IG-21": (
        "PASS",
        "ACs: 1 real; e.g. the_same_job_runs_for_5_and_for_100_companies_from_a_list_",
    ),
    "IG-22": (
        "PASS",
        "ACs: 1 real; e.g. the_coverage_report_matches_a_hand_count_and_lists_what_is",
    ),
    "MD-01": (
        "PASS",
        "ACs: 2 real; e.g. predictions_have_three_probabilities_in_the_recorded_class",
    ),
    "MD-02": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. md_02_ac1_report_lists_the_three_models_with_the (placeholder: not built)",
    ),
    "MD-03": ("PASS", "ACs: 2 real; e.g. the_split_boundaries_hold_against_the_feature_matrix"),
    "MD-04": (
        "PASS",
        "ACs: 2 real; e.g. the_weights_are_stored_and_rows_of_2022_cannot_change_them",
    ),
    "MD-05": (
        "PASS",
        "ACs: 3 real; e.g. a_search_file_without_a_date_or_dated_after_the_run_is_ref",
    ),
    "MD-06": (
        "PASS",
        "ACs: 1 real; e.g. predictions_have_three_probabilities_in_the_recorded_class",
    ),
    "MD-07": (
        "PASS",
        "ACs: 1 real; e.g. two_runs_give_the_same_model_and_the_run_records_what_made",
    ),
    "MD-08": (
        "PASS",
        "ACs: 2 real; e.g. registration_fails_without_the_stored_report_and_then_succ",
    ),
    "MD-09": ("PASS", "ACs: 2 real; e.g. an_altered_artefact_fails_to_load_with_a_checksum_error"),
    "MD-10": (
        "PASS",
        "ACs: 1 real; e.g. confidence_is_the_largest_probability_and_the_class_is_its",
    ),
    "MD-11": (
        "PASS",
        "ACs: 2 real; e.g. registration_fails_without_the_stored_report_and_then_succ",
    ),
    "MD-12": (
        "PASS",
        "ACs: 2 real; e.g. the_values_plus_the_base_equal_the_raw_score_of_the_predic",
    ),
    "MD-13": (
        "PASS",
        "ACs: 1 real; e.g. every_label_in_a_real_explanation_agrees_with_the_sign_and",
    ),
    "MD-14": (
        "PASS",
        "ACs: 1 real; e.g. global_importance_lists_every_feature_with_its_mean_absolu",
    ),
    "MD-15": ("PASS", "ACs: 1 real; e.g. every_metric_matches_the_hand_calculated_value"),
    "MD-16": (
        "PASS",
        "ACs: 1 real; e.g. the_report_has_the_per_class_table_the_class_shares_and_an",
    ),
    "MD-17": (
        "PASS",
        "ACs: 1 real; e.g. the_interval_run_twice_gives_identical_bounds_and_a_new_se",
    ),
    "MD-18": (
        "PASS",
        "ACs: 1 real; e.g. every_model_and_both_baselines_are_scored_on_the_same_even",
    ),
    "MD-19": (
        "PASS",
        "ACs: 1 real; e.g. the_report_states_the_count_of_fits_and_the_headline_compa",
    ),
    "MD-20": (
        "PASS",
        "ACs: 2 real; e.g. the_series_has_one_row_per_quarter_with_the_cutoff_marked",
    ),
    "MD-21": (
        "PASS",
        "ACs: 1 real; e.g. the_full_model_gives_its_stored_rows_with_their_ids_and_th",
    ),
    "MD-22": (
        "PASS",
        "ACs: 2 real; e.g. each_event_gets_one_stored_prediction_and_a_second_run_add",
    ),
    "MD-23": (
        "PASS",
        "ACs: 1 real; e.g. an_altered_artefact_stops_the_prediction_endpoint_and_fail",
    ),
    "MD-24": (
        "PASS",
        "ACs: 1 real; e.g. the_card_has_direct_use_out_of_scope_use_limitations_with_",
    ),
    "MD-25": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. md_25_ac1_placeholder (placeholder: not built)",
    ),
    "MD-26": (
        "PARTIAL",
        "figure_problems guards the report job only; dashboard and API figures are not checked, and period and event-count checks test presence of a row, not that it belongs to the figure",
    ),
    "MD-27": (
        "PARTIAL",
        "not-measured list sits in the model card (static text), while the requirement says the evaluation report lists it",
    ),
    "SV-01": (
        "PASS",
        "ACs: 2 real; e.g. the_api_has_no_model_or_data_source_code_and_no_query_outs",
    ),
    "SV-02": (
        "PASS",
        "ACs: 1 real; e.g. the_api_has_no_model_or_data_source_code_and_no_query_outs",
    ),
    "SV-03": (
        "PASS",
        "ACs: 2 real; e.g. a_renamed_ticker_resolves_to_one_company_and_the_old_one_s",
    ),
    "SV-04": (
        "PASS",
        "ACs: 1 real; e.g. each_prediction_endpoint_returns_the_envelope_and_the_as_o",
    ),
    "SV-05": (
        "PASS",
        "ACs: 1 real; e.g. a_range_over_ten_years_is_refused_and_ten_years_is_allowed",
    ),
    "SV-06": ("PASS", "ACs: 4 real; e.g. asking_again_returns_the_same_job_and_queues_nothing"),
    "SV-07": (
        "PASS",
        "ACs: 2 real; e.g. history_has_the_realised_outcome_or_pending_and_is_paginat",
    ),
    "SV-08": (
        "PASS",
        "ACs: 2 real; e.g. an_altered_artefact_stops_the_prediction_endpoint_and_fail",
    ),
    "SV-09": (
        "PARTIAL",
        "[reads a stored record or file] report states p95, but the measured figure on full data misses the target and no extra cache was added, which this requirement calls for",
    ),
    "SV-10": ("PASS", "ACs: 2 real; e.g. over_the_limit_a_request_gets_429_with_retry_after"),
    "SV-11": ("PASS", "ACs: 1 real; e.g. metrics_count_by_route_template_and_never_name_a_ticker"),
    "SV-12": (
        "PASS",
        "ACs: 2 real; e.g. health_lists_the_latest_transcript_date_per_ticker_and_the",
    ),
    "SV-13": (
        "PASS",
        "ACs: 2 real; e.g. an_oversized_body_is_refused_and_no_origin_is_allowed_acro",
    ),
    "SV-14": (
        "PASS",
        "ACs: 1 real; e.g. a_database_failure_gives_the_er_14_message_the_part_and_a_",
    ),
    "SV-15": ("PASS", "ACs: 2 real; e.g. every_path_but_health_refuses_a_request_without_a_token"),
    "SV-16": ("PARTIAL", "ACs: 1 NOT IMPLEMENTED, 1 real; e.g. sv_16_ac1_secret_scan_passes"),
    "DP-01": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. health_reports_all_services_ok",
    ),
    "DP-02": (
        "PASS",
        "[reads a stored record or file] ACs: 2 real; e.g. dp_02_ac1_the_pipeline_run_with_the_limits_on_finishes_wit",
    ),
    "DP-03": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_03_ac1_the_api_image_has_no_model_package_and_is_within",
    ),
    "DP-04": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_04_ac1_the_restore_record_shows_every_table_with_matchi",
    ),
    "DP-05": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_succe",
    ),
    "DP-06": (
        "PARTIAL",
        "ACs: 1 NOT IMPLEMENTED, 1 skipped here; e.g. dp_06_ac1_secret_scan_passes_project_wide_sp_06",
    ),
    "DP-07": (
        "PASS",
        "ACs: 1 real; e.g. a_duplicate_id_and_a_test_with_an_unknown_reference_each_f",
    ),
    "DP-08": (
        "FAIL",
        "ACs: 2 NOT IMPLEMENTED; e.g. dp_08_ac1_modelversion_has_a_commit_field (placeholder: not built)",
    ),
    "DP-09": (
        "PASS",
        "ACs: 1 real; e.g. dp_09_ac1_a_plain_log_line_written_inside_a_task_carries_t",
    ),
    "DP-10": ("PASS", "ACs: 1 real; e.g. dp_10_ac1_no_private_file_is_tracked_by_git"),
    "DP-11": (
        "BLOCKED",
        "ACs: 1 BLOCKED; e.g. dp_11_ac1_adr_0003_exists_and_is_accepted (cannot run here)",
    ),
    "DP-12": (
        "BLOCKED",
        "ACs: 1 BLOCKED; e.g. dp_12_ac1_budget_alert_exists_before_any_resource_is (cannot run here)",
    ),
    "DP-13": ("PASS", "ACs: 1 real; e.g. a_personal_use_source_in_the_demo_bundle_fails_the_check"),
    "DP-14": (
        "PARTIAL",
        "[reads a stored record or file] ACs: 1 real, 1 NEEDS MEASUREMENT; e.g. dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_succe",
    ),
    "DP-15": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_15_ac1_adr_0003_names_how_the_worker_runs (placeholder: not built)",
    ),
    "DP-16": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_16_ac1_placeholder (placeholder: not built)",
    ),
    "DP-17": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_17_ac1_placeholder (placeholder: not built)",
    ),
    "DP-18": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_18_ac1_placeholder (placeholder: not built)",
    ),
    "DP-19": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_19_ac1_placeholder (placeholder: not built)",
    ),
    "DP-20": (
        "FAIL",
        "ACs: 1 NOT IMPLEMENTED; e.g. dp_20_ac1_placeholder (placeholder: not built)",
    ),
    "LC-01": (
        "PASS",
        "ACs: 1 real; e.g. every_locked_package_and_container_image_has_a_licence_row",
    ),
    "LC-02": (
        "PASS",
        "ACs: 1 real; e.g. every_row_uses_a_listed_class_and_only_two_data_classes_ma",
    ),
    "LC-03": (
        "FAIL",
        "ACs: 1 xfail; e.g. every_dataset_the_project_imports_may_be_deployed (strict xfail, NOT SATISFIED)",
    ),
    "LC-04": (
        "PASS",
        "ACs: 1 real; e.g. a_bundle_with_a_dataset_that_may_not_be_deployed_is_refuse",
    ),
    "LC-05": ("PASS", "ACs: 1 real; e.g. the_committed_notices_are_the_ones_the_registers_produce"),
    "LC-06": (
        "PASS",
        "[reads a stored record or file] ACs: 1 real; e.g. every_committed_fixture_says_which_dataset_it_comes_from",
    ),
    "LC-07": ("PASS", "ACs: 1 real; e.g. every_source_name_in_the_code_has_a_register_row"),
    "LC-08": (
        "PASS",
        "ACs: 1 real; e.g. every_scheduled_job_declares_what_it_collects_and_a_barred",
    ),
    "LC-09": ("PASS", "ACs: 1 real; e.g. every_model_row_names_the_licence_of_its_training_data"),
    "LC-10": (
        "PASS",
        "ACs: 1 real; e.g. a_licence_check_older_than_ninety_days_is_listed_as_stale",
    ),
    "LC-11": (
        "FAIL",
        "ACs: 1 xfail; e.g. every_library_and_image_in_use_may_be_used_in_a_deployed_s (strict xfail, NOT SATISFIED)",
    ),
}
