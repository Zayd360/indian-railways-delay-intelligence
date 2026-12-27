# Indian Railways Delay Intelligence

**Status: Step 2 of 7 — Data audit (complete)**

Where do train delays actually start, and can we predict that a train will
arrive more than 60 minutes late before it reaches halfway?

## The problem

Passengers and operators usually see only the final delay. That hides the
useful question: which stations and route segments *create* delay, which ones
only inherit it from earlier stops, and at what point does a delay become
almost impossible to recover?

This project answers that for one corridor I travel myself — Punjab, Delhi
and Bihar — instead of trying to analyse the whole Indian Railways network
at once.

## Questions this project will answer

1. Which stations create delay, and which only inherit it?
2. After which point in a journey does a delay become unrecoverable?
3. Using only information available by the halfway point of a journey, can
   we predict a final arrival delay of more than 60 minutes?

## Scope

- **Corridor:** two legs via Delhi (defined in Step 2 — a single train
  stopping in all three regions ran only 9 times in November 2026, because
  direct Punjab–Bihar trains bypass Delhi). A run is in scope if it stops at
  a Punjab anchor (JRC, JUC, LDH, ASR) and a Delhi anchor (NDLS, DLI, ANVT,
  NZM, DEE), or at a Delhi anchor and a Bihar anchor (PNBE, GAYA, PPTA, DNR,
  ARA) or DDU
- **Unit of analysis:** one row per stop of each train run
- **Data source:** [Indian Railways train delays dataset](https://huggingface.co/datasets/pjay-in/indian-railways-delays)
  — scheduled and actual arrival/departure times per stop
- **Tools:** PostgreSQL, Python (pandas, scikit-learn), Excel, Power BI

## Roadmap

- [x] **Step 1 — Problem definition:** this README
- [x] **Step 2 — Data audit:** November 2026 sample audited;
      see [docs/02_data_audit.md](docs/02_data_audit.md)
- [ ] **Step 3 — SQL model:** clean tables and views in PostgreSQL
      (CTEs, window functions, delay propagation between stops)
- [ ] **Step 4 — Analysis:** bottleneck stations, unrecoverable-delay point,
      chronically unreliable trains
- [ ] **Step 5 — Prediction:** model for 60+ minute final delay using only
      halfway-point information (no data leakage)
- [ ] **Step 6 — Dashboard:** Power BI operations dashboard + Excel summary
- [ ] **Step 7 — Recommendations:** one-page memo — buffer-time suggestions,
      watchlist trains, bottleneck stations

## Step 2 findings (audit only — no analysis yet)

November 2026 starts, from the NTES config of the dataset above:
4,742,232 stop rows, 249,511 runs, 10,860 trains, 0 duplicate stop rows.
Actual times exist only where the station reported them (64.7% of rows
network-wide), so median reported arrival delay is 16 minutes and 18.0% of
reported arrivals are over 60 minutes late. The strict one-train
Punjab–Delhi–Bihar corridor is only 9 runs / 2 trains, so the corridor is
defined as two legs via Delhi: 4,065 runs, 277 trains, 106,437 stop rows,
with only 7.1% of actual arrivals missing. Full audit, data-quality issues
and reproduction commands: [docs/02_data_audit.md](docs/02_data_audit.md).

## Results

None yet beyond the Step 2 audit above. Numbers will be added step by step
as each stage is verified — nothing in this README is a result until the
step that produced it is checked.

## Author

Zaid Ahmad — BTech Computer Engineering, Lovely Professional University
(2024–2028), minor in Data Science. Aspiring data analyst: Python, SQL,
Power BI, machine learning.
