# Pipeline Rules

## R-201 QC before downstream analysis
Quality control should run before identification and annotation stages.

## R-202 Workflow registration is required
Any new production pipeline must be added to `pipelines/registry.yaml`.

## R-203 HMM search should declare target type
HMM steps must explicitly declare RNA/DNA search context.

## R-204 CheckV cannot be silently skipped
Virus quality assessment steps should not be bypassed without explicit review.
