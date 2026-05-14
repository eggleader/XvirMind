# XvirMind Project Context

## Project Goal
XvirMind is an automated metatranscriptomic pathogen monitoring system.
Primary objective: complete analysis from FASTQ to structured report within target SLA.

## Core Architecture
- Agent layer: orchestrates analysis steps and report generation.
- Pipeline layer: Snakemake-based bioinformatics workflows.
- Governance layer: rules, skills, gates, and tests.
- Integration layer: MCP tools for controlled external operations.

## Working Rules
1. Code changes must pass compile/test/verify steps.
2. Do not hardcode production paths in new code.
3. Keep database operations read-only from workflow execution logic.
4. Any workflow update should be reflected in `pipelines/registry.yaml`.
5. Prefer adding tests for new behaviors.

## Important Directories
- `core/`: agent and orchestration logic
- `core/agents/`: role-based sub-agent skeletons
- `workflow/`: flow and state definitions
- `pipelines/`: workflow registry and templates
- `rules/`: policy/rule documents
- `skills/`: standardized execution procedures
- `gate/`: non-bypass quality checks
- `mcp/`: external integration skeleton
- `docs/`: spec, dev-map, and collaboration docs

## Delivery Focus
- Disease control use-case first.
- Emphasize traceability, reproducibility, and reviewability.
