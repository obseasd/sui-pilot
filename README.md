# SuiPilot - The Infinite Money Glitch

> **Track 2: Local God Mode** - DeepSurge x OpenClaw Hackathon on Sui

## What is SuiPilot?

SuiPilot is an autonomous local agent that **manages your system and pays for itself** through Sui DeFi operations. It's the "Infinite Money Glitch" - an AI agent that earns more crypto than it costs to run.

### Core Capabilities

- **System Manager** - Autonomous file cleanup, organization, deduplication, backups
- **DeFi Agent** - Portfolio monitoring, staking, swap execution on Sui
- **Cost Tracker** - Real-time P&L tracking with on-chain logging
- **Self-Sustaining** - Earns SUI through staking rewards > gas costs

## Architecture

```
  ┌──────────────────────────────────────────┐
  │              SuiPilot Agent               │
  ├────────────┬────────────┬────────────────┤
  │  System    │  DeFi      │  Cost          │
  │  Manager   │  Agent     │  Tracker       │
  │            │            │                │
  │  - Clean   │  - Balance │  - P&L         │
  │  - Sort    │  - Stake   │  - Revenue     │
  │  - Archive │  - Swap    │  - Costs       │
  │  - Dedup   │  - Monitor │  - Dashboard   │
  └─────┬──────┴─────┬──────┴───────┬────────┘
        │            │              │
  ┌─────▼──────┐ ┌───▼────┐  ┌─────▼──────┐
  │ Local FS   │ │  Sui   │  │   Move     │
  │ (OpenClaw) │ │  RPC   │  │  Contract  │
  └────────────┘ └────────┘  └────────────┘
```

## Sui Integration

| Component | Sui Technology | Purpose |
|-----------|---------------|---------|
| DeFi ops | **Sui JSON-RPC** | Balance checks, staking, swaps |
| P&L tracking | **Move contract** | On-chain activity log + cost tracking |
| Treasury | **SUI Coin** | Agent's self-managed wallet |
| Milestones | **Sui Events** | Emits profit milestones on-chain |

## Quick Start

```bash
pip install -r requirements.txt

# Simulation mode (no wallet needed)
python demo.py

# Live mode with Sui testnet
python demo.py --address 0xYOUR_ADDRESS

# Actually organize files (not just dry-run)
python demo.py --cleanup --scan-dir "C:\Users\you\Downloads"
```

## Deployed Contract (Sui Testnet)

**Package ID**: `0xe3b4ef0f0c31c73e3af8353a3ab223148a8481b12e38345b3d33373e6cd915e1`

[View on Sui Explorer](https://suiscan.xyz/testnet/object/0xe3b4ef0f0c31c73e3af8353a3ab223148a8481b12e38345b3d33373e6cd915e1)

## The Infinite Money Glitch

The agent tracks every cost and revenue:

```
  Revenue:  $    0.0280   (staking rewards, DeFi yield)
  Costs:    $    0.0150   (gas fees, compute)
  Net P&L:  $   +0.0130
  Status:   PROFITABLE
```

The Move contract `pilot_tracker.move` records all operations on-chain, so anyone can verify the agent is truly self-sustaining.

## Components

| File | Description |
|------|-------------|
| `system_manager.py` | Autonomous file system cleanup and organization |
| `defi_agent.py` | Sui DeFi portfolio management and operations |
| `cost_tracker.py` | Real-time P&L tracking and reporting |
| `contracts/` | Move smart contract for on-chain activity logging |
| `demo.py` | Interactive demo showing the full pipeline |

## Move Smart Contract

The `pilot_tracker.move` contract provides:

- `create_agent(name)` - Initialize agent profile with treasury
- `record_action(profile, type, desc, cost, revenue)` - Log every operation
- `fund_agent(profile, payment)` - Deposit SUI into agent treasury
- `is_profitable(profile)` - Check the Infinite Money Glitch status
- Events: `AgentCreated`, `ActionRecorded`, `ProfitMilestone`

## License

MIT
