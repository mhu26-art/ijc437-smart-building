---
layout: default
---

# Electricity Demand in a Smart Building

This Python project explores recurring electricity-demand profiles in an IoT research building. It groups complete 24-hour recording cycles by their hourly electricity use, then compares photovoltaic (PV) generation across those groups.

## Research questions

1. What broad intraday electricity-demand profiles can be identified?
2. How does recorded PV generation differ across these demand groups?
3. Does the grouping remain similar when cycles with many zero-consumption readings are included?

## Key findings

- The workbook contains 105,120 five-minute readings, forming 365 complete recording cycles.
- Eight cycles with at least 5% zero-consumption readings were flagged. The primary clustering uses 357 cycles.
- K-means identified a lower-demand group of 108 cycles and a higher-demand group of 249 cycles. Their mean power was approximately 2,834 W and 4,130 W, respectively.
- Both groups have a broad daytime rise. Higher-demand cycles had approximately 46% greater mean electricity-demand power.
- Recorded mean PV power was approximately 358 W in the lower-demand group and 807 W in the higher-demand group. PV was compared after clustering and was not an input to the model.
- The selected two-group solution had a silhouette score of 0.402. Including all cycles produced strong agreement on retained cycles, with adjusted Rand index 0.943.

## Demand and PV profiles

![Hourly demand and PV profiles by group. Shading shows the interquartile range.](cluster_profiles.png)

The upper panel compares hourly electricity demand. The lower panel compares recorded PV generation for the same groups. Shaded bands show the middle 50% of cycle values at each hour.

## Model evaluation

![Silhouette scores for candidate group counts and distributions of cycle mean power.](model_evaluation.png)

The left panel compares silhouette scores for two through six clusters. The right panel shows how cycle-average power varies within each selected group. Internal clustering scores do not represent prediction accuracy.

## Data quality and interpretation

The workbook provides times of day without calendar dates. Cycles therefore cannot be assigned reliably to weekdays, weekends, seasons or named dates. All power values are in watts, not energy in kWh. The analysis uses the `building_energy` worksheet only.

The zero-consumption threshold is a screening choice. It does not prove a sensor failure. Other zero readings and extreme values remain in the primary analysis.

An additional PV check found 16 all-zero-generation cycles across the full dataset. Fifteen belong to the primary demand groups, comprising 12 lower-demand and three higher-demand cycles. Temporarily excluding these while retaining the original demand labels changes mean PV power to approximately 403 W and 817 W. The higher-to-lower ratio changes from 2.26 to 2.03. The direction of the comparison remains, but its magnitude depends on these cycles. Their cause is unknown, so the main figures retain the recorded values. This additional check is saved separately from the original report results.

Differences between groups are descriptive. The available data cannot establish occupancy, efficiency or causal explanations.

## Dataset

Gomes, L., Pinto, T., & Vale, Z. (2022). *A full-year data regarding a smart building* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.6778782

Download the Excel workbook from the dataset record, name it `dataset.xlsx`, and place it in a `data` folder beside `analysis.py`. The source workbook is obtained separately.

## Run the project

Use Python 3.10 or later. Open a terminal in the project folder and install the packages:

```bash
python -m pip install -r requirements.txt
```

Arrange the input file as follows:

```text
analysis.py
requirements.txt
data/
    dataset.xlsx
```

Run:

```bash
python analysis.py
```

Alternatively, open `analysis.py` in PyCharm, select an interpreter with the required packages, and run the file.

Table 1 is printed in the console. Two chart windows open after the analysis. Close both chart windows to allow the remaining summary output and CSV export to finish. Generated files are written to `outputs/`.

## Code structure

- `load_building_data()` reads the workbook and validates columns, values and recording sequences.
- `build_cycle_profiles()` calculates hourly averages, cycle summaries and quality flags.
- `fit_and_evaluate()` standardises hourly demand, compares K-means solutions and checks sensitivity to zero-consumption screening.
- `audit_pv_zero_cycles()` compares PV summaries with and without all-zero PV cycles.
- `make_figures()` saves and displays the two figures.
- `main()` runs the workflow and exports results.

## Results files

- [Model evaluation metrics](model_metrics.csv)
- [Cycle-level profiles and group assignments](cycle_profiles.csv)
- [Group summaries](cycle_summary.csv)
- [All-zero PV cycles](pv_all_zero_cycles.csv)
- [PV sensitivity comparison](pv_zero_sensitivity.csv)

## Video walkthrough

The code walkthrough video will be added before the final coursework submission. It is not yet available.

## Author

This project was developed for IJC437 Introduction to Data Science. [View the author's GitHub profile](https://github.com/mhu26-art).

