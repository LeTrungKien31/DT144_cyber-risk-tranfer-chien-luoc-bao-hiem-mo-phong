# Dataset notice

The existing `data/raw/ugransome.csv` is used locally; no download helper is required.
Source: https://www.kaggle.com/datasets/nkongolo/ugransome-dataset .
Original methodology: https://doi.org/10.3390/info12100405 .

UGRansome combines network/ransomware features and contains synthetic signatures (SS).
The USD field is a proxy input for this experiment, not a verified portfolio of independent
financial losses or insurance claims. Do not describe the snapshot as wholly observed losses.

The local snapshot's retrieval date, Kaggle version and redistribution license have not
been verified. An older manifest's prepare date is not evidence of a download date, and an
unverified CC BY-SA label is not a legal basis for redistribution. Check the applicable Kaggle
terms before distributing raw or derived data. No new source data is fetched by the pipeline.

SHA-256, schema, missingness, duplicates, USD summary and Prediction counts are recorded
by validation/preparation. The raw file is never changed. Repeated USD amounts are retained
unless the complete normalized row is duplicated; no unique claim/event identifier is available.

Experiment outputs are simulated. Real external CSV input does not make synthetic policy,
annual frequency, control effectiveness, or Monte Carlo samples observed financial outcomes.
