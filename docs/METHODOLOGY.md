# Methodology and limitations

## Two distinct feature bases

Original data: 2,003 sources × 110 Gaia XP coefficients, audited locally. PCA/UMAP visualizations of this full unlabeled matrix are diagnostic only.

Executed supervised benchmark: 572 sources × 41 MC-sampled flux bins, 400–800 nm. This input comes from GAVO's `gdr3spec.spectra`, not Gaia's raw basis coefficients. It is an explicit supplementary scope adjustment after raw spectrum retrieval failed.

## Labels and sample construction

Exact EDR3/DR3 identifiers are kept as strings; these releases share a source list. No DR2 ID equivalence is assumed.

Original-sample catalogue match: 1,998 matched, 1,967 with Pwd >= 0.90, 31 intermediate, 5 unmatched, 0 with Pwd < 0.10. No unmatched source is made negative.

WD pool: high-Pwd original candidates, excluding every valid Gaia ID in the Inight catalogue; random sample of 250 with seed 42.

CV pool: Inight table A1; valid Gaia ID; exclude subtype strings containing colon (tentative) or PREP (pre-polar); 318 metadata-query sources, 73 with XP availability. The positive labels are published catalogue classifications, not outputs of our classifier.

Low-Pwd pool: first 1,000 VizieR rows with Plx > 5 mas and Pwd < 0.10; Gaia XP flag, seed-42 shuffle, up to 250; remove catalogue CV overlap, leaving 249. This cap creates a convenience sample, not a random sky survey.

WD candidate controls are not independently confirmed non-accreting objects. The Stage 2 task is catalogue CVs versus selected WD-candidate controls, not a universally validated physical accretion classifier.

## Models and evaluation

L2 normalize each spectrum exactly, then fit StandardScaler on training rows only. Very small SI fluxes require direct nonzero-norm division; generic near-zero tolerances can distort normalization.

Full 41-bin baseline, PCA(10), UMAP(10) share five stratified folds and a 200-tree balanced random forest. UMAP: 15 neighbors, min_dist=0.1, n_epochs=200, seed 42. Labels are never passed to UMAP: an explicit wrapper ignores the y value forwarded by sklearn Pipeline, and a test plus runtime assertion verify this. No SMOTE or hyperparameter selection was used. Threshold is 0.50.

Report fold means and sample SD, not confidence intervals. Average precision is not trapezoidal PR-AUC. Pooled out-of-fold curves are visualization of the same evaluation predictions, not an extra independent test set.

## Training scarcity

Within each fixed Stage 2 training fold, shuffle positive indices with seed 42+fold, retain 100%, 50%, or 25%, and retain every training negative. Refit normalization/scaling/representation/classifier. Test membership and prevalence remain unchanged. This tests training-positive scarcity; it is not an all-sky prevalence experiment.

## Limits

Small selected CV sample; proxy negative labels; survey/distance/brightness confounding; selected 41-bin MC representation; one classifier and one embedding setup; fixed threshold; no external validation; no significance test. Source-level folds prevent identical-source leakage but do not establish domain generalization. At 22.6% CV prevalence, benchmark precision/AP are not population-search precision/AP.

Original-coefficient supervised comparison, external validation, rigorous prevalence testing and candidate discovery remain future work. No discovery claim should be made.
