---
name: sui-pilot
description: Autonomous system manager and DeFi agent that pays for itself through Sui staking rewards. Manages local file system (cleanup, dedup, organize), monitors Sui DeFi portfolio, tracks P&L costs vs revenue, and proves profitability on-chain. The Infinite Money Glitch - an AI agent that earns more crypto than it costs to run.
user-invocable: true
metadata: {"openclaw":{"emoji":"🚀","os":["win32","darwin","linux"],"requires":{"bins":["python3"]}}}
---

# SuiPilot - The Infinite Money Glitch

An autonomous local agent that manages your system AND pays for itself through Sui DeFi operations.

## When to Use

- When you need to clean up and organize files (Downloads folder, duplicates, old files)
- When you want to check your Sui DeFi portfolio and staking positions
- When you need P&L tracking for agent operational costs vs revenue
- When evaluating if staking rewards exceed operational costs
- When you want an autonomous agent loop that manages system + earns crypto

## Setup (First Run)

```bash
pip install -r {baseDir}/requirements.txt
```

## Commands

### Run Full Demo
Shows the complete pipeline: system scan, DeFi check, strategy evaluation, P&L dashboard.
```bash
python3 {baseDir}/demo.py --address <SUI_ADDRESS>
```

### Scan Files
Analyze disk usage and find files to organize.
```bash
python3 {baseDir}/cli.py scan --dir "<directory_path>"
```

### Organize Files (Dry Run)
Preview what the cleanup would do without making changes.
```bash
python3 {baseDir}/cli.py organize --dir "<directory_path>"
```

### Organize Files (Live)
Actually move and sort files into category folders.
```bash
python3 {baseDir}/cli.py organize --dir "<directory_path>" --execute
```

### Check Portfolio
Query Sui wallet balance and staking positions.
```bash
python3 {baseDir}/cli.py portfolio --address <SUI_ADDRESS>
```

### Evaluate Strategy
Run the "Infinite Money Glitch" calculation - are staking rewards > costs?
```bash
python3 {baseDir}/cli.py strategy --address <SUI_ADDRESS>
```

### P&L Dashboard
Show current profit & loss tracking dashboard.
```bash
python3 {baseDir}/cli.py dashboard
```

### Find Duplicates
Find duplicate files by content hash.
```bash
python3 {baseDir}/cli.py duplicates --dir "<directory_path>"
```

## Output Format

All commands output human-readable text. The `dashboard` command shows an ASCII P&L report.
The demo generates `pilot_report.json` with full session data.

## Architecture

```
SuiPilot Agent
├── System Manager  → File cleanup, sort, archive, dedup
├── DeFi Agent      → Balance, stake, swap, monitor (Sui RPC)
└── Cost Tracker    → P&L dashboard, revenue vs costs
    ↓
    Move Contract   → On-chain P&L verification
```

## Sui Integration

- **Package ID**: `0xe3b4ef0f0c31c73e3af8353a3ab223148a8481b12e38345b3d33373e6cd915e1`
- **Contract**: `pilot_tracker.move` (create_agent, record_action, fund_agent, is_profitable)
- **Events**: AgentCreated, ActionRecorded, ProfitMilestone
