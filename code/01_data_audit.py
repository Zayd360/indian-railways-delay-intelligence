"""Step 2 data audit: November 2026 start-date cohort.

Downloads (with --download) the daily parquet files 2026-11-01..2026-12-03
from pjay-in/indian-railways-delays (config "2026-10-10_", CC-BY-4.0),
keeps runs whose start_date is in November 2026, and audits them.
The December files are needed because a run is filed on/after its finish:
late-November starts appear in early-December files.
"""
import argparse
import datetime
import json
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://huggingface.co/datasets/pjay-in/indian-railways-delays/resolve/main/data"
FILE_DATES = [datetime.date(2026, 11, 1) + datetime.timedelta(days=i) for i in range(33)]
KEY = ["train_number", "start_date"]

PUNJAB_BASE = ["JRC", "LDH", "ASR"]
DELHI_BASE = ["NDLS", "DLI", "ANVT", "NZM"]
BIHAR_BASE = ["PNBE", "GAYA"]
PUNJAB_WIDE = ["JRC", "JUC", "LDH", "ASR"]
DELHI_WIDE = DELHI_BASE + ["DEE"]
BIHAR_WIDE = ["PNBE", "GAYA", "PPTA", "DNR", "ARA"]


def download():
    for d in FILE_DATES:
        dest = RAW / f"{d:%Y}" / f"{d:%m}" / f"{d}.parquet"
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{BASE}/{d:%Y}/{d:%m}/{d}.parquet", dest)
        print("downloaded", dest.relative_to(ROOT))


def load():
    files = [RAW / f"{d:%Y}" / f"{d:%m}" / f"{d}.parquet" for d in FILE_DATES]
    missing = [str(f) for f in files if not f.exists()]
    if missing:
        raise SystemExit(f"Missing {len(missing)} files, rerun with --download: {missing[:3]}")
    total_bytes = sum(f.stat().st_size for f in files)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    nov = df[(df.start_date >= datetime.date(2026, 11, 1))
             & (df.start_date <= datetime.date(2026, 11, 30))].copy()
    return files, total_bytes, df, nov


def dist(series):
    s = series.dropna()
    return {
        "n": int(len(s)), "median": float(s.median()),
        "p90": float(s.quantile(0.90)), "p99": float(s.quantile(0.99)),
        "min": float(s.min()), "max": float(s.max()),
        "pct_negative": round(float((s < 0).mean() * 100), 3),
        "pct_over_60": round(float((s > 60).mean() * 100), 3),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    if args.download:
        download()

    files, total_bytes, all_df, df = load()
    runs = df.drop_duplicates(KEY)
    grouped = df.groupby(KEY, observed=True)
    sizes = grouped.size()
    out = {}

    out["files"] = {"count": len(files), "first": files[0].name, "last": files[-1].name,
                    "total_bytes": total_bytes, "total_mb": round(total_bytes / 1e6, 2)}
    out["rows_all_files"] = int(len(all_df))
    out["rows_excluded_outside_nov_start"] = int(len(all_df) - len(df))
    out["rows"] = int(len(df))
    out["runs"] = int(len(runs))
    out["trains"] = int(df.train_number.nunique())
    out["start_date_min"] = str(df.start_date.min())
    out["start_date_max"] = str(df.start_date.max())
    out["columns"] = {c: str(df[c].dtype) for c in df.columns}
    out["missing_pct"] = {c: round(float(df[c].isna().mean() * 100), 3) for c in df.columns}
    out["duplicate_stop_rows"] = int(df.duplicated(KEY + ["seq"]).sum())
    out["status_runs"] = {str(k): int(v) for k, v in runs.status.value_counts().items()}
    out["category_runs"] = {str(k): int(v) for k, v in runs.category.value_counts().items()}
    rq = runs.run_quality
    out["run_quality_runs"] = {
        "median": float(rq.median()), "p25": float(rq.quantile(0.25)),
        "p75": float(rq.quantile(0.75)), "min": float(rq.min()), "max": float(rq.max()),
        "runs_over_1": int((rq > 1).sum()),
        "pct_rows_reported_arrival": round(float((df.arrival_reported == True).mean() * 100), 3),  # noqa: E712
        "pct_rows_reported_departure": round(float((df.departure_reported == True).mean() * 100), 3),  # noqa: E712
    }
    out["arrival_delay_min"] = dist(df.arrival_delay_min)
    out["departure_delay_min"] = dist(df.departure_delay_min)
    out["stops_per_run"] = {
        "median": float(sizes.median()), "mean": round(float(sizes.mean()), 2),
        "p90": float(sizes.quantile(0.90)), "p99": float(sizes.quantile(0.99)),
        "min": int(sizes.min()), "max": int(sizes.max()),
    }

    idx_min, idx_max = grouped.seq.idxmin(), grouped.seq.idxmax()
    middle = df.index.difference(idx_min).difference(idx_max)
    time_cols = ["scheduled_arrival", "scheduled_departure", "actual_arrival",
                 "actual_departure", "arrival_delay_min", "departure_delay_min"]
    out["null_pct_by_position"] = {
        label: {c: round(float(df.loc[idx, c].isna().mean() * 100), 3) for c in time_cols}
        for label, idx in [("origin", idx_min), ("middle", middle), ("destination", idx_max)]
    }

    ordered = df.sort_values(KEY + ["seq"])
    sanity = {
        "scheduled_departure_before_arrival": int((df.scheduled_departure < df.scheduled_arrival).sum()),
        "actual_departure_before_arrival": int((df.actual_departure < df.actual_arrival).sum()),
        "seq_not_contiguous_runs": int(len(sizes) - grouped.seq.apply(
            lambda s: list(s.sort_values()) == list(range(1, len(s) + 1))).sum()),
        "runs_with_repeated_station": int((grouped.station_code.nunique() < sizes).sum()),
    }
    for col in ["scheduled_arrival", "scheduled_departure", "actual_arrival", "actual_departure"]:
        prev = ordered.groupby(KEY, observed=True)[col].shift()
        sanity[f"{col}_backwards_vs_prev_stop"] = int((ordered[col] < prev).sum())
    for actual, sched, delay in [("actual_arrival", "scheduled_arrival", "arrival_delay_min"),
                                 ("actual_departure", "scheduled_departure", "departure_delay_min")]:
        calc = (df[actual] - df[sched]).dt.total_seconds() / 60
        sanity[f"{delay}_mismatch_rows"] = int(((calc - df[delay]).abs() > 0.01).sum())
    out["sanity"] = sanity

    run_stations = grouped.station_code.apply(set)

    def has(codes):
        return run_stations.apply(lambda s: bool(s & set(codes)))

    def corridor(mask):
        idx = set(run_stations[mask].index)
        sub = df[df.set_index(KEY).index.isin(idx)]
        sub_runs = sub.drop_duplicates(KEY)
        return {"runs": int(mask.sum()), "trains": int(sub.train_number.nunique()),
                "rows": int(len(sub)),
                "completed_runs": int((sub_runs.status == "completed").sum())}

    anchors = {}
    for code in PUNJAB_WIDE + DELHI_WIDE + BIHAR_WIDE + ["DDU"]:
        sub = df[df.station_code == code]
        anchors[code] = {"rows": int(len(sub)), "runs": int(sub.drop_duplicates(KEY).shape[0]),
                         "trains": int(sub.train_number.nunique())}
    out["anchor_stations"] = anchors

    p0, d0, b0 = has(PUNJAB_BASE), has(DELHI_BASE), has(BIHAR_BASE)
    pw, dw, bw, ddu = has(PUNJAB_WIDE), has(DELHI_WIDE), has(BIHAR_WIDE), has(["DDU"])
    out["corridor_definitions"] = {
        "strict_base_P_D_B": corridor(p0 & d0 & b0),
        "strict_wide_P_D_B": corridor(pw & dw & bw),
        "punjab_delhi_base": corridor(p0 & d0),
        "delhi_bihar_base": corridor(d0 & b0),
        "punjab_bihar_bypass_base": corridor(p0 & b0),
        "two_leg_base": corridor((p0 & d0) | (d0 & (b0 | ddu))),
        "two_leg_wide_recommended": corridor((pw & dw) | (dw & (bw | ddu))),
        "at_least_two_regions_wide": corridor((pw & dw) | (dw & bw) | (pw & bw)),
    }
    rec_mask = (pw & dw) | (dw & (bw | ddu))
    rec = df[df.set_index(KEY).index.isin(set(run_stations[rec_mask].index))]
    out["recommended_corridor"] = {
        "punjab_anchors": PUNJAB_WIDE, "delhi_anchors": DELHI_WIDE,
        "bihar_anchors": BIHAR_WIDE, "east_leg_extra": ["DDU"],
        "actual_arrival_missing_pct": round(float(rec.actual_arrival.isna().mean() * 100), 3),
        "category_runs": {str(k): int(v) for k, v in
                          rec.drop_duplicates(KEY).category.value_counts().head(8).items()},
    }

    out_path = ROOT / "output" / "01_data_audit.json"
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    print(f"\nWrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
