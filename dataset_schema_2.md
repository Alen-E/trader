You are a machine learning data engineer.
Implement a dataset builder that joins:
- Market bars
- Indicator snapshots
- Strategy signals
- Trade outcomes
- Market regime labels
Requirements:
- Deterministic joins
- Time-aligned features
- Output MLTrainingRow objects
- Export to Parquet and CSV
- Handle missing data safely
- Unit tests validating row correctness