# Portfolio Close — daily episode runbook

Produces one episode per market-open day: a ~14 min two-host podcast (Maya = af_heart, Dan = am_michael, offline Kokoro TTS) PLUS the written report (HTML + PDF). The package ALWAYS has all three: MP3, PDF, HTML. Published to the Claude PCC (this repo) as a "Podcast" entry; also delivered to James in chat.

**This repo is PUBLIC (GitHub Pages).** Never commit holdings files, raw quotes, account numbers or anything outside the episode's three files + the one `reports` entry. Holdings come from the PRIVATE repo `jcwilbur08/Portfolio-Summary` (read-only via add_repo).

## Hard rules
- Claude PCC only. Never touch the OpenAI PCC / Muse Dashboard: no changes to `Portfolio-Summary`, `podcast.json`, `podcasts/`, `dashboard-live.html`, `research.json`, or any other report entry. Only add files `Portfolio_Close_<date>.{html,pdf,mp3}` and one entry at the top of `reports` in `index.html`.
- We are the senior analyst, James is the portfolio manager. Pure growth mandate, $80K/yr pension, ~10-year horizon.
- Present OPTIONS and TRADE-OFFS for cash; never a single "buy this" recommendation. Always include a counter-argument. Include "we are not financial advisors; returns are not guaranteed" in the script close and the report footer (builder adds the footer).
- Hedge any price-move cause you could not confirm in a source ("no confirmed trigger"). Flag unpriced funds (carried at cost).
- Framework: 6–8% soft position cap, 8% = trim REVIEW not a sale; size the AI-infrastructure cluster in aggregate; close the VXUS (10%) / AVUV (5%) gap before new individual adds (2/3 VXUS : 1/3 AVUV); hold winners, don't trim compounders for macro reasons; GEV buy-on-weakness below ~$900; ASML prior add range high-$1,300s to low-$1,400s. Re-check these against the latest project docs/memory if available.
- Voice: direct, outcome-focused. No filler.
- Cold open: do NOT recite the analyst / portfolio-manager relationship ("you're the portfolio manager, we're the analysts") in the script, even though examples/2026-12-14 does. Greet, give the date, preview the agenda, go. (James's standing preference, Dec 23, 2026.)

## 0. Is the market open today? (stop early if not)
NYSE 2027 closures: Jan 1, Jan 18, Feb 15, Mar 26, May 31, Jun 18 (observed), Jul 5 (observed), Sep 6, Nov 25, Dec 24 (observed). 2026: Dec 25. Early close (1 pm ET): day after Thanksgiving, Dec 24 when open. Also verify with data: Robinhood `get_index_quotes` SPX must show today's session; if the market was closed, say so in one line and STOP (no episode, no commit).

## 1. Setup (fresh container each run)
```
pip install --break-system-packages kokoro-onnx soundfile num2words numpy playwright   # skip what is present
python -m playwright install chromium      # if browsers missing
sh podcast-pipeline/fetch_models.sh ~/kokoro-models      # ~350 MB, GitHub release
which ffmpeg
```
**Voice engine:** if env var `GOOGLE_TTS_API_KEY` is set, `render_audio.py` uses Google Cloud Text-to-Speech (Chirp 3 HD: Maya = en-US-Chirp3-HD-Aoede, Dan = en-US-Chirp3-HD-Orus, set in `config.json` `google_voices`; free tier 1M chars/month, an episode is ~12K). If the key is missing or ANY Google call fails, it falls back to offline Kokoro for the whole episode (voices are never mixed); the Kokoro model download above is only needed for that fallback, but do it anyway so the fallback works. The engine used is written to `EP/engine.txt`: say which one was used in the final message, and if it fell back, say so plainly. Never write the key to a file, the repo or the report.
In `sources.html` the last bullet must name the engine actually used (`engine.txt`): "Google Cloud Text-to-Speech (Chirp 3 HD, two synthetic voices, Maya and Dan)" or "an offline text-to-speech model (Kokoro, two synthetic voices, Maya and Dan)".
Clone the PCC repo with push access (add_repo jcwilbur08/jcwilbur08.github.io access=push), then `git pull --rebase` before editing: other automated processes push to `main` constantly. Attach `jcwilbur08/Portfolio-Summary` read-only for holdings: `agent-state/portfolio/holdings.json` (use the latest; report its `generated_at`/designated version in `episode.json` "basis"; if cash or positions look changed vs. last episode, say so).

## 2. Data → `EP/quotes.json`
`EP` = a scratch dir like `~/ep/YYYY-MM-DD` (NOT in the repo). Robinhood MCP (load schemas via ToolSearch first):
- `get_equity_quotes` in batches ≤20 symbols for every ticker in holdings (except CASH and mutual funds that return nothing) plus benchmarks SPY QQQ IWM TLT GLD USO SMH XLE XLF XLK. Use `last_trade_price` at the 4:00 pm ET regular-session close (21:00Z in winter / 20:00Z in summer; use the print at 3:59:59 pm ET) and `adjusted_previous_close` for yesterday.
- Write `{"Q": {"TICKER": [prev_close, close], ...}, "BM": {...}}`. Include VFFSX if you can price it (Alpha Vantage GLOBAL_QUOTE; rate-limited, last NAV is fine and must be labelled). Anything missing from Q is carried at cost automatically (TLXIX, FSMDX, FSSNX historically) and listed under limits.
- Index levels/% (S&P, Dow, Nasdaq Composite): Robinhood `get_index_quotes` (SPX, NDX, VIX work; DJI not found) + Associated Press close report via WebSearch/WebFetch. Put them in `episode.json` `index_rows`.
- Treasury yields/oil/gold: Alpha Vantage TREASURY_YIELD, WTI, GOLD_SILVER_SPOT (may be rate-limited; otherwise AP).
- Why stocks moved: AP "Stock market today", Benzinga, company news, after-hours earnings. Research each of the 5–8 biggest $ movers in the book. Earnings in the next 5 trading days for held names: Robinhood `get_earnings_calendar`. Economic calendar for tomorrow/this week via WebSearch. Friday episodes add a week-ahead segment; Mondays add the week's calendar.

## 3. Write the episode (all in `EP/`)
- `script.json`: `{"show":"Portfolio Close","segments":[[title,[["Maya",text],["Dan",text],...]],...]}`. 35–40 lines, ~14 min. Segments: cold open (state date + market in one line); your book today; (names/event of the day); putting cash to work (paths A framework / B individual names / C wait, with a counter-argument); the broader market and what moved it; ahead; what to monitor; close with the disclaimer. Write for the ear: numbers in words ("one point two percent", "high thirteen hundreds"), no tickers that sound odd (the prep spells tickers letter by letter; add pronunciations to `config.json` "pron" for odd names), no "1,300s". Don't read tables aloud.
- `narrative.html`: report body (h2 sections) from "Executive summary" through "What to monitor next". Use tokens, never hand-typed computed numbers: `{{TABLE_DETRACTORS}} {{TABLE_CONTRIBUTORS}} {{TABLE_AI}} {{TABLE_BENCH}}`; scalars `{{DAY_PCT}} {{DAY_PCT_ABS}} {{DAY_MONEY}} {{T0_M}} {{TOT_M}} {{CASH}} {{CASH_PCT}} {{FIN_PCT}} {{FIN_D}} {{AI_K}} {{AI_PCT}} {{UNPRICED}} {{VX_VAL}} {{AV_VAL}} {{VX_W}} {{AV_W}} {{VX_ADD}} {{AV_ADD}} {{VX_ADD_W}} {{AV_ADD_W}} {{VX_GAP_LO}} {{VX_GAP_HI}} {{AV_GAP_LO}} {{AV_GAP_HI}} {{GAP_LO_K}} {{GAP_HI_K}}`; per-ticker `{{W:AMZN}} {{PX:GEV}} {{PX0:ASML}} {{PCT:VXUS}} {{VC:AVUV}}`. Hand-typed numbers (e.g. dollar moves in prose, earnings figures) must be checked against `quotes.json` / sources. Required sections: exec summary (bullets), market scorecard (`{{TABLE_BENCH}}` + caveats), holdings today, any after-hours/earnings table, cash options table + counter-argument callout (`<div class="callout">`), concentration flags, calendar ahead, what to monitor.
- `sources.html`: `<ul class="small">` of holdings basis, price sources, news links, and **limits** (unpriced funds, unconfirmed causes, tools that failed).
- `episode.json`: `show, date_iso (YYYY-MM-DD), date_long, file_stem ("Portfolio_Close_<date_iso>"), title, title_short (shown in the PCC list, ends with "(Mon D)"), dek, basis, duration_label, index_rows [[name, level, "-1.2%"],...]`. See `examples/2026-12-14/` for a complete reference episode.

## 4. Build
```
export KOKORO_DIR=~/kokoro-models WAV_CACHE=~/wavh
python podcast-pipeline/render_audio.py EP            # ~10–25 min; do NOT run other heavy jobs at the same time
python podcast-pipeline/build_report.py EP HOLDINGS_JSON --embed
```
Outputs: `episode.mp3` (96k, for James), `episode_web.mp3` (48k, for the site), `report.html` (relative audio src), `report.pdf`, `report_embedded.html` (audio embedded, for James in chat).
Verify: mp3 duration 12–16 min, mean level ≈ −17 dB, no silences > 2 s (ffmpeg silencedetect); render PDF pages to PNG and LOOK at them (cover/table header backgrounds present, no cut-off tables); grep the report for `{{` (unfilled tokens) and `nan`; recompute 2–3 numbers by hand.

## 5. Publish to the Claude PCC
```
cd <pcc clone> && git pull --rebase origin main
python podcast-pipeline/update_pcc.py EP <pcc clone>      # copies 3 files, adds ONE reports entry (idempotent), prunes audio older than 30 episodes
```
Test with Playwright: open index.html, `switchTab('reports', …)`, `filterReports('podcast', Podcasts button)` → today's episode appears, no JS errors. Then `git add` ONLY `Portfolio_Close_<date>.*`, `index.html`, and any pruned files; commit "Add Portfolio Close podcast episode (<date>)"; `git pull --rebase origin main`; `git push origin main`. Retry rebase+push once if rejected.

## 6. Deliver to James (always)
SendUserFile: `episode.mp3` (name `Portfolio Close <date>.mp3`), `report.pdf` (`Portfolio Close <date>.pdf`), `report_embedded.html` (`Portfolio Close <date>.html`). File names: letters, digits, spaces, `. _ -` only. Then 3–5 sentences: the day in one line, your book's move, the cash options in one line, anything flagged, that it is published in the Claude PCC Podcasts filter, and "not financial advice; returns aren't guaranteed". Mention failures plainly (data gaps, unpriced funds, push problems).
