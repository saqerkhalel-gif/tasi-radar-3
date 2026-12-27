# Early Watch research lane (27 Dec 2026)

No strategy is promoted. The production scanner, entry/stop/target rules, protected strategy versions and prospective event history remain untouched. The independent read-only workflow consumes the authenticated successful daily scanner artifact and exports a dated ranked research watch (not an entry/alert), comparisons, and review cases. It does not send funds, orders or external alerts. It is automatically triggered by a successful main scanner run. Manual runs are retrospective, not prospective evidence. Artifacts retain for 90 days; retain their run IDs and hashes when assessing results.

The three equal-budget methods are relative strength, volume only, and a fixed composite of relative strength, recent acceleration, prior-volume ratio, contraction, and close strength. Each takes at most five daily picks with per-symbol 20-session cooldown. All selections precede outcomes; there must be 31 consecutive valid stock sessions, synchronized benchmark for 21, positive volume, no unexplained >25% jump, minimum prior median daily turnover SAR 1m (approximate adjusted-price turnover), and five-day gain at most 8%. Outcomes use a complete exact 20-session window, no filling or deletion. A +8%/+10% high excursion is not an execution claim. A separate standardized test uses the next open, fixed +10% target/-5% stop, stop first on ambiguity, gap stops, and 20.5/30.5 bps per side base/stress. This is not a portfolio or chart-resistance backtest. Both unknown outcomes and all variants are disclosed.

Authenticated source [daily run 51659213255](https://github.com/saqerkhalel-gif/tasi-radar-3/actions/runs/51659213255), 24 Dec 2026, actual artifact SHA-256 verified. The full 254-stock archived input was processed; 42,663 eligible stock-session observations, 613 deduplicated historical >=10% high-excursion reviews. None of the three ranking methods had positive historical net expectancy. The later post-21-Oct slice has no fully observed 20-session outcomes under the strict quality gate, and the latest research watch is empty. This illustrates the data issue, not a 0% win rate or reason to weaken execution rules. `results_20261224.json` stores the repeatable summary and exact provenance. The source remains one unofficial adjusted-price vendor and a fixed contemporary universe; outcomes are descriptive, not independent or forward results.

## Dated events

The event case study consumes explicitly time-stamped official Saudi Exchange disclosures; it selects the first closing bar after publication and computes 1/5/20-session close-to-close and excess vs TASI if valid. Two official Petro Rabigh disclosures (15 Feb and 30 Mar) are in `events_seed.json`; they demonstrate catalyst timing, not a comprehensive event feed or causation. The 15 Feb approval was followed by a negative five-session return even though the subsequent 20-session return was positive. A positive catalyst is not automatically a timely entry. A fully independent OHLCV reference and systematic timestamped disclosure ingest are still necessary.

## Reproduce

`python -m early_watch.rank --snapshot daily_snapshot --source-info source_run.json --output early_watch_output`

Only research observations are written. Existing phase6 registration and historical hashes are untouched.
