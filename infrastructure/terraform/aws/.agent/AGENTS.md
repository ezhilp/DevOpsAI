# DevOpsAI Codex Instructions

## Project goal
Build DevOpsAI: resuable IaC code

## Current architecture
- Registry for agents
- Runtime for agent with types HTTP, A2A

## Coding rules
- Use modules
- Do not hardcode.
- Create variables as objects for each resource
- lint the code
- Use prefix from variable for each resource

## Required after every change
Update:
1. .agent/CONTEXT.md
2. .agent/SUMMARY.md
3. notes/changelog-context.md

Each update must include:
- What changed
- Files changed
- How to run/test
- Pending issues
- Next recommended step

## Before coding
Read:
- .agent/CONTEXT.md
- .agent/SUMMARY.md
- relevant file under specs/

## Do not do
- Do not rewrite unrelated files.
