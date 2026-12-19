# Fact map 2026-12-19T05:40

Fact map 2026-12-19T05:40: 148 kinds of file written in 8 days; 54 read live, 15 after the nightly build, 3 feed another file, 0 copied into words by hand, 58 internal, 18 with no route. 18 FAIL: route: manifests/surveillance_stale.json; route: paper/lossreview/lossreview_DATE.json; route: paper/lossreview/lossreview_DATE.md; route: paper/ohl1/DATE_scored.json; route: paper/ohl1/DATE_scored.sha256; route: paper/ohl1/DATE_signals.json

| check | state | words |
|---|---|---|
| route: manifests/surveillance_stale.json | FAIL | manifests/surveillance_stale.json (e.g. manifests/surveillance_stale.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/lossreview/lossreview_DATE.json | FAIL | paper/lossreview/lossreview_DATE.json (e.g. paper/lossreview/lossreview_2026-12-18.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/lossreview/lossreview_DATE.md | FAIL | paper/lossreview/lossreview_DATE.md (e.g. paper/lossreview/lossreview_2026-12-18.md) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/DATE_scored.json | FAIL | paper/ohl1/DATE_scored.json (e.g. paper/ohl1/2026-12-18_scored.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/DATE_scored.sha256 | FAIL | paper/ohl1/DATE_scored.sha256 (e.g. paper/ohl1/2026-12-18_scored.sha256) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/DATE_signals.json | FAIL | paper/ohl1/DATE_signals.json (e.g. paper/ohl1/2026-12-18_signals.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/DATE_signals.sha256 | FAIL | paper/ohl1/DATE_signals.sha256 (e.g. paper/ohl1/2026-12-18_signals.sha256) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/bars/DATE.json.gz | FAIL | paper/ohl1/bars/DATE.json.gz (e.g. paper/ohl1/bars/2026-12-18.json.gz) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/DATE_dry_check.json | FAIL | paper/ohl1/dry/DATE_dry_check.json (e.g. paper/ohl1/dry/2026-12-14_dry_check.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/DATE_scored.json | FAIL | paper/ohl1/dry/DATE_scored.json (e.g. paper/ohl1/dry/2026-12-14_scored.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/DATE_scored.sha256 | FAIL | paper/ohl1/dry/DATE_scored.sha256 (e.g. paper/ohl1/dry/2026-12-14_scored.sha256) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/DATE_signals.json | FAIL | paper/ohl1/dry/DATE_signals.json (e.g. paper/ohl1/dry/2026-12-14_signals.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/DATE_signals.sha256 | FAIL | paper/ohl1/dry/DATE_signals.sha256 (e.g. paper/ohl1/dry/2026-12-14_signals.sha256) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/bars/DATE.json.gz | FAIL | paper/ohl1/dry/bars/DATE.json.gz (e.g. paper/ohl1/dry/bars/2026-12-14.json.gz) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/dry/hashes.jsonl | FAIL | paper/ohl1/dry/hashes.jsonl (e.g. paper/ohl1/dry/hashes.jsonl) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/hashes.jsonl | FAIL | paper/ohl1/hashes.jsonl (e.g. paper/ohl1/hashes.jsonl) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/ohl1/summary.json | FAIL | paper/ohl1/summary.json (e.g. paper/ohl1/summary.json) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| route: paper/shadow/sf1/scores.jsonl | FAIL | paper/shadow/sf1/scores.jsonl (e.g. paper/shadow/sf1/scores.jsonl) is written by a job but nothing Ananta reads uses it and it is not marked internal: a fact Ananta cannot say |
| fresh: manifests/market_context.json | PASS | manifests/market_context.json is newer than all its inputs |
| fresh: manifests/quotebook.json | PASS | manifests/quotebook.json is newer than all its inputs |
| Today screen Nifty = what Ananta says | PASS | screen Nifty · Fri 18 Dec close 25,808; Ananta 25,808.10 (at the close of Friday 18 Dec, the last regular session (the closing bars on file; the next session opens Monday 21 Dec 09:15 IST)) |
| Today screen Bank Nifty = what Ananta says | PASS | screen 63,985 (Fri 18 Dec close); Ananta 63,985.15 (at the close of Friday 18 Dec, the last regular session (the closing bars on file; the next session opens Monday 21 Dec 09:15 IST)) |
| options screen trades = the options ledger | PASS | screen [('BANKNIFTY', 'D3')]; ledger (2026-12-18) [('BANKNIFTY', 'D3')] |

| file | route | written | why |
|---|---|---|---|
| manifests/announce_api.jsonl | internal | 2026-12-19T02:59 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/board_meetings.jsonl | internal | 2026-12-19T02:32 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/calendar.json | live | 2026-12-19T02:59 |  |
| manifests/cm_bhavcopy.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/corporate_actions.jsonl | internal | 2026-12-19T02:30 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/data_audit.json | live | 2026-12-18T20:50 |  |
| manifests/data_inventory.json | internal | 2026-12-18T20:46 | ops: the data inventory (read by lineage and the morning review) |
| manifests/dataset_versions.jsonl | internal | 2026-12-18T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/deals_build.json | internal | 2026-12-18T20:48 | a build receipt |
| manifests/deals_snapshot.jsonl | internal | 2026-12-18T20:48 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/delivery.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/desk.json | live | 2026-12-19T02:59 |  |
| manifests/evidence_log.jsonl | nightly | 2026-12-18T21:30 |  |
| manifests/exam_history.jsonl | internal | 2026-12-16T23:22 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/exam_latest.json | live | 2026-12-16T23:22 |  |
| manifests/fii_dii_build.json | internal | 2026-12-19T02:42 | a build receipt |
| manifests/fii_dii_cash.jsonl | internal | 2026-12-18T20:48 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fii_dii_history.jsonl | internal | 2026-12-19T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/firewall.json | internal | 2026-12-19T02:43 | ops: sealed-data firewall |
| manifests/flows_participant_oi.jsonl | internal | 2026-12-18T13:02 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fo_ban.json | live | 2026-12-18T22:00 |  |
| manifests/fo_bhavcopy.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/holdout_candidates.json | internal | 2026-12-18T20:46 | research workfile (sealed holdout list) |
| manifests/impact.json | internal | 2026-12-18T20:46 | ops: lineage impact |
| manifests/index_close_watch.json | feeds | 2026-12-19T02:59 | input to paper/morningview/DATE.json (india.morningview (technicals.close_changes, flag 351)) |
| manifests/integrity.json | nightly | 2026-12-18T20:47 |  |
| manifests/kite_1m_fo.jsonl | internal | 2026-12-18T20:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_5minute.jsonl | internal | 2026-12-12T10:14 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_depth.jsonl | internal | 2026-12-18T05:01 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_fill.json | feeds | 2026-12-12T10:16 | input to the stock 5-minute candles (india.kite_fill) |
| manifests/kite_index.jsonl | internal | 2026-12-18T05:20 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_minute.jsonl | internal | 2026-12-12T10:16 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/leakcheck.json | nightly | 2026-12-18T20:46 |  |
| manifests/lineage.json | nightly | 2026-12-18T20:47 |  |
| manifests/macro.jsonl | internal | 2026-12-19T02:59 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/market_context.json | live | 2026-12-19T02:59 |  |
| manifests/mf_history.jsonl | internal | 2026-12-18T20:48 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/mf_schemes.json | live | 2026-12-18T20:48 |  |
| manifests/missed_DATE.json | internal | 2026-12-18T21:30 | missed movers; reaches the Ask through the read model's learning section |
| manifests/notable_results.json | nightly | 2026-12-18T20:50 | read by india/readmodel.py (path built in code) |
| manifests/nse_holidays.json | live | 2026-12-18T23:44 |  |
| manifests/options_realism.json | internal | 2026-12-18T20:46 | research workfile behind the options line's realistic fills |
| manifests/others_DATE.json | internal | 2026-12-18T21:30 | the reference traders; reaches the Ask through the read model's learning section |
| manifests/pr_zip.jsonl | internal | 2026-12-19T02:38 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/premarket_chain.json | live | 2026-12-18T22:00 |  |
| manifests/premarket_gift.json | nightly | 2026-12-18T22:00 |  |
| manifests/premarket_inputs.json | internal | 2026-12-18T22:00 | input to the morning view's build |
| manifests/quotebook.json | live | 2026-12-19T02:59 |  |
| manifests/quotebook_names.json | live | 2026-12-19T02:59 |  |
| manifests/r2_verify.json | internal | 2026-12-19T02:46 | ops: backup check |
| manifests/results_html.jsonl | internal | 2026-12-19T02:37 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_index_integrated_v2.jsonl | internal | 2026-12-19T02:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_today.json | nightly | 2026-12-18T22:00 |  |
| manifests/sealed_access.jsonl | internal | 2026-12-19T02:59 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap.jsonl | internal | 2026-12-19T02:42 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap_build.json | internal | 2026-12-19T02:42 | a build receipt |
| manifests/settle_vs_tradable.json | internal | 2026-12-18T20:46 | research workfile |
| manifests/sp1_fillcheck.json | internal | 2026-12-18T07:00 | a check only: the options line's paper fills beside the recorder's bid and ask (flag 306); never changes a score; records prelive/fillcheck_<date>.md is the report for Madhav |
| manifests/sp1_nightly_replay.json | internal | 2026-12-18T20:34 | ops: the options line's replay check |
| manifests/sp1_nightly_replay.jsonl | internal | 2026-12-18T20:34 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sp1_open_check.jsonl | internal | 2026-12-18T20:34 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/surveillance_stale.json | NONE | 2026-12-19T02:41 |  |
| manifests/technicals.json | live | 2026-12-19T02:46 |  |
| manifests/thin_close.jsonl | live | 2026-12-17T19:14 |  |
| manifests/trials.json | live | 2026-12-19T02:59 |  |
| manifests/us_close.jsonl | nightly | 2026-12-18T20:42 |  |
| manifests/valuation.jsonl | internal | 2026-12-19T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/valuation_build.json | internal | 2026-12-19T02:41 | a build receipt |
| manifests/voice_check_history.jsonl | live | 2026-12-16T23:23 |  |
| manifests/voice_check_latest.json | live | 2026-12-16T23:23 |  |
| paper/account/benchmark.jsonl | live (daytime) | 2026-12-18T20:48 |  |
| paper/account/state.json | live (daytime) | 2026-12-18T20:48 |  |
| paper/account/view.json | live (daytime) | 2026-12-18T20:48 |  |
| paper/allocation_ledger.jsonl | internal | 2026-12-18T20:48 | the allocator's ledger (its view is what is read) |
| paper/allocation_view.json | live (daytime) | 2026-12-18T20:48 |  |
| paper/baseline.parquet | nightly | 2026-12-18T21:30 |  |
| paper/baseline_closed.parquet | internal | 2026-12-18T21:30 | research book workfile |
| paper/calls.jsonl | live | 2026-12-18T20:47 |  |
| paper/dayplans/DATE.json | live | 2026-12-17T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/decisions/DATE.json | live | 2026-12-18T21:30 |  |
| paper/decisions/DATE.universe.json | nightly | 2026-12-18T21:30 |  |
| paper/events.jsonl | live | 2026-12-18T21:30 |  |
| paper/factorbook/marks.jsonl | nightly | 2026-12-18T20:50 |  |
| paper/factorbook/state.json | nightly | 2026-12-18T20:50 |  |
| paper/factorbook/view.json | nightly | 2026-12-18T20:50 |  |
| paper/filter_slices.csv | nightly | 2026-12-18T21:30 |  |
| paper/forecasts.jsonl | nightly | 2026-12-18T20:42 |  |
| paper/gradesplit.json | internal | 2026-12-19T02:59 | the holding grade in two parts, shown only; its sentence reaches the Ask through the trials list |
| paper/lossreview/lossreview_DATE.json | NONE | 2026-12-18T21:30 |  |
| paper/lossreview/lossreview_DATE.md | NONE | 2026-12-18T21:30 |  |
| paper/managed/audit.json | live | 2026-12-18T20:48 |  |
| paper/managed/audit_history.jsonl | internal | 2026-12-18T20:48 | the evening audit's day-by-day status (the latest audit.json is read by the Ask) |
| paper/managed/ledger.jsonl | live | 2026-12-18T20:48 |  |
| paper/managed/plans.jsonl | live | 2026-12-18T20:48 |  |
| paper/managed/score.json | live | 2026-12-18T20:48 |  |
| paper/managed/state.json | live | 2026-12-18T20:48 |  |
| paper/managed/twins.json | live | 2026-12-19T02:59 |  |
| paper/managed/view.json | live | 2026-12-18T20:48 |  |
| paper/marks.jsonl | live | 2026-12-18T21:30 |  |
| paper/morningview/DATE.json | live (daytime) | 2026-12-17T23:50 | read by jarvis/india/views.py (path built in code) |
| paper/morningview/latest.json | live (daytime) | 2026-12-17T23:50 |  |
| paper/news_read/DATE.json | internal | 2026-12-18T20:48 | the news model's daily read of movers: the record behind the news study |
| paper/news_read/log.jsonl | internal | 2026-12-18T20:48 | the news model's daily read of movers: the record behind the news study |
| paper/ohl1/DATE_scored.json | NONE | 2026-12-18T06:23 |  |
| paper/ohl1/DATE_scored.sha256 | NONE | 2026-12-18T06:23 |  |
| paper/ohl1/DATE_signals.json | NONE | 2026-12-17T23:45 |  |
| paper/ohl1/DATE_signals.sha256 | NONE | 2026-12-17T23:45 |  |
| paper/ohl1/bars/DATE.json.gz | NONE | 2026-12-18T06:23 |  |
| paper/ohl1/dry/DATE_dry_check.json | NONE | 2026-12-14T13:30 |  |
| paper/ohl1/dry/DATE_scored.json | NONE | 2026-12-14T13:30 |  |
| paper/ohl1/dry/DATE_scored.sha256 | NONE | 2026-12-14T13:30 |  |
| paper/ohl1/dry/DATE_signals.json | NONE | 2026-12-14T13:27 |  |
| paper/ohl1/dry/DATE_signals.sha256 | NONE | 2026-12-14T13:27 |  |
| paper/ohl1/dry/bars/DATE.json.gz | NONE | 2026-12-14T13:30 |  |
| paper/ohl1/dry/hashes.jsonl | NONE | 2026-12-14T13:30 |  |
| paper/ohl1/hashes.jsonl | NONE | 2026-12-18T06:23 |  |
| paper/ohl1/summary.json | NONE | 2026-12-14T13:33 |  |
| paper/others_history.jsonl | feeds | 2026-12-18T21:30 | input to manifests/others_DATE.json (india.others) |
| paper/preopen/DATE.json | live | 2026-12-17T23:50 | read by jarvis/india/preopen.py (path built in code) |
| paper/reconstruction/DATE.json | live | 2026-12-18T21:30 | read by jarvis/india/ask.py (path built in code) |
| paper/reconstruction/decisions.jsonl | live | 2026-12-13T07:39 |  |
| paper/reconstruction/latest.json | live | 2026-12-18T21:30 |  |
| paper/rs_trial.json | live | 2026-12-18T21:30 |  |
| paper/rx1_trial.json | live | 2026-12-18T21:30 |  |
| paper/shadow/DATE.json | live | 2026-12-18T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/shadow/sf1/.lock | internal | 2026-12-18T20:48 | SF1's file lock (one writer at a time) |
| paper/shadow/sf1/rows.jsonl | internal | 2026-12-18T20:48 | SF1's sealed forward rows: forecasts, not spoken before they are scored (flag 166) |
| paper/shadow/sf1/score.json | internal | 2026-12-18T20:48 | SF1's score: nothing is scored before the 20th session after 16 Nov and no verdict before 60 falling evenings; saying its clock in the Ask is an open item |
| paper/shadow/sf1/scores.jsonl | NONE | 2026-12-18T20:48 |  |
| paper/shadow/summary.json | live | 2026-12-19T02:59 |  |
| paper/sp1/book.json | live (daytime) | 2026-12-18T07:00 |  |
| paper/sp1/decisions.jsonl | live (daytime) | 2026-12-17T23:45 |  |
| paper/sp1/outcomes.jsonl | live | 2026-12-17T07:00 |  |
| paper/sp1/plans/DATE.json | live | 2026-12-17T21:01 |  |
| paper/sp1/work/score_outcomes.parquet | internal | 2026-12-18T07:00 | research book workfile |
| paper/state.json | live | 2026-12-18T21:30 |  |
| paper/teachers/forward_options.jsonl | live | 2026-12-18T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/teachers/forward_options_summary.json | live | 2026-12-18T20:42 |  |
| paper/teachers/live_signals.parquet | internal | 2026-12-18T20:43 | research book workfile |
| paper/teachers/live_summary.json | live | 2026-12-18T20:43 |  |
| readmodel/DATE.json | internal | 2026-12-19T02:59 | the read model itself |
| readmodel/latest.json | live | 2026-12-19T02:59 |  |
| reports/DATE.md | internal | 2026-12-18T21:30 | a written report for Madhav (the morning review page) |
| reports/ai_costs.jsonl | live | 2026-12-17T22:06 |  |
| reports/ask_guard.jsonl | live | 2026-12-16T23:21 |  |
| reports/ask_timing.jsonl | live | 2026-12-16T23:22 |  |
| reports/managed_audit_DATE.md | internal | 2026-12-18T20:48 | a written report for Madhav (the morning review page) |
| reports/portfolio_DATE.md | internal | 2026-12-18T20:47 | a written report for Madhav (the morning review page) |
