# Indian Railways Delay Intelligence

**Status: Step 1 of 7 — Problem definition (in progress)**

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

- **Corridor:** Punjab – Delhi – Bihar (exact station list defined in Step 2)
- **Unit of analysis:** one row per stop of each train run
- **Data source:** [Indian Railways train delays dataset](https://huggingface.co/datasets/pjay-in/indian-railways-delays)
  — scheduled and actual arrival/departure times per stop
- **Tools:** PostgreSQL, Python (pandas, scikit-learn), Excel, Power BI

## Roadmap

- [x] **Step 1 — Problem definition:** this README
- [ ] **Step 2 — Data audit:** download a corridor sample, check columns,
      missing values, duplicates and delay definitions
- [ ] **Step 3 — SQL model:** clean tables and views in PostgreSQL
      (CTEs, window functions, delay propagation between stops)
- [ ] **Step 4 — Analysis:** bottleneck stations, unrecoverable-delay point,
      chronically unreliable trains
- [ ] **Step 5 — Prediction:** model for 60+ minute final delay using only
      halfway-point information (no data leakage)
- [ ] **Step 6 — Dashboard:** Power BI operations dashboard + Excel summary
- [ ] **Step 7 — Recommendations:** one-page memo — buffer-time suggestions,
      watchlist trains, bottleneck stations

## Results

None yet. Numbers will be added step by step as each stage is verified —
nothing in this README is a result until the step that produced it is checked.

## Author

Zaid Ahmad — BTech Computer Engineering, Lovely Professional University
(2024–2028), minor in Data Science. Aspiring data analyst: Python, SQL,
Power BI, machine learning.
