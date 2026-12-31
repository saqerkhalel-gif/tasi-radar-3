# Data quality

{
  "configured_universe": 254,
  "fetched": 254,
  "latest_valid": 236,
  "historical_vendor_window_eligible": 0,
  "independently_validated_historical": 0,
  "historical_backtest_eligible": 0,
  "signal_eligible": 0,
  "published_raw_bar_valid": 0,
  "independent_current_bar_matched": 0,
  "execution_bar_verifiable": 0,
  "quarantined": 238
}

Whole historical independent coverage remains0. Published latest validity, causal historical screening, point-in-time decision vintage, signal eligibility and independently executable raw bars are separate denominators. Look-ahead adjusted history is not replayed as new evidence. Current raw bars and candidate source windows are content-addressed objects; past predictions are never rescaled on revisions.

{
  "decision_feed": "Yahoo via production yfinance auto-adjusted; archived vintage only; no claim of historical PIT availability",
  "execution_feed": {
    "provider": "Yahoo Finance",
    "status": "RAW_DOWNLOAD_COMPLETED",
    "fetched_utc": "2026-12-31T21:11:15.346340+00:00",
    "basis": "published raw OHLCV, no auto adjustment/repair",
    "stock_raw_fetch_success": 253
  },
  "independent_probes": [
    {
      "source": "Saudi Exchange historical reports",
      "url": "https://www.saudiexchange.sa/wps/portal/saudiexchange/newsandreports/reports-publications/historical-reports",
      "http_status": 403,
      "response_sha256": "9cf8875f9e76844cbf0bac29ca385255fe7f04f06f28a5c2b0aebfa8b8638c7b",
      "status": "access_denied",
      "stock_ohlcv_coverage_count": 0,
      "access_wall_bypassed": false
    },
    {
      "source": "Saudi Exchange market watch",
      "url": "https://www.saudiexchange.sa/wps/portal/saudiexchange/ourmarkets/main-market-watch",
      "http_status": 403,
      "response_sha256": "65bc0a7db2333da97a7310303cf4e715a5b4668b93e0ee97b2b79a4a853e8ff6",
      "status": "access_denied",
      "stock_ohlcv_coverage_count": 0,
      "access_wall_bypassed": false
    },
    {
      "source": "Mubasher public stock page",
      "url": "https://www.mubasher.info/markets/TDWL/stocks/7200/",
      "http_status": 403,
      "response_sha256": "476110468be381dae0c942cdea6c7f54a2b9c8f5a58018082a5d58293472e231",
      "status": "access_denied",
      "stock_ohlcv_coverage_count": 0,
      "access_wall_bypassed": false
    },
    {
      "source": "Stooq TASI CSV",
      "url": "https://stooq.com/q/d/l/?s=%5Etasi&i=d&d1=20250501&d2=20261022",
      "http_status": 200,
      "response_sha256": "863f4a8a336b1e77ea950770afdc8cbd753f1aa0b15789077aa0591b3fa34af3",
      "status": "no_validated_machine_readable_index_history",
      "reason": "",
      "observed_overlap_sessions": 0,
      "stock_ohlcv_coverage_count": 0,
      "access_wall_bypassed": false
    }
  ],
  "independent_references_accepted": 0,
  "rights": "Yahoo personal/research-only notice: https://ranaroussi.github.io/yfinance/ ; no source wall/403/paywall/rate-limit bypass. Public quote page does not establish a licensed historical feed. Saudi Exchange public historical/market-watch and Mubasher/Stooq probes report actual coverage, not assumed entitlement. Twelve Data XSAU paid entitlement is not a verified free alternative.",
  "limits": "One bounded Yahoo batch (internal4 threads,240s timeout); four public probes20s each, no retry on denied access; no paid data. Complete raw download hashes retained, current raw bars sealed; full inputs in artifact90days.",
  "corporate_actions": "Raw dividends/splits and factor changes inspected; full rights/capital-action/PIT vintages unavailable; active position freezes on an action/revision."
}

Market-wide zero-volume dates:
[
  {
    "date": "2025-09-25",
    "observed": 247,
    "zero_volume": 247
  },
  {
    "date": "2026-05-04",
    "observed": 252,
    "zero_volume": 252
  },
  {
    "date": "2026-08-16",
    "observed": 253,
    "zero_volume": 252
  }
]
