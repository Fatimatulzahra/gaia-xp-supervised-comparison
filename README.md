# Gaia XP spectral representation comparison

Senior Seminar II class project, separate from the earlier unsupervised research.

## What is complete

- Audit of 2,003 original XP XML files: 2,003 unique sources, 110 finite coefficients each, no structural failures.
- Original-coefficient PCA/UMAP diagnostics; three PCA components explain 80.74% of standardized variance.
- Published catalogue acquisition and exact Gaia identifier matching.
- A **supplementary supervised benchmark on 41 Monte Carlo sampled flux bins**, not on the original 110 coefficients.
- Five-fold comparisons using one fixed random forest and the same folds for all representations.
- CV training-positive scarcity at 100%, 50%, and 25%; test folds remain fixed.
- Five passing unit tests plus runtime fold and scaling checks.
- Editable A5, A6, A7, and A8 reports with figures, code excerpts, evidence tables, and source notes.

## Main results

Values below are fold means at the full training fraction; see CSV files for fold standard deviations and all metrics.

| Task | Representation | F1 | Recall | Average precision |
|---|---|---:|---:|---:|
| WD probability proxy | Uncompressed sampled flux | 0.940 | 0.948 | 0.983 |
| WD probability proxy | PCA, 10 dimensions | 0.959 | 0.972 | 0.988 |
| WD probability proxy | UMAP, 10 dimensions | 0.840 | 0.860 | 0.890 |
| CV benchmark | Uncompressed sampled flux | 0.803 | 0.698 | 0.941 |
| CV benchmark | PCA, 10 dimensions | 0.800 | 0.699 | 0.916 |
| CV benchmark | UMAP, 10 dimensions | 0.575 | 0.435 | 0.782 |

The CV F1 difference between the full samples and PCA is smaller than fold variability. Do not claim a significant winner. The reported UMAP setting performed worse; this is not a universal result about UMAP.

## Important scope and label limitations

Gaia's continuous-coefficient download service returned errors for new labeled sources. The executed supervised experiment uses Heidelberg's 41-bin sampled spectra. **Do not describe these as 110 raw coefficients.** The original coefficient-based supervised comparison remains incomplete.

Stage 1: 250 high-Pwd WD candidates and 249 low-Pwd controls, using probability-derived labels.
Stage 2: 73 non-tentative catalogue CVs and 250 high-Pwd WD-candidate controls. Those controls are not independently proven non-accreting. Absence from the CV catalogue is not proof of a negative physical label.

Different distance, brightness and survey selections create domain shift. The benchmark CV fraction (22.6%) is not the real all-sky prevalence. Precision/AP cannot be transferred directly to a real rare-target search. No new accretor discoveries are claimed. See [methodology](docs/METHODOLOGY.md).

## Reproduce offline from the supplied package

Python 3.12 is recommended. The processed input, labels, and outputs are included, so online services are not needed to rerun the benchmark.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/run_sampled_benchmark.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` for subsequent commands.

The benchmark writes its outputs to `results/sampled_benchmark/`. It performs 60 model fits and may take longer on a laptop. The saved results are already available for review.

## Audit and original-coefficient diagnostics

The downloadable package includes `data/raw/original_xp/`; Git excludes this folder to keep the repository manageable. `results/coefficients.csv` contains the audited coefficients and source IDs and is tracked.

```powershell
.\.venv\Scripts\python.exe scripts/audit.py --input data/raw/original_xp --output results
.\.venv\Scripts\python.exe scripts/representations.py
```

`representations.py` fits full-sample unlabeled diagnostics. These cannot be reused for held-out classifier evaluation. The supervised script refits transformations in every training fold.

## Refresh online catalogues or retry raw downloads

```powershell
.\.venv\Scripts\python.exe scripts/match_labels.py
.\.venv\Scripts\python.exe scripts/acquire_catalogues.py
.\.venv\Scripts\python.exe scripts/acquire_sampled.py
.\.venv\Scripts\python.exe scripts/download_xp.py
```

Cached catalogue and sampled-query files are reused. Remove a cache deliberately if you intend to refresh it. Availability, response counts and data can change. Download errors are logged; missing spectra are never invented. Original raw-coefficient comparison code is in `scripts/compare.py`; it requires a validated `source_id,label,label_source` CSV and is not the executed sampled benchmark.

## Files and evidence

- `reports/`: editable reports and submission PDFs.
- `notebooks/Project_Demo.ipynb`: opens cached data, figures and tables for a demonstration.
- `scripts/`: audit, acquisition, diagnostics, supervised evaluation.
- `results/`: real numerical outputs and predictions.
- `evidence/`: workflow and clearly labeled prior-research/toy evidence for A5.
- `data/catalogues/`: source responses, label tables, matching provenance.
- `tests/`: numerical normalization and paired held-out prediction checks.
- `docs/`: GitHub instructions, methodology, attribution, and original research license.
- `tools/`: reproducible report/evidence builders; install `requirements-reports.txt` separately.

The new project has no Git remote until you create one. See [GitHub upload instructions](docs/GITHUB_UPLOAD.md). Slides and video narration are intentionally deferred to the next task.

## Sources and acknowledgement

Gaia data are from ESA's Gaia mission, processed by DPAC. The labels are from Gentile Fusillo et al. (2021), catalogue J/MNRAS/508/3877, and Inight et al. (2023), catalogue J/MNRAS/524/4867. Sampled spectra are from the GAVO/Heidelberg MC-sampled Gaia DR3 service by Demleitner and Andrae. See [sources and attribution](docs/SOURCES.md). AI assisted code implementation, debugging, execution and writing. Scientific labels and scores were not fabricated.
