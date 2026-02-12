"""
SuiPilot - CLI Interface for OpenClaw Integration

Provides command-line access to all SuiPilot features.
Designed to be called by OpenClaw agent via SKILL.md instructions.

Usage:
    python cli.py scan --dir ~/Downloads
    python cli.py organize --dir ~/Downloads [--execute]
    python cli.py portfolio --address 0x...
    python cli.py strategy --address 0x...
    python cli.py dashboard
    python cli.py duplicates --dir ~/Downloads
"""
import sys
import json
import argparse
import logging
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

logging.basicConfig(level=logging.WARNING, format="%(name)s | %(message)s")

from system_manager import SystemManager
from defi_agent import SuiDefiAgent
from cost_tracker import CostTracker


def cmd_scan(args):
    """Scan directory and report disk usage."""
    target = args.dir or str(Path.home() / "Downloads")
    sm = SystemManager(watch_dirs=[target], dry_run=True)
    disk = sm.get_disk_usage(target)

    print(f"Directory: {disk['directory']}")
    print(f"Total files: {disk['total_files']}")
    print(f"Total size: {disk['total_size_mb']:.1f} MB")
    print(f"Breakdown:")
    for cat, size in disk["by_category"].items():
        bar = "#" * min(int(size / 10), 40)
        print(f"  {cat:<12} {size:>8.1f} MB  {bar}")


def cmd_organize(args):
    """Organize files in directory."""
    target = args.dir or str(Path.home() / "Downloads")
    dry_run = not args.execute
    sm = SystemManager(watch_dirs=[target], dry_run=dry_run)

    mode = "DRY RUN" if dry_run else "LIVE"
    print(f"Organizing files ({mode}): {target}")

    report = sm.full_cleanup(target)
    print(f"\n{report.summary()}")

    if report.actions:
        print(f"\nActions:")
        for action in report.actions[:20]:
            icon = {"move": "->", "archive": ">>", "dedupe": "XX"}.get(action.action, "??")
            src = Path(action.source).name
            dst = Path(action.destination).name if action.destination else ""
            print(f"  {icon} {src} {f'-> {dst}' if dst else ''} ({action.reason})")
        if len(report.actions) > 20:
            print(f"  ... and {len(report.actions) - 20} more")

    if dry_run:
        print(f"\nThis was a dry run. Use --execute to actually move files.")


def cmd_portfolio(args):
    """Check Sui DeFi portfolio."""
    if not args.address:
        print("Error: --address required")
        sys.exit(1)

    defi = SuiDefiAgent(address=args.address)

    print(f"Address: {args.address}")
    print(f"Network: {defi.rpc_url}")
    print()

    try:
        portfolio = defi.refresh_portfolio()
        print(portfolio.summary())

        staking = defi.get_staking_positions()
        if staking:
            print(f"\nStaking positions: {len(staking)}")
            for pos in staking:
                print(f"  Validator: {pos['validator'][:20]}...")
                print(f"  Principal: {pos['principal']:.4f} SUI")
                print(f"  Reward: {pos['estimated_reward']:.6f} SUI")
                print(f"  Status: {pos['status']}")
                print()
        else:
            print("\nNo staking positions found")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_strategy(args):
    """Evaluate the Infinite Money Glitch strategy."""
    if not args.address:
        print("Error: --address required")
        sys.exit(1)

    defi = SuiDefiAgent(address=args.address)

    print("Evaluating strategy: The Infinite Money Glitch")
    print("=" * 50)

    try:
        strategy = defi.evaluate_strategy()

        print(f"Portfolio value:       ${strategy['portfolio_usd']:.2f}")
        print(f"Staking positions:     {strategy['staking_positions']}")
        print(f"Daily staking reward:  {strategy['daily_staking_reward_sui']:.6f} SUI (${strategy['daily_staking_reward_usd']:.4f})")
        print(f"Daily operational cost: ${strategy['daily_cost_usd']:.4f}")
        print(f"Daily profit:          ${strategy['daily_profit_usd']:+.4f}")
        print(f"Profitable:            {'YES' if strategy['is_profitable'] else 'NO'}")
        print(f"Recommendation:        {strategy['recommendation']}")

        status = "ACTIVE" if strategy['is_profitable'] else "BUILDING"
        print(f"\nInfinite Money Glitch: {status}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_dashboard(args):
    """Show P&L dashboard."""
    tracker = CostTracker()

    # Load from saved report if exists
    try:
        with open("pilot_report.json", "r") as f:
            data = json.load(f)
        pnl = data.get("pnl", {})
        print("P&L Dashboard (from saved report)")
        print("=" * 50)
        print(f"Revenue:  ${pnl.get('total_revenue_usd', 0):>10.4f}")
        print(f"Costs:    ${pnl.get('total_costs_usd', 0):>10.4f}")
        print(f"Net P&L:  ${pnl.get('net_pnl_usd', 0):>+10.4f}")
        print(f"Status:   {'PROFITABLE' if pnl.get('is_profitable') else 'BUILDING'}")
    except FileNotFoundError:
        print("No saved report found. Run the demo first:")
        print("  python demo.py --address 0x...")


def cmd_duplicates(args):
    """Find duplicate files."""
    target = args.dir or str(Path.home() / "Downloads")
    sm = SystemManager(watch_dirs=[target], dry_run=True)

    print(f"Scanning for duplicates: {target}")
    dupes = sm.find_duplicates(target)

    if dupes:
        total_waste = 0
        for fhash, paths in dupes:
            size = Path(paths[0]).stat().st_size if Path(paths[0]).exists() else 0
            waste = size * (len(paths) - 1)
            total_waste += waste
            print(f"\n  Hash: {fhash[:16]}... ({len(paths)} copies, {size/1024:.1f} KB each)")
            for p in paths:
                print(f"    {p}")
        print(f"\nTotal duplicates: {sum(len(p)-1 for _,p in dupes)} files")
        print(f"Space wasted: {total_waste/1024/1024:.1f} MB")
    else:
        print("No duplicates found.")


def main():
    parser = argparse.ArgumentParser(description="SuiPilot CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # scan
    s = sub.add_parser("scan", help="Scan directory for disk usage")
    s.add_argument("--dir", default="", help="Directory to scan")

    # organize
    o = sub.add_parser("organize", help="Organize files into categories")
    o.add_argument("--dir", default="", help="Directory to organize")
    o.add_argument("--execute", action="store_true", help="Actually move files (not dry run)")

    # portfolio
    p = sub.add_parser("portfolio", help="Check Sui DeFi portfolio")
    p.add_argument("--address", required=True, help="Sui wallet address")

    # strategy
    st = sub.add_parser("strategy", help="Evaluate Infinite Money Glitch")
    st.add_argument("--address", required=True, help="Sui wallet address")

    # dashboard
    sub.add_parser("dashboard", help="Show P&L dashboard")

    # duplicates
    d = sub.add_parser("duplicates", help="Find duplicate files")
    d.add_argument("--dir", default="", help="Directory to scan")

    args = parser.parse_args()
    commands = {
        "scan": cmd_scan,
        "organize": cmd_organize,
        "portfolio": cmd_portfolio,
        "strategy": cmd_strategy,
        "dashboard": cmd_dashboard,
        "duplicates": cmd_duplicates,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
