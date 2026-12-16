# Market Mind Bot — Synthetic Research Candidate

Based on itrimble's contribution in project-neuralex PR #17,
with additional synthetic-data restrictions, lifecycle protection,
and recovery validation.

## Supported operation

- Local deterministic simulation only.
- 17 approved synthetic stock datasets.
- Moving-average and nearest-neighbor strategies.
- Virtual capital, simulated fills, fees and slippage.
- Persistent replay state and reconciled recovery.
- Automatic pause on reopening an unfinished replay.
- Graceful shutdown.
- SHA-256 verification of approved dataset content.
- Rejection of modified prices, timestamps and unknown datasets.

## Disabled automated functionality

- Live market-data connections.
- Imported CSV data in the automated bot.
- External AI providers and model execution.
- Brokerage connections and actual broker orders.

The separate manual practice simulator retains CSV import.
The operator remains responsible for the rights to any imported data.

Historical descriptions of connected adapters are not instructions
or authorization to activate them in this candidate.

## Running a synthetic experiment

Build the reviewed source locally using an installed Go toolchain.

Open the desktop application and select Trading bot.
Choose Sample stocks and one of the two deterministic strategies.

The first 20 observations are warm-up data. Up to 100 subsequent
observations are used for simulated decisions and fills.
A drawdown-triggered exit may finish a run earlier.

An unfinished run reopens paused. Review its saved position
before resuming.

Do not use older contributor binaries as builds of this candidate.

## Risk and evidence

A drawdown threshold is not a guaranteed maximum loss.
Execution gaps can cause simulated losses beyond the threshold.

Synthetic results do not establish empirical profitability,
market-data permissions or readiness for real-money trading.

## Windows validation — December 16, 2026, Central Time

Owner-reported isolated acceptance results:

- 32 native tests passed; zero failures.
- Two POSIX-specific tests skipped on Windows.
- Desktop and portable WebAssembly builds passed.
- All 17 approved datasets passed portable browser acceptance.
- Modified dataset and saved-run rejection passed.
- Persistent desktop recovery passed.
- Safety-triggered exit and final position reconciliation passed.
- Graceful desktop shutdown passed.
- Production systems were not modified.

These results apply to the tested candidate and environment.
Other platforms and full repository CI remain subject to review.

## Contributor and third-party materials

Original contribution:
https://github.com/Jefferiah1221/project-neuralex/pull/17

Existing third-party notices are retained in web/THIRD-PARTY.txt.