LABOR FORCE PARTICIPATION - ENGINEERED DATASET (reference build)
Built 2026-11-26 from the 7 PSA OpenSTAT tables in LaborDataset/ (Persons in / Not in the Labor Force, Unemployed,
Visibly Underemployed, Class of Worker, Rates Key Employment Indicators). Units: persons in thousands, rates in %.
NOT used: Occupation table (only 98 rounds, from 2016) and the ILO xlsx (different participation measure than PSA).

FILES
 labor_model_dataset.csv        1,584 rows = 132 survey rounds x 12 sex-age groups, 26 columns, target = LFPR
 period_profiles_for_kmeans.csv 132 rows (one per round), 12 LFPR columns -> cluster the rounds for the extension
 data_dictionary.csv            every column: role, meaning, how it was derived
 build_dataset.py               the pipeline that made the file (your notebook must repeat these steps itself)
 validation_report.txt          cross-checks of the raw PSA files

SUGGESTED TIME-BASED 80/20 SPLIT (keeps every sex-age group of a round on the same side)
 Drop round_id 0-1 (their lag columns are blank) -> 1,560 rows.
 Train: round_id 2-105 (Oct 2005 - Jul 2024) = 1,248 rows.   Test: round_id 106-131 (Aug 2024 - Sep 2026) = 312 rows.
 Fit encoders/scalers on the training rows only.

FEATURE SETS TO COMPARE IN YOUR NOTEBOOK
 Core:        Sex+AgeGroup (or Group), AgeMid, Year, MonthNum, Quarter, TimeIdx (or round_id), MethodEra, CovidPhase
 + Conditions: UnempRate_prev, VisUnderRate_prev, Nat_*_prev (7 columns)
 + Own lag:    LFPR_prev, LFPR_prev_chg, Months_since_prev
 Never use:    REF_InLF_k, REF_NotInLF_k, LFPR_Level (when predicting LFPR)

CAVEATS TO DOCUMENT
 - Aggregated group data: the model predicts a group's participation RATE, not whether an individual is in the labor force.
 - Rounds are quarterly (Jan/Apr/Jul/Oct) until 2020 and monthly from 2021; monthly rounds are noisier.
 - July 2023 is an official PSA dip (national LFPR 60.0% vs 66.1% in June 2023); kept as published.
 - Lag features use only the previous round, so nothing from the current round leaks in.
 - CovidPhase cut-offs, AgeMid for 65+ (=70) and LFPR_Level cut-offs are our own choices.
