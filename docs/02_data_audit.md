# Step 2 — Data audit

All numbers below were computed by `code/01_data_audit.py` and are stored in
`output/01_data_audit.json`. No analysis conclusions are drawn in this step;
this document only establishes what the data is, what is wrong with it, and
how the corridor is defined for Steps 3–5.

## Source and licence

- Dataset: [pjay-in/indian-railways-delays](https://huggingface.co/datasets/pjay-in/indian-railways-delays)
  on Hugging Face, licence **CC-BY-4.0** (attribution: pjay-in; upstream
  running-status data from NTES, Indian Railways' National Train Enquiry
  System, as described on the dataset card).
- Config used: **`2026-10-10_`** (the default config, files under `data/`).
  This config is collected from NTES and includes `arrival_reported`,
  `departure_reported`, `run_quality` and `status`, plus actual departure
  times at intermediate stops.
- Config not used: `2025-02-08_2026-02-07`, converted from a Kaggle dataset.
  It has no reported flags and intermediate stops have an actual arrival but
  no actual departure, so dwell time and departure delay — the core of the
  "delay created vs inherited" question — cannot be measured from it.
  The NTES config is therefore the only one that can answer Question 1.

## Sample period and files

One complete month, defined by **`start_date` in November 2026**
(2026-11-01 to 2026-11-30).

A run is filed in the daily parquet for the day it finishes/is published, not
the day it starts: each daily file contains runs starting up to 3 days
earlier. A complete November start-date cohort therefore needs the daily
files **2026-11-01 through 2026-12-03** (33 files, 52.15 MB total), filtered
to November starts. That filter excludes 478,441 spill-over rows (late-October
starts in early-November files, early-December starts in December files).

Raw files live in `data/raw/` and are gitignored — they are never committed.
November 2026 was chosen because it is the most recent complete month in the
dataset at audit time (27 Dec 2026) and every daily file for it exists.
(October 2026, by contrast, is missing 2026-10-26 and 2026-10-27.)

## Headline numbers (November 2026 starts)

| Measure | Value |
|---|---|
| Stop rows | 4,742,232 |
| Train runs (train_number + start_date) | 249,511 |
| Distinct trains | 10,860 |
| Start dates | 2026-11-01 to 2026-11-30 |
| Duplicate stop rows (train + start_date + seq) | 0 |
| Stops per run: median / mean / p90 / max | 17 / 19.01 / 33 / 119 |
| Completed runs | 237,135 (95.04%) |

Run status: completed 237,135; cancelled 3,719; incomplete 3,562;
partially_cancelled 3,115; not_started 1,487; diverted 493.

Largest train categories by runs: SUB 78,832; MEMU 40,911; MEX 40,192;
PAS 34,423; SUF 21,107; DMU 16,726; TOD 4,937; VNDB 4,018; EMU 2,549;
JSH 1,471; SHT 1,139; RAJ 858. (21 category codes in total; the corridor
subset below is mostly long-distance categories, not suburban.)

## Columns and missing values

16 columns: `train_number`, `train_name`, `category`, `start_date`,
`status`, `seq`, `station_code`, `scheduled_arrival`,
`scheduled_departure`, `actual_arrival`, `actual_departure`,
`arrival_reported`, `departure_reported`, `arrival_delay_min`,
`departure_delay_min`, `run_quality`. Timestamps are timezone-aware
(UTC+05:30, IST). Station codes only — the dataset has no station names.

Missing % per column: identifiers, dates, status, seq, station and
`run_quality` are 0% missing. `scheduled_arrival` and `scheduled_departure`
are each 5.27% missing, which is structural (see below).
`actual_arrival` 35.283%, `actual_departure` 35.200%,
`arrival_delay_min` 35.290%, `departure_delay_min` 35.208% missing.
`arrival_reported` / `departure_reported` are 0.011% missing (500 rows).

Null pattern by stop position confirms the structure:

| Position | sched. arrival null | sched. departure null | actual arrival null | actual departure null |
|---|---|---|---|---|
| Origin | 100% | 0% | 99.995% | 3.927% |
| Middle | 0.006% | 0.010% | 33.303% | 33.232% |
| Destination | 0.074% | 100% | 4.239% | 99.943% |

So an origin has no arrival and a destination has no departure, as expected.
The real gap is the middle: about a third of intermediate stops have no
actual time. That lines up with the reported flags — only 64.688% of rows
have `arrival_reported = True` and 64.770% have `departure_reported = True`.
Where a time was not reported by the station, the actual time and delay are
simply absent (not estimated). `run_quality` per run has median 0.70
(p25 0.43, p75 0.95), consistent with it tracking the reported share of a run.

## Delay distributions (reported stops only)

| Delay | n | Median | p90 | p99 | Min | Max | % early (<0) | % over 60 min |
|---|---|---|---|---|---|---|---|---|
| Arrival | 3,068,699 | 16 min | 103 | 401 | −1,544 | 3,926 | 8.345% | 17.965% |
| Departure | 3,072,601 | 17 min | 103 | 392 | −1,250 | 3,921 | 0.049% | 18.082% |

Trains often arrive early (8.3% of reported arrivals) but almost never
depart early (0.05%) — they are held to schedule at departure. The extremes
(min −1,544 min, max 3,926 min ≈ 65 hours) are not credible passenger-train
delays and are treated as data errors in later steps (see below).

## Sanity checks

- Delay columns are internally consistent: recomputing delay as
  actual − scheduled matches `arrival_delay_min` / `departure_delay_min`
  on every row (0 mismatches).
- `scheduled_departure` before `scheduled_arrival` at the same stop:
  1,335 rows. `actual_departure` before `actual_arrival`: 102 rows.
- Timestamps going backwards versus the previous stop: scheduled arrival
  1,334 rows; scheduled departure 0; actual arrival 662; actual departure 306.
- `seq` is not a clean 1..n sequence in 184 runs.
- 619 runs stop at the same station code more than once (loop/diversion
  patterns), so station alone cannot key a stop — seq must be kept.
- `run_quality` exceeds 1.0 in 75 runs (max 3.25), so it cannot be used as a
  clean 0–1 fraction without capping or filtering.

## Corridor scoping — the strict definition fails

Anchor stations were verified to exist in the data. Runs stopping at each
(November starts): JRC 2,381; JUC 3,432; LDH 4,133; ASR 2,764;
NDLS 7,650; DLI 6,224; ANVT 1,871; NZM 3,859; DEE 1,530;
PNBE 6,309; GAYA 3,959; PPTA 1,987; DNR 3,685; ARA 3,805; DDU 5,613.

| Corridor definition | Runs | Trains | Stop rows | Completed runs |
|---|---|---|---|---|
| Strict: Punjab (JRC/LDH/ASR) + Delhi (NDLS/DLI/ANVT/NZM) + Bihar (PNBE/GAYA) in one run | **9** | **2** | 153 | 9 |
| Strict, widened anchors (below) | 9 | 2 | 153 | 9 |
| Punjab + Delhi only (base anchors) | 1,823 | 103 | 57,238 | 1,773 |
| Delhi + Bihar only (base anchors) | 1,674 | 131 | 39,475 | 1,645 |
| Punjab + Bihar only — the Delhi bypass | 299 | 23 | 15,904 | 297 |
| Two-leg, base anchors | 3,929 | 269 | 104,947 | 3,843 |
| **Two-leg, widened anchors (recommended)** | **4,065** | **277** | **106,437** | **3,975** |
| At least two of the three regions (widened) | 4,231 | 283 | 120,528 | 4,141 |

The strict single-train Punjab–Delhi–Bihar corridor barely exists:
9 runs of 2 trains in the whole month. Direct Punjab–Bihar trains
(299 runs, 23 trains) bypass Delhi, and widening the anchor lists does not
change the strict count at all. A 9-run sample cannot support Steps 3–5.

### Decision: two-leg corridor via Delhi

A run is in the corridor if it stops at **(a Punjab anchor and a Delhi
anchor)** or **(a Delhi anchor and a Bihar anchor or DDU)** — the two legs
of the Punjab → Delhi → Bihar journey, sharing Delhi as the hub:

- Punjab anchors: **JRC, JUC, LDH, ASR** (Jalandhar Cantt, Jalandhar City,
  Ludhiana, Amritsar)
- Delhi anchors: **NDLS, DLI, ANVT, NZM, DEE**
- Bihar anchors: **PNBE, GAYA, PPTA, DNR, ARA** (Patna Jn, Gaya, Patliputra,
  Danapur, Arrah)
- East-leg extra: **DDU** (Pt. Deen Dayal Upadhyaya Jn, the junction en route
  to Bihar; included only on the Delhi–Bihar leg)

Widening beyond the base anchors adds JUC (the other Jalandhar station),
DEE (Delhi Sarai Rohilla) and the Patna-area stations PPTA/DNR plus ARA —
all on the same journey, none changing the strict count. This yields
**4,065 runs, 277 trains, 106,437 stop rows, 3,975 completed runs**, mostly
long-distance categories (SUF 1,556; MEX 1,080; TOD 474; RAJ 403; VNDB 156;
SHT 120 by runs). Actual-arrival missingness inside the corridor is only
7.081%, versus 35.283% network-wide — long-distance trains are reported far
more completely than suburban/local ones, which is good news for Steps 4–5.

The 299 Punjab–Bihar bypass runs are excluded by this definition. That is a
deliberate scope choice, recorded here: the project studies the journey via
Delhi, in two legs. The bypass can be a comparison set later if needed.

## Data-quality issues and how later steps will handle them

1. **Unreported stops have no actual time (~33% of middle stops network-wide,
   7.081% actual-arrival missing in the corridor).** Steps 3–4 will measure
   delay creation/inheritance only between reported stops and will state the
   reported share alongside every result; no imputation of actual times.
2. **Extreme delays** (arrival delay outside roughly −2h to +12h, e.g.
   −1,544 and +3,926 min). Step 3 will flag delays beyond a stated bound as
   invalid rather than silently dropping them, and counts will be reported.
3. **Backwards timestamps** (1,335 scheduled and 102 actual
   departure-before-arrival rows; 662 actual arrivals earlier than the
   previous stop). Step 3 will exclude affected stop pairs from dwell/
   propagation calculations and count them.
4. **`run_quality` > 1 in 75 runs.** Cap at 1.0 or filter; do not use raw.
5. **Non-completed statuses** (cancelled, not_started, incomplete,
   partially_cancelled, diverted = 12,376 runs). Main analysis in Steps 4–5
   will use completed runs, with other statuses counted and excluded
   explicitly.
6. **Repeated station in a run (619 runs) and non-contiguous seq (184 runs).**
   Key stops by (train_number, start_date, seq), never by station alone.
7. **File date ≠ start date.** Always filter by `start_date`; download the
   3 spill-over days after any month being audited, as done here.

## Reproduce this audit

```bash
cd indian-railways-delay-intelligence
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python code/01_data_audit.py --download
```

`--download` fetches the 33 daily parquet files (52.15 MB) into `data/raw/`
if they are missing. The script prints the full audit as JSON and writes
`output/01_data_audit.json`. Runtime is about a minute.
