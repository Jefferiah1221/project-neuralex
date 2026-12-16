> **Synthetic-only integration candidate (PR #17 follow-up).** The automatic bot permits sample-labelled replay and deterministic strategies only. Connected sources, imported bot CSV, and all model execution are disabled; the connected adapter code and historical documentation below are retained for review, not enabled instructions. Do not use the contributor's earlier published binaries as builds of this candidate. The separate manual simulator retains local CSV import; data rights remain the operator's responsibility. Sample-labelled bars are not independently authenticated as synthetic. Native Windows and full regression tests remain required before deployment.

# Market Mind Bot

Practice on your laptop with simulated cash. The bot watches prices, makes a decision, fills orders on the next close and records the outcome. The Portfolio tab is for manual trades. Each has its own cash and history. There is no brokerage order route.

## Start a bot in under a minute

1. **Windows** — Download x64 for most PCs or ARM64 for a Windows on Arm laptop. Choose **Extract All** and double-click **Market Mind Bot.exe**. **Mac** — Unzip and double-click **Market Mind Bot.app**. No installer is needed.
2. The app opens the portfolio in your browser. Select **Trading bot** in the top bar or **Bot** at the bottom on a narrow screen. You can [go straight to the bot](http://127.0.0.1:17827/#bot) while the app runs.
3. For the first run leave **Sample stocks** and **Moving averages** selected. Choose **Start bot**. It will run through 100 price changes in about 20 seconds. **Fast replay** skips the animation. Sample prices are invented.
4. Watch the **Balance** and **Price** charts. Select any entry in **Trade log** for the decision price, later fill, fee and cash movement. **All bars** shows decisions even if the bot stayed in cash. **Export run** saves the full run as JSON.
5. Choose **New run** to change strategies. For real prices with no API key, choose **BTC/USD · replay**, review the Kraken connection, check the box and start. For new prices as they arrive, choose **BTC/USD · live**. Allow a full minute or two for the next close. A bot can stay in cash for an entire test.

**Stop safely.** Use **Pause bot** to freeze a run. This keeps any position open. Choose **End run** while paused to close it at the next eligible price. Live mode needs a fresh close to finish. Wait for the end status and check the cash balance. The app keeps running when you close a browser tab. To stop the desktop app use **Settings → Quit Market Mind**. After reopening, an unfinished run starts paused.

**If the operating system blocks the app**, double-click **Market-Mind-Offline.html** instead. The Mac test app has an ad hoc signature. The Windows files have no publisher signature. The offline file runs the same trading logic with sample stocks or your CSV. It needs a modern browser with WebAssembly and local storage. Keep its tab open during replay. It uses neither a desktop server nor paid services. No need to change security settings.

## Pick a price source

| Price source | What the bot sees | Strategies |
| --- | --- | --- |
| Sample stocks | 120 invented daily closes | All on desktop. Two built-in choices offline. |
| Import CSV | A single price history you are allowed to use | Same as sample stocks |
| BTC/USD · replay | Up to 260 completed one-minute closes from Kraken | Moving averages, Pattern model, Local language model |
| BTC/USD · live | Completed one-minute Kraken prices while the desktop app runs | Same as BTC replay |
| US stocks · live | Completed IEX minute closes through Alpaca, when fresh | Moving averages and Pattern model |

[Kraken’s OHLC feed](https://docs.kraken.com/api-reference/market-data/get-ohlc-data) includes a forming candle. The bot discards it. BTC is an optional way to test the connection outside stock market hours. The stock choice requires access to [Alpaca’s market data API](https://docs.alpaca.markets/us/reference/stockbarsingle-1). Use paper account credentials in the desktop process environment, `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY`. Keep them outside the app, notes and CSV. The app only reads prices. Check your feed license for the intended use. IEX prices may differ from other venues.

Live prices older than 90 seconds stop the run for review. Sleep, a market closure or a missed minute can introduce a gap. Resuming marks positions at the new price and skips any fill that would have happened while unattended. The bot uses recorded closes and does not reconstruct missed prices. A live run holds at most 5,000 bars including warm-up.

**For CSV**, select **Import CSV** and download the sample in the setup view. Include 22 to 5,000 rows of completed prices up to 1.5 MB, oldest first. Use a ticker in the filename such as `XYZ.csv`. The first five columns must be in this order. This excerpt illustrates the format.

```csv
date,open,high,low,close
2026-01-05,10,11,9,10.50
2026-01-06,10.50,11,10,10.75
```

Use positive USD prices with up to two decimal places. UTC timestamps such as `2026-01-05T14:30:00Z` also work. The bot takes just the close. Importing a CSV in **Paper trading** opens a separate, manual replay.

## Choose the decision maker

- **Moving averages** holds one position while the most recent five closes average more than the last twenty. At or below that level, it moves to cash.
- **Pattern model** compares one-, three- and five-bar returns with past observations of known outcomes. At least four of the seven nearest matches must beat estimated round-trip costs. Both built-in strategies work offline.
- **Local language model** needs a running Chat Completions endpoint on the same computer. The default is `http://127.0.0.1:18150/v1/chat/completions` with `halogen-qwen4-35b-a3b`. Set `MARKET_MIND_MODEL` and `MARKET_MIND_MODEL_PORT` in the app environment for another compatible local service. The app sends no API key. Check where your endpoint routes data. Choose up to 12 reviews. A live model run asks at most once per minute and exits on the next eligible close after the scheduled reviews.
- **Codex CLI** uses a separately installed `codex` or `codex.exe` with ChatGPT sign-in. It runs [Codex in non-interactive mode](https://developers.openai.com/codex/noninteractive/) in a temporary directory with read-only access and a required response schema. It ignores user configuration for that review.
- **Gemini · Antigravity** uses the separately installed, signed-in [Google Antigravity CLI](https://antigravity.google/docs/cli/headless/), `agy` or `agy.exe`. [Google changed consumer access to the older Gemini CLI](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals). The default is `gemini-4-hydrogen-medium`. Use `agy models` to check availability. To change it, set `MARKET_MIND_GEMINI_MODEL` to an available Gemini slug. The app requests per-session tool denials and rejects a tool step. Check the CLI account, saved conversation settings, plugins, hooks, quota and paid overages before opting in.

The desktop app must be able to find the CLI in its executable search path. Each cloud choice allows one to three reviews of a sample or authorized CSV replay. Connections require confirmation. Reviews may use subscription allowances or credits under your provider settings. No model is bundled with the app. The cloud adapters have been exercised with test replies. A successful signed-in session still needs verification on the target laptop.

For model reviews, the app sends a fixed instruction, the last 20 closes formatted in USD, whether a position is held, estimated fee and slippage rates, and the review interval. The app omits the ticker, account balance, personal notes and future prices. Each CLI may add its own context. Reviews are spaced across a replay and the previous target stays in force between them. Only a cash or long target and a brief reason are accepted. A timed-out, invalid or missing decision pauses the run. Failed or cancelled attempts count. The app never substitutes a different strategy after a failure. Provider text can be wrong. Earlier runs sent prices in integer cents and their comments may quote those units. Read the ledger for exact prices and fills. Slippage cost is the total difference across all units in a fill.

## Does it cover its costs?

Open **Cash & limits** before starting. Defaults are $5,000 in paper cash, a $500 entry, a $50 peak-to-balance stop, a $0.50 fee per fill and five basis points of adverse slippage per side. Those are adjustable assumptions. Use **Extra cost for this run** to allocate subscriptions and other expenses to a test. Leaving it at zero excludes those expenses.

- After 20 initial prices the bot uses only completed bars. A new target fills at the following close. Entry size is capped at 20% of starting cash. It can hold one long position or cash, with no borrowing or short sales.
- A $500 round trip at a flat price costs about $1.50 at the defaults. An unchanged target does not generate a fresh order. Accounting uses cents and millionths of a unit. Gaps can push a loss past the drawdown limit.
- **After costs** compares the selected strategy with buying and holding the same entry size and, when different, the 5/20 rule. All accounts use the same prices, fees and slippage. They exit together on the last replay close, when the bot ends, or at the next eligible close after its drawdown stop. The bot's stop sets the shared test window.
- **Net result** deducts the extra run cost once from the bot's result. The chart shows equity before that extra cost. To justify a subscription, compare the net result with zero and with the matched alternatives across new, non-overlapping periods. Keep losing runs too. The manual **Strategy Lab** accepts your own monthly estimates.

These are simulated closing-price fills. Open positions exclude future exit costs. The simulation omits spreads beyond the chosen slippage, order queues, liquidity limits, partial fills, taxes, dividends and corporate actions. Paper outcomes cannot establish future profit.

## Chart in TradingView

Open **Pine chart** to copy or save the included Pine v6 indicator. You can also open `Market-Mind-5-20.pine` from the ZIP. Paste it in TradingView's Pine Editor and select **Add to chart**. Match the feed and time frame for a visual check. The triangles mark a change on a [confirmed bar](https://www.tradingview.com/pine-script-docs/concepts/bar-states/). The bot simulates a fill one close later. This is an independent 5/20 reference. The original Market Mind script was unavailable for comparison.

Keep [TradingView MCP](https://www.tradingview.com/mcp/docs/) in a separate interactive charting session. For an optional Codex connection, merge the following table into your own configuration and authorize TradingView through its sign-in page. Each person authorizes their own account. This app makes no changes to your configuration.

```toml
[mcp_servers.tradingview]
url = "https://mcp.tradingview.com/mcp"
enabled_tools = ["search_pine_scripts", "get_pine_script_info", "validate_pine_script"]
default_tools_approval_mode = "prompt"
```

The bot never consumes TradingView chart data, alerts or MCP results. [TradingView's policies](https://www.tradingview.com/policies/) restrict automated use. Use the separate feed options above.

## Keep your accounts separate

The app listens on this device at `127.0.0.1:17827`. Desktop accounts live under `~/Library/Application Support/Market Mind Bot/` on Mac and `%LOCALAPPDATA%\Market Mind Bot\` on Windows. The manual portfolio uses `account.json`. The separate bot uses `paper-bot.json`. Each laptop and operating system login has its own files. The earlier Market Mind app keeps its original directory and port.

Use **Settings → Backup and restore** to move a manual account from the earlier app or another computer. For the bot, **Export run** saves a readable JSON ledger for analysis. A new run replaces the detailed ledger and keeps the last 12 summaries. Export before replacing it. A run export is for analysis only. To preserve a desktop bot for recovery, quit the app and back up the original `paper-bot.json` privately. The offline file uses browser storage. Keep it in one place and use one browser profile. Clearing storage can remove that history. Backups and exports are unencrypted.

## Build from source

Go 1.24 or later is required. Use the same Go release for the WebAssembly and its runtime. Node is needed for JavaScript tests. Playwright is a development dependency for browser checks. No development tools are required for the shipped desktop apps or HTML.

```sh
go test . ./internal/...
go vet . ./internal/...
node --test tests/*.test.cjs
go run .
```

Use `sh scripts/build.sh out` for the standalone hosts and WebAssembly. Then, on a Mac, use `python3 scripts/package.py packages --binaries out` for the universal app and ZIPs. Any platform with Python 3.10+ can package just the HTML with `python3 scripts/package.py portable --binaries out --offline-only`. Use an empty destination. Optional Windows icon resources can be compiled from `desktop-assets/marketmind.rc` before the Go build.

For browser tests, set `MARKET_MIND_HOME` to a fresh test directory, `MARKET_MIND_PORT` to a free loopback port and `MARKET_MIND_NO_OPEN=1`. Run `node tests/bot.cjs http://127.0.0.1:17850/` first and then `node tests/browser.cjs http://127.0.0.1:17850/` using your chosen port. Flags include `--mobile`, `--firefox` and `--webkit`. Each full pass needs a new profile. Keep tests away from normal user accounts.
