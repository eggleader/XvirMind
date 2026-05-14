# MCP Rules

## R-601 Sensitive MCP actions require confirmation
Actions like running long workflows, downloading DBs, or publishing reports require human confirmation.

## R-602 MCP should not mutate reference DB
MCP database tools are limited to inspect/list/check operations by default.

## R-603 Dry-run before run
Pipeline execution requests should perform dry-run validation first.
