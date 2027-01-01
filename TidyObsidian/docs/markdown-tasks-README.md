# Markdown Tasks BRD (Project: TidyObsidian)

## Overview

### Purpose and Executive Summary

- Manage the tasks in a Markdown document repository. 
- To manage large number of tasks in larger body of documentation. 
- To promote standards that make Obsidian + Dataview tasks conform to plugins.


### Business Need

- To quickly determine the relationship between tasks in large Markdown repo, including future calculations of task dependency chains.
- Over a large library of materials, make sense of tasks, conflicts, and work in progress. Allowing tasks to be created in documentation, source code, or sidecars.

### Objectives and Success Measures

- Find task conflict with single run of command. Including circular dependencies over diverse tasks.
- Standardize tasks or find non-conforming tasks with run of a single command. 


## Scope and Stakeholders
### Scope

- Include Obsidian + Dataview tasks. 
- Exclude task listings outside of Markdown.

### Stakeholders

- Subject-Matter Expert. Creates documentation, maintains publications, and creates tasks for follow up work.
- Administrative Assistant. May be an individual or AI helping with scheduling, status, and conflicts.
- Note-taking Application. Conform to standard formatting expectations so Obsidian + Task plugins function.

### Current and Future State

Current:

- `markdown-tasks-tree.py`
- `markdown-task-fixid.py`
- `markdown-tasks-tree.py`

Future:

- Calculation of task dependences to find overly complex tasks, conflicts, or meaningful obstacles.
- Quality checking that finds duplicate tasks, orphan, or work in progress then reports.

## Requirements and Conditions

### Business Requirements

- Runs fast with disk level access to Obsidian vault.
- Can run as part of other scripts for extraction.
- Runs from command line, including over SSH or xTerm.
- Allows remote users manage content library.

### Functional Requirements

- Returns results in under 5 seconds with 25,000 notes and as many as 1,500 tasks. 
- Commands which takes longer than 5 seconds to return status will have progress indicators.
- All commands can run inside a Kubernetes deployment to allow multiple users to use the same engines.

### Non-Functional Requirements

- If the users has permission to check out the Scripts and Obsdian repo from GitHub, then they has administrative rights. 
- Any filenames reported to the script are to assume user is under a VsCode terminal, thereby links are clickable relative to the Git repo root.

### Assumptions and Constraints

- The user has access to a Python running in a terminal.
- A OpenClaw or AI environment may call scripts as skill.
- Scripting is done to reduce AI token use for text process.

### Dependencies

- Python 3.

## Validation and Approval

### Acceptance and Success Criteria
### Priorities and Open Questions
### Review and Approval
### Change Management

- See GitHub repo, https://github.com/jwhco/scripts/tree/main/TidyObsidian

/EOF/
