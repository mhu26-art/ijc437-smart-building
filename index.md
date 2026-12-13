---
layout: default
---

# Smart Building Electricity Demand

By Miaoyi Hu

This IJC437 project uses Python to group 24-hour electricity-demand profiles from a smart building and compare their photovoltaic (PV) generation. The analysis uses the `building_energy` worksheet from the [provided dataset](https://doi.org/10.5281/zenodo.6778782).

## Key findings

- After screening eight cycles with many zero-consumption readings, 357 cycles were analysed.
- K-means identified 108 lower-demand cycles and 249 higher-demand cycles. Their mean power was approximately 2,834 W and 4,130 W.
- Recorded mean PV power was approximately 358 W and 807 W respectively, including recorded zero values.
- The two-group solution remained similar when all cycles were included (adjusted Rand index 0.943).

The data has no calendar dates. These patterns cannot establish weekdays, occupancy or causes of demand differences.

![Mean hourly electricity demand and PV generation for the two groups.](cluster_profiles.png)

![Clustering evaluation and cycle-average power distributions.](model_evaluation.png)

## Code and running instructions

Download the [project files](https://github.com/mhu26-art/ijc437-smart-building/archive/refs/heads/main.zip). The complete code is in [analysis.py](https://github.com/mhu26-art/ijc437-smart-building/blob/main/analysis.py).

1. Install Python 3.10 or later.
2. Download the Excel workbook from the dataset link above. Save it as `data/dataset.xlsx` inside the project folder.
3. Open a terminal in that folder and run:

```bash
python -m pip install -r requirements.txt
python analysis.py
```

The console displays Table 1 and the charts open in two windows. Close both chart windows to finish the run. Results are saved in `outputs/`.

## Video walkthrough

The code walkthrough video (maximum four minutes) will be added before submission.

## Profile

[Miaoyi Hu on GitHub](https://github.com/mhu26-art)
