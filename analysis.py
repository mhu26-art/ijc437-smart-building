"""Cluster hourly smart-building electricity-demand profiles.

Run from any directory with:
    python analysis.py

Place the Zenodo workbook at data/dataset.xlsx. The script creates reproducible
CSV summaries and figures under outputs/.
"""
from pathlib import Path
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler

PROJECT_DIR = Path(__file__).resolve().parent
DATA_FILE = PROJECT_DIR / "data" / "dataset.xlsx"
OUTPUT_DIR = PROJECT_DIR / "outputs"
PROFILE_FILE = OUTPUT_DIR / "cycle_profiles.csv"
SUMMARY_FILE = OUTPUT_DIR / "cycle_summary.csv"
METRICS_FILE = OUTPUT_DIR / "model_metrics.csv"
PROFILE_FIGURE = OUTPUT_DIR / "cluster_profiles.png"
EVALUATION_FIGURE = OUTPUT_DIR / "model_evaluation.png"
READINGS_PER_CYCLE = 288
ZERO_SHARE_THRESHOLD = 0.05
RANDOM_STATE = 42


def load_building_data():
    """Read and validate whole-building power and PV observations."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATA_FILE}. Download the Zenodo workbook "
            "and save it as data/dataset.xlsx."
        )

    data = pd.read_excel(DATA_FILE, sheet_name="building_energy")
    required = {"time", "consumption (w)", "generation (w)"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {sorted(missing)}")

    data = data.loc[:, ["time", "consumption (w)", "generation (w)"]].copy()
    data["minute_of_day"] = data["time"].map(
        lambda value: value.hour * 60 + value.minute
        if pd.notna(value) and hasattr(value, "hour")
        else np.nan
    )
    for column in ("consumption (w)", "generation (w)"):
        data[column] = pd.to_numeric(data[column], errors="coerce")

    if data.isna().any().any():
        raise ValueError("Unexpected missing or non-numeric readings were found.")
    if len(data) % READINGS_PER_CYCLE != 0:
        raise ValueError("Row count is not divisible into 288-reading cycles.")

    data["cycle"] = np.arange(len(data)) // READINGS_PER_CYCLE + 1
    data["hour"] = (data["minute_of_day"] // 60).astype(int)
    expected = np.r_[np.arange(5, 24 * 60, 5), 0]
    for cycle, group in data.groupby("cycle", sort=True):
        actual = group["minute_of_day"].to_numpy()
        if len(actual) != READINGS_PER_CYCLE or not np.array_equal(actual, expected):
            raise ValueError(
                f"Cycle {cycle} does not contain the expected ordered 5-minute sequence."
            )
        hourly_counts = group.groupby("hour").size().reindex(range(24), fill_value=0)
        if not (hourly_counts == 12).all():
            raise ValueError(f"Cycle {cycle} does not have 12 observations per hour.")
    return data


def build_cycle_profiles(data):
    """Create 24-hour profiles and flag cycles dominated by zero total power."""
    consumption = data.pivot_table(
        index="cycle", columns="hour", values="consumption (w)", aggfunc="mean"
    ).reindex(columns=range(24))
    pv = data.pivot_table(
        index="cycle", columns="hour", values="generation (w)", aggfunc="mean"
    ).reindex(columns=range(24))
    consumption.columns = [f"consumption_{hour:02d}" for hour in range(24)]
    pv.columns = [f"pv_{hour:02d}" for hour in range(24)]

    cycle_stats = data.groupby("cycle").agg(
        zero_readings=("consumption (w)", lambda values: int((values == 0).sum())),
        mean_power_w=("consumption (w)", "mean"),
        peak_power_w=("consumption (w)", "max"),
        mean_pv_power_w=("generation (w)", "mean"),
        peak_pv_power_w=("generation (w)", "max"),
    )
    cycle_stats["zero_share"] = cycle_stats["zero_readings"] / READINGS_PER_CYCLE
    cycle_stats["quality_flag"] = cycle_stats["zero_share"] >= ZERO_SHARE_THRESHOLD
    cycle_stats["pv_all_zero"] = data.groupby("cycle")["generation (w)"].agg(
        lambda values: bool((values == 0).all())
    )

    profiles = pd.concat([consumption, pv, cycle_stats], axis=1).reset_index()
    return profiles


def fit_and_evaluate(profiles):
    """Select k by silhouette and fit a reproducible two-cluster solution."""
    demand_columns = [f"consumption_{hour:02d}" for hour in range(24)]
    eligible = profiles.loc[~profiles["quality_flag"]].copy()
    scaler = StandardScaler()
    scaled = scaler.fit_transform(eligible[demand_columns])

    metric_rows = []
    models = {}
    for k in range(2, 7):
        model = KMeans(n_clusters=k, n_init=50, random_state=RANDOM_STATE)
        labels = model.fit_predict(scaled)
        models[k] = model
        metric_rows.append({
            "k": k,
            "silhouette": silhouette_score(scaled, labels),
            "davies_bouldin": davies_bouldin_score(scaled, labels),
            "calinski_harabasz": calinski_harabasz_score(scaled, labels),
            "smallest_cluster_n": int(np.bincount(labels).min()),
        })

    metrics = pd.DataFrame(metric_rows)
    selected_k = int(metrics.loc[metrics["silhouette"].idxmax(), "k"])
    selected_model = models[selected_k]
    raw_labels = selected_model.labels_

    # Give cluster labels stable, interpretable order by mean observed demand.
    means = eligible.assign(raw_cluster=raw_labels).groupby("raw_cluster")["mean_power_w"].mean()
    ordered = list(means.sort_values().index)
    name_map = {ordered[0]: "Lower-demand profile", ordered[-1]: "Higher-demand profile"}
    eligible["cluster"] = [name_map[label] for label in raw_labels]

    profiles = profiles.merge(eligible[["cycle", "cluster"]], on="cycle", how="left")
    profiles["cluster"] = profiles["cluster"].fillna("Flagged: zero-heavy cycle")

    # Sensitivity check: fit k=2 again including all cycles, then compare labels
    # for the cycles retained in the primary analysis.
    full_scaled = StandardScaler().fit_transform(profiles[demand_columns])
    full_model = KMeans(n_clusters=2, n_init=50, random_state=RANDOM_STATE)
    full_labels = full_model.fit_predict(full_scaled)
    primary_labels = selected_model.labels_
    overlap = ~profiles["quality_flag"].to_numpy()
    sensitivity_ari = adjusted_rand_score(primary_labels, full_labels[overlap])

    metrics["selected_k"] = selected_k
    metrics["cycles_used"] = int((~profiles["quality_flag"]).sum())
    metrics["cycles_flagged"] = int(profiles["quality_flag"].sum())
    metrics["all_data_sensitivity_ari"] = sensitivity_ari
    return profiles, metrics, selected_k


def make_figures(profiles, metrics, selected_k):
    """Save a two-panel figure of clustered profiles and model evaluation."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    palette = {
        "Lower-demand profile": "#277DA1",
        "Higher-demand profile": "#D97706",
    }
    hours = np.arange(24)
    labels = ["Lower-demand profile", "Higher-demand profile"]

    fig, axes = plt.subplots(2, 1, figsize=(10.5, 8), sharex=True, constrained_layout=True)
    for label in labels:
        subset = profiles.loc[profiles["cluster"] == label]
        demand = subset[[f"consumption_{h:02d}" for h in hours]].to_numpy()
        mean = np.nanmean(demand, axis=0)
        low, high = np.nanpercentile(demand, [25, 75], axis=0)
        axes[0].plot(hours, mean, color=palette[label], linewidth=2.4,
                     label=f"{label} (n={len(subset)})")
        axes[0].fill_between(hours, low, high, color=palette[label], alpha=0.16)

        pv_values = subset[[f"pv_{h:02d}" for h in hours]].to_numpy()
        pv_mean = np.nanmean(pv_values, axis=0)
        pv_low, pv_high = np.nanpercentile(pv_values, [25, 75], axis=0)
        axes[1].plot(hours, pv_mean, color=palette[label], linewidth=2.4,
                     label=f"{label} (n={len(subset)})")
        axes[1].fill_between(hours, pv_low, pv_high, color=palette[label], alpha=0.16)

    axes[0].set_title("(a) Mean hourly electricity demand by clustered cycle")
    axes[0].set_ylabel("Mean power (W)")
    axes[0].legend(frameon=False)
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].set_title("(b) Mean hourly PV generation for the same cycles")
    axes[1].set_ylabel("Mean power (W)")
    axes[1].set_xlabel("Recorded hour of day")
    axes[1].set_xticks(np.arange(0, 24, 2))
    axes[1].set_xticklabels([f"{hour:02d}:00" for hour in range(0, 24, 2)])
    axes[1].legend(frameon=False)
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("Intraday demand profiles identified by K-means\nShading shows the interquartile range")
    fig.savefig(PROFILE_FIGURE, dpi=220, bbox_inches="tight")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), constrained_layout=True)
    axes[0].plot(metrics["k"], metrics["silhouette"], marker="o", color="#277DA1", linewidth=2)
    axes[0].axvline(selected_k, color="#D97706", linestyle="--", linewidth=1.5,
                    label=f"Selected k={selected_k}")
    axes[0].set_xticks(metrics["k"])
    axes[0].set_xlabel("Number of clusters (k)")
    axes[0].set_ylabel("Mean silhouette score")
    axes[0].set_title("(a) Internal model comparison")
    axes[0].legend(frameon=False)
    axes[0].grid(axis="y", alpha=0.25)

    box_data = [profiles.loc[profiles["cluster"] == label, "mean_power_w"] for label in labels]
    bp = axes[1].boxplot(box_data, tick_labels=["Lower", "Higher"], patch_artist=True,
                         showfliers=True, medianprops={"color": "#222222", "linewidth": 1.5})
    for patch, label in zip(bp["boxes"], labels):
        patch.set_facecolor(palette[label])
        patch.set_alpha(0.65)
    axes[1].set_ylabel("Cycle mean power (W)")
    axes[1].set_title("(b) Demand distributions by cluster")
    axes[1].grid(axis="y", alpha=0.25)
    fig.suptitle("K-means validation and demand-group comparison")
    fig.savefig(EVALUATION_FIGURE, dpi=220, bbox_inches="tight")
    # Display both figures in interactive windows after saving the PNG files.
    plt.show()


def audit_pv_zero_cycles(profiles):
    """Compare PV summaries with and without all-zero PV cycles; keep demand labels fixed."""
    rows = []
    for label, subset in profiles.loc[~profiles["quality_flag"]].groupby("cluster"):
        for exclude in (False, True):
            sample = subset.loc[~subset["pv_all_zero"]] if exclude else subset
            hourly = sample[[f"pv_{h:02d}" for h in range(24)]].mean()
            rows.append({
                "cluster": label,
                "scenario": "excluding_all_zero_pv" if exclude else "all_primary_cycles",
                "cycles": len(sample),
                "all_zero_pv_cycles_in_group": int(subset["pv_all_zero"].sum()),
                "mean_pv_power_w": sample["mean_pv_power_w"].mean(),
                "mean_hourly_pv_peak_w": hourly.max(),
                "mean_hourly_pv_peak_hour": int(hourly.idxmax().split("_")[1]),
            })
    audit = pd.DataFrame(rows)
    audit.to_csv(OUTPUT_DIR / "pv_zero_sensitivity.csv", index=False)
    profiles.loc[profiles["pv_all_zero"], ["cycle", "cluster", "quality_flag"]].to_csv(
        OUTPUT_DIR / "pv_all_zero_cycles.csv", index=False
    )
    print("\nPV sensitivity (all-zero PV cause unknown; demand labels unchanged):")
    print(audit.to_string(index=False))
    return audit


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_building_data()
    profiles = build_cycle_profiles(data)
    profiles, metrics, selected_k = fit_and_evaluate(profiles)
    print("\nTable 1. Internal clustering indices for the screened dataset (357 cycles).")
    table1 = metrics[["k", "silhouette", "davies_bouldin", "calinski_harabasz", "smallest_cluster_n"]].rename(columns={"silhouette": "Silhouette", "davies_bouldin": "Davies-Bouldin", "calinski_harabasz": "Calinski-Harabasz", "smallest_cluster_n": "Smallest group"})
    print(table1.to_string(index=False, formatters={"Silhouette": "{:.3f}".format, "Davies-Bouldin": "{:.3f}".format, "Calinski-Harabasz": "{:.1f}".format}))

    audit_pv_zero_cycles(profiles)
    make_figures(profiles, metrics, selected_k)

    profiles.to_csv(PROFILE_FILE, index=False)
    metrics.to_csv(METRICS_FILE, index=False)
    group_summary = profiles.groupby("cluster").agg(
        cycles=("cycle", "count"),
        mean_cycle_power_w=("mean_power_w", "mean"),
        median_cycle_power_w=("mean_power_w", "median"),
        mean_cycle_peak_w=("peak_power_w", "mean"),
        mean_pv_power_w=("mean_pv_power_w", "mean"),
        mean_pv_peak_w=("peak_pv_power_w", "mean"),
        mean_zero_readings=("zero_readings", "mean"),
    ).round(1)
    group_summary.to_csv(SUMMARY_FILE)

    chosen = metrics.loc[metrics["k"] == selected_k].iloc[0]
    print(f"Input rows: {len(data):,}; complete 288-reading cycles: {profiles.shape[0]}")
    print(f"Cycles flagged for >= {ZERO_SHARE_THRESHOLD:.0%} zero consumption: {int(profiles['quality_flag'].sum())}")
    print(f"Selected k: {selected_k}; silhouette: {chosen['silhouette']:.3f}; "
          f"Davies-Bouldin: {chosen['davies_bouldin']:.3f}; "
          f"Calinski-Harabasz: {chosen['calinski_harabasz']:.1f}")
    print(f"Adjusted Rand agreement with all-cycle sensitivity model: "
          f"{chosen['all_data_sensitivity_ari']:.3f}")
    print("\nCluster summaries (power is mean instantaneous watts, not energy):")
    print(group_summary.to_string())
    print(f"\nFigures and CSV outputs saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
