# Fact map 2026-12-12T05:40

Fact map 2026-12-12T05:40: 138 kinds of file written in 8 days; 54 read live, 15 after the nightly build, 3 feed another file, 0 copied into words by hand, 64 internal, 2 with no route. 2 FAIL: route: paper/lossreview/lossreview_DATE.json; route: paper/lossreview/lossreview_DATE.md

| check | state | words |
|---|---|---|
| route: paper/lossreview/lossreview_DATE.json | FAIL | paper/lossreview/lossreview_DATE.json (e.g. paper/lossreview/lossreview_2026-12-11.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/lossreview/lossreview_DATE.md | FAIL | paper/lossreview/lossreview_DATE.md (e.g. paper/lossreview/lossreview_2026-12-11.md) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| fresh: manifests/market_context.json | PASS | manifests/market_context.json is newer than all its inputs |
| fresh: manifests/quotebook.json | PASS | manifests/quotebook.json is newer than all its inputs |
| Today screen Nifty = what Ananta says | PASS | screen Nifty · Fri 11 Dec close 25,942; Ananta 25,941.95 (at the close of Friday 11 Dec, the last regular session (the closing bars on file; the next session opens Monday 14 Dec 09:15 IST)) |
| Today screen Bank Nifty = what Ananta says | PASS | screen 64,600 (Fri 11 Dec close); Ananta 64,599.55 (at the close of Friday 11 Dec, the last regular session (the closing bars on file; the next session opens Monday 14 Dec 09:15 IST)) |
| options screen trades = the options ledger | PASS | screen [('BANKNIFTY', 'D0')]; ledger (2026-12-11) [('BANKNIFTY', 'D0')] |

| file | route | written | why |
|---|---|---|---|
| manifests/announce_api.jsonl | internal | 2026-12-12T03:00 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/board_meetings.jsonl | internal | 2026-12-12T02:32 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/calendar.json | live | 2026-12-12T03:00 |  |
| manifests/cm_bhavcopy.jsonl | internal | 2026-12-11T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/corporate_actions.jsonl | internal | 2026-12-12T02:30 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/data_audit.json | live | 2026-12-11T20:50 |  |
| manifests/data_inventory.json | internal | 2026-12-11T20:45 | ops: the data inventory (read by lineage and the morning review) |
| manifests/dataset_versions.jsonl | internal | 2026-12-11T20:46 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/deals_build.json | internal | 2026-12-11T20:47 | a build receipt |
| manifests/deals_snapshot.jsonl | internal | 2026-12-11T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/delivery.jsonl | internal | 2026-12-11T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/desk.json | live | 2026-12-12T03:00 |  |
| manifests/evidence_log.jsonl | nightly | 2026-12-11T21:30 |  |
| manifests/exam_history.jsonl | internal | 2026-12-08T23:23 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/exam_latest.json | live | 2026-12-08T23:23 |  |
| manifests/fii_dii_build.json | internal | 2026-12-12T02:41 | a build receipt |
| manifests/fii_dii_cash.jsonl | internal | 2026-12-11T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fii_dii_history.jsonl | internal | 2026-12-12T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/firewall.json | internal | 2026-12-12T02:43 | ops: sealed-data firewall |
| manifests/flows_participant_oi.jsonl | internal | 2026-12-11T12:53 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fo_ban.json | live | 2026-12-11T22:00 |  |
| manifests/fo_bhavcopy.jsonl | internal | 2026-12-11T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/holdout_candidates.json | internal | 2026-12-11T20:45 | research workfile (sealed holdout list) |
| manifests/impact.json | internal | 2026-12-11T20:45 | ops: lineage impact |
| manifests/index_close_watch.json | feeds | 2026-12-12T03:00 | input to paper/morningview/DATE.json (india.morningview (technicals.close_changes, flag 351)) |
| manifests/integrity.json | nightly | 2026-12-11T20:46 |  |
| manifests/kite_1m_fo.jsonl | internal | 2026-12-11T20:30 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_5minute.jsonl | internal | 2026-12-05T10:15 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_depth.jsonl | internal | 2026-12-11T05:01 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_fill.json | feeds | 2026-12-05T10:17 | input to the stock 5-minute candles (india.kite_fill) |
| manifests/kite_index.jsonl | internal | 2026-12-11T05:20 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_minute.jsonl | internal | 2026-12-05T10:17 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/leakcheck.json | nightly | 2026-12-11T20:45 |  |
| manifests/lineage.json | nightly | 2026-12-11T20:46 |  |
| manifests/macro.jsonl | internal | 2026-12-12T03:00 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/market_context.json | live | 2026-12-12T03:00 |  |
| manifests/mf_history.jsonl | internal | 2026-12-11T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/mf_schemes.json | live | 2026-12-11T20:47 |  |
| manifests/missed_DATE.json | internal | 2026-12-11T21:30 | missed movers; reaches the Ask through the read model's learning section |
| manifests/notable_results.json | nightly | 2026-12-11T20:50 | read by india/readmodel.py (path built in code) |
| manifests/nse_holidays.json | live | 2026-12-11T22:00 |  |
| manifests/options_realism.json | internal | 2026-12-11T20:45 | research workfile behind the options line's realistic fills |
| manifests/others_DATE.json | internal | 2026-12-11T21:30 | the reference traders; reaches the Ask through the read model's learning section |
| manifests/pr_zip.jsonl | internal | 2026-12-12T02:38 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/premarket_chain.json | live | 2026-12-11T22:00 |  |
| manifests/premarket_gift.json | nightly | 2026-12-11T22:00 |  |
| manifests/premarket_inputs.json | internal | 2026-12-11T22:00 | input to the morning view's build |
| manifests/quotebook.json | live | 2026-12-12T03:00 |  |
| manifests/quotebook_names.json | live | 2026-12-12T03:00 |  |
| manifests/r2_verify.json | internal | 2026-12-12T02:46 | ops: backup check |
| manifests/results_html.jsonl | internal | 2026-12-12T02:37 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_index_integrated_v2.jsonl | internal | 2026-12-12T02:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_today.json | nightly | 2026-12-11T22:00 |  |
| manifests/sealed_access.jsonl | internal | 2026-12-12T03:00 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap.jsonl | internal | 2026-12-12T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap_build.json | internal | 2026-12-12T02:41 | a build receipt |
| manifests/settle_vs_tradable.json | internal | 2026-12-11T20:45 | research workfile |
| manifests/sp1_fillcheck.json | internal | 2026-12-11T07:00 | a check only: the options line's paper fills beside the recorder's bid and ask (flag 306); never changes a score; records prelive/fillcheck_<date>.md is the report for Madhav |
| manifests/sp1_nightly_replay.json | internal | 2026-12-11T20:33 | ops: the options line's replay check |
| manifests/sp1_nightly_replay.jsonl | internal | 2026-12-11T20:33 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sp1_open_check.jsonl | internal | 2026-12-11T20:33 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/technicals.json | live | 2026-12-12T02:46 |  |
| manifests/thin_close.jsonl | live | 2026-12-04T20:44 |  |
| manifests/trials.json | live | 2026-12-12T03:00 |  |
| manifests/us_close.jsonl | nightly | 2026-12-11T20:42 |  |
| manifests/valuation.jsonl | internal | 2026-12-12T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/valuation_build.json | internal | 2026-12-12T02:41 | a build receipt |
| manifests/voice_check_history.jsonl | live | 2026-12-08T23:24 |  |
| manifests/voice_check_latest.json | live | 2026-12-08T23:24 |  |
| paper/account/benchmark.jsonl | live (daytime) | 2026-12-11T20:47 |  |
| paper/account/state.json | live (daytime) | 2026-12-11T20:47 |  |
| paper/account/view.json | live (daytime) | 2026-12-11T20:47 |  |
| paper/allocation_ledger.jsonl | internal | 2026-12-11T20:47 | the allocator's ledger (its view is what is read) |
| paper/allocation_view.json | live (daytime) | 2026-12-11T20:47 |  |
| paper/baseline.parquet | nightly | 2026-12-11T21:30 |  |
| paper/baseline_closed.parquet | internal | 2026-12-11T21:30 | research book workfile |
| paper/calls.jsonl | live | 2026-12-11T20:46 |  |
| paper/dayplans/DATE.json | live | 2026-12-10T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/decisions/DATE.json | live | 2026-12-11T21:30 |  |
| paper/decisions/DATE.universe.json | nightly | 2026-12-11T21:30 |  |
| paper/events.jsonl | live | 2026-12-11T21:30 |  |
| paper/factorbook/marks.jsonl | nightly | 2026-12-11T20:50 |  |
| paper/factorbook/state.json | nightly | 2026-12-11T20:50 |  |
| paper/factorbook/view.json | nightly | 2026-12-11T20:50 |  |
| paper/filter_slices.csv | nightly | 2026-12-11T21:30 |  |
| paper/forecasts.jsonl | nightly | 2026-12-11T20:42 |  |
| paper/gradesplit.json | internal | 2026-12-12T03:00 | the holding grade in two parts, shown only; its sentence reaches the Ask through the trials list |
| paper/lossreview/lossreview_DATE.json | NONE | 2026-12-11T21:30 |  |
| paper/lossreview/lossreview_DATE.md | NONE | 2026-12-11T21:30 |  |
| paper/managed/audit.json | live | 2026-12-11T20:47 |  |
| paper/managed/audit_history.jsonl | internal | 2026-12-11T20:47 | the evening audit's day-by-day status (the latest audit.json is read by the Ask) |
| paper/managed/ledger.jsonl | live | 2026-12-11T20:47 |  |
| paper/managed/plans.jsonl | live | 2026-12-11T20:47 |  |
| paper/managed/score.json | live | 2026-12-11T20:47 |  |
| paper/managed/state.json | live | 2026-12-11T20:47 |  |
| paper/managed/twins.json | live | 2026-12-12T03:00 |  |
| paper/managed/view.json | live | 2026-12-11T20:47 |  |
| paper/marks.jsonl | live | 2026-12-11T21:30 |  |
| paper/morningview/DATE.json | live (daytime) | 2026-12-10T23:50 | read by jarvis/india/views.py (path built in code) |
| paper/morningview/latest.json | live (daytime) | 2026-12-10T23:50 |  |
| paper/news_read/DATE.json | internal | 2026-12-11T20:47 | the news model's daily read of movers: the record behind the news study |
| paper/news_read/log.jsonl | internal | 2026-12-11T20:47 | the news model's daily read of movers: the record behind the news study |
| paper/others_history.jsonl | feeds | 2026-12-11T21:30 | input to manifests/others_DATE.json (india.others) |
| paper/preopen/DATE.json | live | 2026-12-10T23:50 | read by jarvis/india/preopen.py (path built in code) |
| paper/reconstruction/DATE.json | live | 2026-12-11T21:30 | read by jarvis/india/ask.py (path built in code) |
| paper/reconstruction/decisions.jsonl | live | 2026-12-06T20:13 |  |
| paper/reconstruction/latest.json | live | 2026-12-11T21:30 |  |
| paper/rs_trial.json | live | 2026-12-11T21:30 |  |
| paper/rx1_trial.json | live | 2026-12-11T21:30 |  |
| paper/shadow/DATE.json | live | 2026-12-11T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/shadow/sf1/.lock | internal | 2026-12-11T20:47 | SF1's file lock (one writer at a time) |
| paper/shadow/sf1/rows.jsonl | internal | 2026-12-11T20:47 | SF1's sealed forward rows: forecasts, not spoken before they are scored (flag 166) |
| paper/shadow/sf1/score.json | internal | 2026-12-11T20:47 | SF1's score: nothing is scored before the 20th session after 16 Nov and no verdict before 60 falling evenings; saying its clock in the Ask is an open item |
| paper/shadow/summary.json | live | 2026-12-12T03:00 |  |
| paper/sp1/book.json | live (daytime) | 2026-12-11T07:00 |  |
| paper/sp1/decisions.jsonl | live (daytime) | 2026-12-10T23:45 |  |
| paper/sp1/outcomes.jsonl | live | 2026-12-10T07:00 |  |
| paper/sp1/plans/DATE.json | live | 2026-12-10T21:01 |  |
| paper/sp1/work/score_outcomes.parquet | internal | 2026-12-11T07:00 | research book workfile |
| paper/state.json | live | 2026-12-11T21:30 |  |
| paper/teachers/forward_options.jsonl | live | 2026-12-11T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/teachers/forward_options_summary.json | live | 2026-12-11T20:42 |  |
| paper/teachers/live_signals.parquet | internal | 2026-12-11T20:42 | research book workfile |
| paper/teachers/live_summary.json | live | 2026-12-11T20:42 |  |
| readmodel/DATE.json | internal | 2026-12-12T03:00 | the read model itself |
| readmodel/latest.json | live | 2026-12-12T03:00 |  |
| reports/DATE.md | internal | 2026-12-11T21:30 | a written report for Madhav (the morning review page) |
| reports/ai_costs.jsonl | live | 2026-12-10T22:06 |  |
| reports/ask_guard.jsonl | live | 2026-12-08T23:21 |  |
| reports/ask_timing.jsonl | live | 2026-12-08T23:23 |  |
| reports/managed_audit_DATE.md | internal | 2026-12-11T20:47 | a written report for Madhav (the morning review page) |
| reports/portfolio_DATE.md | internal | 2026-12-11T20:46 | a written report for Madhav (the morning review page) |
| reports/stress/DATE/machine.json | internal | 2026-12-04T13:12 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
| reports/stress/DATE/money.json | internal | 2026-12-04T08:55 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
| reports/stress/DATE/money_benchmark_book.json | internal | 2026-12-04T08:55 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
| reports/stress/DATE/options.json | internal | 2026-12-04T08:56 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
| reports/stress/DATE/summary_benchmark_book.json | internal | 2026-12-04T08:57 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
| reports/stress/DATE/summary_today_book.json | internal | 2026-12-04T08:57 | the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; run 2 after the 30th clean session reads them, flag 250) |
