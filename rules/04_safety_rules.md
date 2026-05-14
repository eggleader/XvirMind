# Safety Rules

## R-401 Preserve original input data
Never delete or overwrite original FASTQ input files.

## R-402 Keep reference databases read-only
Workflow execution should not mutate reference database assets.

## R-403 No fabricated report claims
Undetected signals must be reported as "not detected", not inferred.

## R-404 Avoid sensitive data leakage
Do not expose personal identifiers in report outputs.
