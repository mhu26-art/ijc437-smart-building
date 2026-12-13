# Smart Building Electricity Demand

By Miaoyi Hu

## Project overview

This project examines smart-building electricity demand and photovoltaic (PV) generation using the `building_energy` worksheet from the [full-year IoT dataset](https://doi.org/10.5281/zenodo.6778782). It asks whether daily electricity-demand profiles can be grouped into distinct patterns, and how recorded PV generation differs between those groups. Python is used to screen cycles, calculate 24-hour profiles and compare K-means clusters.

## Key findings

- After screening eight cycles with many zero-consumption readings, 357 cycles were analysed.
- K-means identified 108 lower-demand cycles and 249 higher-demand cycles. Their mean power was approximately 2,834 W and 4,130 W.
- Recorded mean PV power was approximately 358 W and 807 W respectively, including recorded zero values.
- The two-group solution remained similar when all cycles were included (adjusted Rand index 0.943).

The data has no calendar dates. These patterns cannot establish weekdays, occupancy or causes of demand differences.

![Mean hourly electricity demand and PV generation for the two groups.](cluster_profiles.png)

![Clustering evaluation and cycle-average power distributions.](model_evaluation.png)

## Code and running instructions

The complete code is in [analysis.py](https://github.com/mhu26-art/ijc437-smart-building/blob/main/analysis.py).

1. Install Python 3.10 or later.
2. Download the Excel workbook from the dataset link above. Save it as `data/dataset.xlsx` inside the project folder.
3. Open a terminal in that folder and run:

The first command installs the packages listed in `requirements.txt`; the second runs the analysis script.

```bash
python -m pip install -r requirements.txt
python analysis.py
```

The console displays Table 1 and the charts open in two windows.
