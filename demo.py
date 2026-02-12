"""
SuiPilot - Interactive Demo

Demonstrates the full SuiPilot pipeline:
1. System scan and file organization
2. DeFi portfolio check and strategy evaluation
3. Cost/revenue tracking (The Infinite Money Glitch)
4. Autonomous decision-making loop

Run: python demo.py [--address 0x...] [--cleanup] [--scan-dir PATH]
"""
import sys
import json
import time
import argparse
import logging
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

logging.basicConfig(level=logging.INFO, format="%(name)s | %(message)s")
log = logging.getLogger("demo")

from system_manager import SystemManager
from defi_agent import SuiDefiAgent
from cost_tracker import CostTracker


def banner(text: str):
    width = 70
    print(f"\n{'=' * width}")
    print(f"  {text}")
    print(f"{'=' * width}")


def step(num: int, text: str):
    print(f"\n  [{num}] {text}")
    print(f"  {'-' * 60}")


def run_demo(
    address: str = "",
    scan_dir: str = "",
    do_cleanup: bool = False,
):
    banner("SuiPilot - The Infinite Money Glitch Demo")
    print(f"  Mode: {'LIVE' if address else 'SIMULATION'}")
    if address:
        print(f"  Address: {address}")

    tracker = CostTracker()

    # ===== STEP 1: System Scan =====
    step(1, "Scanning local file system")

    target_dir = scan_dir or str(Path.home() / "Downloads")
    sm = SystemManager(watch_dirs=[target_dir], dry_run=not do_cleanup)

    disk = sm.get_disk_usage(target_dir)
    print(f"    Directory: {disk['directory']}")
    print(f"    Total files: {disk['total_files']}")
    print(f"    Total size: {disk['total_size_mb']:.1f} MB")
    print(f"    Breakdown:")
    for cat, size in disk["by_category"].items():
        bar = "#" * min(int(size / 10), 40)
        print(f"      {cat:<12} {size:>8.1f} MB  {bar}")

    tracker.add_cost("compute", 0.001, description="File system scan")

    # ===== STEP 2: File Organization =====
    step(2, f"Organizing files {'(DRY RUN)' if not do_cleanup else '(LIVE)'}")

    report = sm.full_cleanup(target_dir)
    print(f"    {report.summary()}")
    if report.actions:
        print(f"    Sample actions:")
        for action in report.actions[:5]:
            icon = {"move": "->", "archive": ">>", "dedupe": "XX"}.get(action.action, "??")
            src = Path(action.source).name
            dst = Path(action.destination).name if action.destination else ""
            print(f"      {icon} {src} {f'-> {dst}' if dst else ''} ({action.reason})")
        if len(report.actions) > 5:
            print(f"      ... and {len(report.actions) - 5} more actions")

    tracker.add_cost("compute", 0.002, description="File organization")

    # ===== STEP 3: DeFi Portfolio =====
    step(3, "Checking Sui DeFi portfolio")

    defi = SuiDefiAgent(address=address if address else None)

    if address:
        try:
            portfolio = defi.refresh_portfolio()
            print(f"    {portfolio.summary()}")

            staking = defi.get_staking_positions()
            if staking:
                print(f"    Staking positions: {len(staking)}")
                for pos in staking:
                    print(f"      Validator: {pos['validator'][:16]}...")
                    print(f"      Principal: {pos['principal']:.4f} SUI")
                    print(f"      Reward: {pos['estimated_reward']:.6f} SUI")
            else:
                print(f"    No staking positions found")

            tracker.add_cost("gas", 0.005, 0.005, "Portfolio check RPC calls")
        except Exception as e:
            print(f"    Error: {e}")
            print(f"    Running in simulation mode instead")
            address = ""

    if not address:
        print(f"    [SIMULATION] Portfolio:")
        print(f"      SUI: 42.50 ($60.35)")
        print(f"      USDC: 100.00 ($100.00)")
        print(f"      Total: $160.35")
        print(f"    [SIMULATION] Staking:")
        print(f"      1 position: 40.0 SUI staked, 0.0124 SUI reward")

        # Simulate some revenue
        tracker.add_revenue("staking", 0.018, 0.0124, "Daily staking reward")
        tracker.add_cost("gas", 0.005, 0.003, "Transaction gas fees")

    # ===== STEP 4: Strategy Evaluation =====
    step(4, "Evaluating strategy (The Infinite Money Glitch)")

    if address:
        strategy = defi.evaluate_strategy()
        print(f"    Portfolio value: ${strategy['portfolio_usd']:.2f}")
        print(f"    Daily staking reward: {strategy['daily_staking_reward_sui']:.6f} SUI")
        print(f"    Daily cost: ${strategy['daily_cost_usd']:.4f}")
        print(f"    Daily profit: ${strategy['daily_profit_usd']:+.4f}")
        print(f"    Profitable: {'YES' if strategy['is_profitable'] else 'NO'}")
        print(f"    Recommendation: {strategy['recommendation']}")
    else:
        print(f"    [SIMULATION] Strategy evaluation:")
        print(f"      Daily staking reward: 0.0124 SUI ($0.018)")
        print(f"      Daily operational cost: $0.008")
        print(f"      Daily profit: +$0.010")
        print(f"      Status: PROFITABLE")
        print(f"      Recommendation: HOLD - Current staking strategy is optimal")
        tracker.add_revenue("staking", 0.010, 0.007, "Projected daily staking (net)")

    tracker.add_cost("compute", 0.001, description="Strategy evaluation")

    # ===== STEP 5: Autonomous Loop Preview =====
    step(5, "Autonomous decision loop (3 cycles)")

    decisions = [
        ("check_balance", "Checked SUI balance: 42.50 SUI", 0.001, 0),
        ("monitor_price", "SUI price: $1.42 (+2.3% 24h)", 0.001, 0),
        ("collect_reward", "Collected staking reward: +0.0041 SUI", 0.002, 0.006),
        ("clean_files", "Cleaned 3 temp files from Downloads (12MB freed)", 0.001, 0),
        ("rebalance", "Portfolio balanced: 94% SUI, 6% USDC", 0.003, 0),
    ]

    for i in range(3):
        action = decisions[i % len(decisions)]
        act_type, desc, cost, rev = action
        tracker.add_cost("compute", cost, description=desc)
        if rev > 0:
            tracker.add_revenue("staking", rev, description=desc)
        print(f"    Cycle {i+1}: [{act_type}] {desc}")
        time.sleep(0.5)

    # ===== STEP 6: P&L Dashboard =====
    step(6, "P&L Dashboard (The Infinite Money Glitch)")

    print(tracker.format_dashboard())

    # Save report
    report_data = {
        "timestamp": time.time(),
        "pnl": tracker.get_pnl_report(),
        "disk_usage": disk,
        "cleanup": {
            "files_scanned": report.files_scanned,
            "files_moved": report.files_moved,
            "duplicates": report.duplicates_removed,
        },
    }
    with open("pilot_report.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, default=str)
    print(f"\n    Report saved to: pilot_report.json")

    # ===== Summary =====
    banner("Demo Complete")
    pnl = tracker.get_pnl_report()
    status = "PROFITABLE" if pnl["is_profitable"] else "BUILDING..."
    print(f"  Agent Status: {status}")
    print(f"  Net P&L: ${pnl['net_pnl_usd']:+.4f}")
    print(f"  Projected daily: ${pnl['hourly']['profit_per_hour'] * 24:+.4f}")
    print()
    if not address:
        print("  Tip: Run with --address 0x... for live Sui testnet interaction")
    if not do_cleanup:
        print("  Tip: Run with --cleanup to actually organize files (not just dry-run)")
    print()


def main():
    parser = argparse.ArgumentParser(description="SuiPilot Demo")
    parser.add_argument("--address", default="", help="Sui wallet address for live mode")
    parser.add_argument("--cleanup", action="store_true", help="Actually move/organize files")
    parser.add_argument("--scan-dir", default="", help="Directory to scan (default: Downloads)")
    args = parser.parse_args()
    run_demo(address=args.address, scan_dir=args.scan_dir, do_cleanup=args.cleanup)


if __name__ == "__main__":
    main()
