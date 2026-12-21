# Fact map 2026-12-21T05:40

Fact map 2026-12-21T05:40: 158 kinds of file written in 8 days; 58 read live, 15 after the nightly build, 3 feed another file, 0 copied into words by hand, 82 internal, 0 with no route. No FAIL.

| check | state | words |
|---|---|---|
| fresh: manifests/market_context.json | PASS | manifests/market_context.json is newer than all its inputs |
| fresh: manifests/quotebook.json | PASS | manifests/quotebook.json is newer than all its inputs |
| Today screen Nifty = what Ananta says | PASS | screen Nifty · Mon 21 Dec close 25,563; Ananta 25,562.55 (at today's close (Kite's closing price; the official NSE file lands later the same day)) |
| Today screen Bank Nifty = what Ananta says | PASS | screen 62,907 (Mon 21 Dec close); Ananta 62,906.95 (at today's close (Kite's closing price; the official NSE file lands later the same day)) |
| options screen trades = the options ledger | PASS | screen [('BANKNIFTY', 'D1')]; ledger (2026-12-21) [('BANKNIFTY', 'D1')] |

| file | route | written | why |
|---|---|---|---|
| manifests/announce_api.jsonl | internal | 2026-12-21T05:21 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/board_meetings.jsonl | internal | 2026-12-21T02:32 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/calendar.json | live | 2026-12-21T05:21 |  |
| manifests/cm_bhavcopy.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/corporate_actions.jsonl | internal | 2026-12-21T02:30 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/data_audit.json | live | 2026-12-20T20:50 |  |
| manifests/data_inventory.json | internal | 2026-12-20T20:46 | ops: the data inventory (read by lineage and the morning review) |
| manifests/dataset_versions.jsonl | internal | 2026-12-20T20:46 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/deals_build.json | internal | 2026-12-20T20:47 | a build receipt |
| manifests/deals_snapshot.jsonl | internal | 2026-12-20T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/delivery.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/desk.json | live | 2026-12-21T05:21 |  |
| manifests/evidence_log.jsonl | nightly | 2026-12-20T21:30 |  |
| manifests/exam_history.jsonl | internal | 2026-12-19T16:11 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/exam_latest.json | live | 2026-12-19T16:11 |  |
| manifests/fii_dii_build.json | internal | 2026-12-21T02:41 | a build receipt |
| manifests/fii_dii_cash.jsonl | internal | 2026-12-20T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fii_dii_history.jsonl | internal | 2026-12-21T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/firewall.json | internal | 2026-12-21T02:43 | ops: sealed-data firewall |
| manifests/flows_participant_oi.jsonl | internal | 2026-12-18T13:02 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/fo_ban.json | live | 2026-12-20T22:00 |  |
| manifests/fo_bhavcopy.jsonl | internal | 2026-12-18T12:45 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/holdout_candidates.json | internal | 2026-12-20T20:46 | research workfile (sealed holdout list) |
| manifests/impact.json | internal | 2026-12-20T20:46 | ops: lineage impact |
| manifests/index_close_watch.json | feeds | 2026-12-21T03:00 | input to paper/morningview/DATE.json (india.morningview (technicals.close_changes, flag 351)) |
| manifests/integrity.json | nightly | 2026-12-20T20:46 |  |
| manifests/kite_1m_fo.jsonl | internal | 2026-12-20T20:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_5minute.jsonl | internal | 2026-12-19T10:14 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_depth.jsonl | internal | 2026-12-21T05:01 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_fill.json | feeds | 2026-12-19T10:16 | input to the stock 5-minute candles (india.kite_fill) |
| manifests/kite_index.jsonl | internal | 2026-12-21T05:20 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/kite_minute.jsonl | internal | 2026-12-19T10:16 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/leakcheck.json | nightly | 2026-12-20T20:46 |  |
| manifests/lineage.json | nightly | 2026-12-20T20:46 |  |
| manifests/macro.jsonl | internal | 2026-12-21T03:00 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/market_context.json | live | 2026-12-21T03:00 |  |
| manifests/mf_history.jsonl | internal | 2026-12-20T20:47 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/mf_schemes.json | live | 2026-12-20T20:47 |  |
| manifests/missed_DATE.json | internal | 2026-12-20T21:30 | missed movers; reaches the Ask through the read model's learning section |
| manifests/notable_results.json | nightly | 2026-12-20T20:50 | read by india/readmodel.py (path built in code) |
| manifests/nse_holidays.json | live | 2026-12-20T23:44 |  |
| manifests/options_realism.json | internal | 2026-12-20T20:46 | research workfile behind the options line's realistic fills |
| manifests/others_DATE.json | internal | 2026-12-20T21:30 | the reference traders; reaches the Ask through the read model's learning section |
| manifests/pr_zip.jsonl | internal | 2026-12-19T02:38 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/premarket_chain.json | live | 2026-12-20T22:00 |  |
| manifests/premarket_gift.json | nightly | 2026-12-20T22:00 |  |
| manifests/premarket_inputs.json | internal | 2026-12-20T22:00 | input to the morning view's build |
| manifests/quotebook.json | live | 2026-12-21T03:00 |  |
| manifests/quotebook_names.json | live | 2026-12-21T03:00 |  |
| manifests/r2_verify.json | internal | 2026-12-21T02:47 | ops: backup check |
| manifests/results_html.jsonl | internal | 2026-12-21T02:37 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_index_integrated_v2.jsonl | internal | 2026-12-21T02:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/results_today.json | nightly | 2026-12-20T22:00 |  |
| manifests/sealed_access.jsonl | internal | 2026-12-21T05:21 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap.jsonl | internal | 2026-12-21T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sectormap_build.json | internal | 2026-12-21T02:41 | a build receipt |
| manifests/settle_vs_tradable.json | internal | 2026-12-20T20:45 | research workfile |
| manifests/sp1_fillcheck.json | internal | 2026-12-20T07:00 | a check only: the options line's paper fills beside the recorder's bid and ask (flag 306); never changes a score; records prelive/fillcheck_<date>.md is the report for Madhav |
| manifests/sp1_nightly_replay.json | internal | 2026-12-20T20:31 | ops: the options line's replay check |
| manifests/sp1_nightly_replay.jsonl | internal | 2026-12-20T20:31 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/sp1_open_check.jsonl | internal | 2026-12-18T20:34 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/surveillance_stale.json | live | 2026-12-21T02:41 |  |
| manifests/technicals.json | live | 2026-12-21T05:21 |  |
| manifests/thin_close.jsonl | live | 2026-12-17T19:14 |  |
| manifests/trials.json | live | 2026-12-21T03:00 |  |
| manifests/us_close.jsonl | nightly | 2026-12-20T21:00 |  |
| manifests/valuation.jsonl | internal | 2026-12-21T02:41 | an ingest or run log; the data it records reaches Ananta through the built tables |
| manifests/valuation_build.json | internal | 2026-12-21T02:41 | a build receipt |
| manifests/voice_check_history.jsonl | live | 2026-12-19T16:12 |  |
| manifests/voice_check_latest.json | live | 2026-12-19T16:12 |  |
| paper/account/benchmark.jsonl | live (daytime) | 2026-12-20T20:48 |  |
| paper/account/state.json | live (daytime) | 2026-12-20T20:48 |  |
| paper/account/view.json | live (daytime) | 2026-12-20T20:48 |  |
| paper/allocation_ledger.jsonl | internal | 2026-12-20T20:47 | the allocator's ledger (its view is what is read) |
| paper/allocation_view.json | live (daytime) | 2026-12-20T20:47 |  |
| paper/baseline.parquet | nightly | 2026-12-20T21:30 |  |
| paper/baseline_closed.parquet | internal | 2026-12-20T21:30 | research book workfile |
| paper/calls.jsonl | live | 2026-12-18T20:47 |  |
| paper/dayplans/DATE.json | live | 2026-12-20T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/decisions/DATE.json | live | 2026-12-18T21:30 |  |
| paper/decisions/DATE.universe.json | nightly | 2026-12-18T21:30 |  |
| paper/events.jsonl | live | 2026-12-18T21:30 |  |
| paper/factorbook/marks.jsonl | nightly | 2026-12-20T20:50 |  |
| paper/factorbook/state.json | nightly | 2026-12-20T20:50 |  |
| paper/factorbook/view.json | nightly | 2026-12-20T20:50 |  |
| paper/filter_slices.csv | nightly | 2026-12-20T21:30 |  |
| paper/forecasts.jsonl | nightly | 2026-12-20T22:06 |  |
| paper/gradesplit.json | internal | 2026-12-21T03:00 | the holding grade in two parts, shown only; its sentence reaches the Ask through the trials list |
| paper/lossreview/lossreview_DATE.json | live | 2026-12-20T21:30 | read by jarvis/india/ask.py (path built in code) |
| paper/lossreview/lossreview_DATE.md | internal | 2026-12-20T21:30 | the written loss review for Madhav; the Ask reads its JSON |
| paper/managed/audit.json | live | 2026-12-20T20:48 |  |
| paper/managed/audit_history.jsonl | internal | 2026-12-20T20:48 | the evening audit's day-by-day status (the latest audit.json is read by the Ask) |
| paper/managed/ledger.jsonl | live | 2026-12-20T20:48 |  |
| paper/managed/plans.jsonl | live | 2026-12-18T20:48 |  |
| paper/managed/score.json | live | 2026-12-20T20:48 |  |
| paper/managed/state.json | live | 2026-12-20T20:48 |  |
| paper/managed/twins.json | live | 2026-12-21T03:00 |  |
| paper/managed/view.json | live | 2026-12-20T20:48 |  |
| paper/marks.jsonl | live | 2026-12-20T21:30 |  |
| paper/morningview/DATE.json | live (daytime) | 2026-12-20T23:50 | read by jarvis/india/views.py (path built in code) |
| paper/morningview/latest.json | live (daytime) | 2026-12-20T23:50 |  |
| paper/news_read/DATE.json | internal | 2026-12-20T20:47 | the news model's daily read of movers: the record behind the news study |
| paper/news_read/log.jsonl | internal | 2026-12-20T20:47 | the news model's daily read of movers: the record behind the news study |
| paper/ohl1/DATE_scored.json | live | 2026-12-18T06:23 | read by jarvis/india/ask.py (path built in code) |
| paper/ohl1/DATE_scored.sha256 | internal | 2026-12-18T06:23 | a fingerprint file |
| paper/ohl1/DATE_signals.json | internal | 2026-12-20T23:45 | the line's signals and quotes as read at 10:15 IST, hashed; the scored file carries what is said |
| paper/ohl1/DATE_signals.sha256 | internal | 2026-12-20T23:45 | a fingerprint file |
| paper/ohl1/bars/DATE.json.gz | internal | 2026-12-18T06:23 | the day's five-minute bars the line was scored from |
| paper/ohl1/dry/DATE_dry_check.json | internal | 2026-12-14T13:30 | the dry run of 14 Dec, before the first session |
| paper/ohl1/dry/DATE_scored.json | internal | 2026-12-14T13:30 | the dry run of 14 Dec, before the first session |
| paper/ohl1/dry/DATE_scored.sha256 | internal | 2026-12-14T13:30 | a fingerprint file |
| paper/ohl1/dry/DATE_signals.json | internal | 2026-12-14T13:27 | the dry run of 14 Dec, before the first session |
| paper/ohl1/dry/DATE_signals.sha256 | internal | 2026-12-14T13:27 | a fingerprint file |
| paper/ohl1/dry/bars/DATE.json.gz | internal | 2026-12-14T13:30 | the dry run of 14 Dec, before the first session |
| paper/ohl1/dry/hashes.jsonl | internal | 2026-12-14T13:30 | the dry run of 14 Dec, before the first session |
| paper/ohl1/hashes.jsonl | internal | 2026-12-20T23:45 | the fingerprints of the line's files |
| paper/ohl1/summary.json | live | 2026-12-14T13:33 |  |
| paper/others_history.jsonl | feeds | 2026-12-20T21:30 | input to manifests/others_DATE.json (india.others) |
| paper/preopen/DATE.json | live | 2026-12-20T23:50 | read by jarvis/india/preopen.py (path built in code) |
| paper/reconstruction/DATE.json | live | 2026-12-20T21:30 | read by jarvis/india/ask.py (path built in code) |
| paper/reconstruction/decisions.jsonl | live | 2026-12-20T07:31 |  |
| paper/reconstruction/latest.json | live | 2026-12-20T21:30 |  |
| paper/rs_trial.json | live | 2026-12-20T21:30 |  |
| paper/rx1_trial.json | live | 2026-12-20T21:30 |  |
| paper/shadow/DATE.json | live | 2026-12-20T22:06 | read by jarvis/india/views.py (path built in code) |
| paper/shadow/ls1/.lock | internal | 2026-12-20T20:48 | LS1's file lock (one writer at a time) |
| paper/shadow/ls1/ai_evidence.jsonl | internal | 2026-12-20T20:30 | LS1-E: each announcement in which a watched company names AI, appended once with the time Ananta first saw it |
| paper/shadow/ls1/docs.json | internal | 2026-12-20T20:48 | LS1-E docs: the watched companies' investor presentations, press releases and call transcripts read since 16 Oct (AI, R&D and outlook lines) |
| paper/shadow/ls1/events.json | internal | 2026-12-20T20:48 | LS1-E: the watched companies' exchange announcements since 16 Oct sorted into kinds (records india/ls1events.py); the read model's lifesci_watch.events carries the totals and the newest |
| paper/shadow/ls1/results.json | internal | 2026-12-20T20:48 | LS1-R: each watched company's latest quarter read by the results playbook, with its suggestion to Madhav (words, never orders) |
| paper/shadow/ls1/rows.jsonl | internal | 2026-12-20T20:10 | LS1's sealed rows: each member's standing on the evening, the basket and the control; read through the read model |
| paper/shadow/ls1/score.json | internal | 2026-12-20T20:48 | LS1's summary (the read model's lifesci_watch section carries the same words) |
| paper/shadow/ls1/suggestion_score.json | internal | 2026-12-20T20:48 | LS1-R: the suggestions' record; nothing read before 20 are scored |
| paper/shadow/ls1/suggestion_scores.jsonl | internal | 2026-12-20T20:32 | LS1-R: each suggestion scored 20 sessions on against the Nifty Pharma |
| paper/shadow/ls1/suggestions.jsonl | internal | 2026-12-20T20:32 | LS1-R: one suggestion per company per quarter, written once with the close and the Nifty Pharma at the time |
| paper/shadow/sf1/.lock | internal | 2026-12-20T20:48 | SF1's file lock (one writer at a time) |
| paper/shadow/sf1/rows.jsonl | internal | 2026-12-18T20:48 | SF1's sealed forward rows: forecasts, not spoken before they are scored (flag 166) |
| paper/shadow/sf1/score.json | internal | 2026-12-20T20:48 | SF1's score: nothing is scored before the 20th session after 16 Nov and no verdict before 60 falling evenings; saying its clock in the Ask is an open item |
| paper/shadow/sf1/scores.jsonl | internal | 2026-12-18T20:48 | SF1's score rows, one per evening: no verdict before 60 falling evenings; saying its clock is flag 204 |
| paper/shadow/summary.json | live | 2026-12-21T03:00 |  |
| paper/sp1/book.json | live (daytime) | 2026-12-20T07:00 |  |
| paper/sp1/decisions.jsonl | live (daytime) | 2026-12-20T23:45 |  |
| paper/sp1/outcomes.jsonl | live | 2026-12-17T07:00 |  |
| paper/sp1/plans/DATE.json | live | 2026-12-20T21:01 |  |
| paper/sp1/work/score_outcomes.parquet | internal | 2026-12-20T07:00 | research book workfile |
| paper/state.json | live | 2026-12-20T21:30 |  |
| paper/teachers/forward_options.jsonl | live | 2026-12-18T20:42 | read by jarvis/india/views.py (path built in code) |
| paper/teachers/forward_options_summary.json | live | 2026-12-20T20:42 |  |
| paper/teachers/live_signals.parquet | internal | 2026-12-20T20:42 | research book workfile |
| paper/teachers/live_summary.json | live | 2026-12-20T20:42 |  |
| readmodel/DATE.json | internal | 2026-12-21T03:00 | the read model itself |
| readmodel/latest.json | live | 2026-12-21T03:00 |  |
| reports/DATE.md | internal | 2026-12-20T21:30 | a written report for Madhav (the morning review page) |
| reports/ai_costs.jsonl | live | 2026-12-20T23:27 |  |
| reports/ask_guard.jsonl | live | 2026-12-19T16:11 |  |
| reports/ask_timing.jsonl | live | 2026-12-19T16:11 |  |
| reports/managed_audit_DATE.md | internal | 2026-12-20T20:48 | a written report for Madhav (the morning review page) |
| reports/portfolio_DATE.md | internal | 2026-12-20T20:46 | a written report for Madhav (the morning review page) |
