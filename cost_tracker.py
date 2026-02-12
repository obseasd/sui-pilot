"""
SuiPilot - Cost Tracker with On-Chain Logging

Tracks all agent operational costs and revenue on-chain via Move contract.
Implements the "Infinite Money Glitch" - the agent must earn more than it spends.
"""
import json
import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Literal
from datetime import datetime

log = logging.getLogger("suipilot.costs")


@dataclass
class CostEntry:
    timestamp: float
    category: str  # gas, api, compute, storage
    amount_usd: float
    amount_sui: float = 0.0
    description: str = ""
    tx_digest: Optional[str] = None


@dataclass
class RevenueEntry:
    timestamp: float
    source: str  # staking, trading, tasks, tips
    amount_usd: float
    amount_sui: float = 0.0
    description: str = ""
    tx_digest: Optional[str] = None


class CostTracker:
    """Tracks agent costs and revenue for the Infinite Money Glitch."""

    def __init__(self):
        self.costs: list[CostEntry] = []
        self.revenues: list[RevenueEntry] = []
        self._start_time = time.time()

    def add_cost(
        self,
        category: str,
        amount_usd: float,
        amount_sui: float = 0.0,
        description: str = "",
    ):
        entry = CostEntry(
            timestamp=time.time(),
            category=category,
            amount_usd=amount_usd,
            amount_sui=amount_sui,
            description=description,
        )
        self.costs.append(entry)
        log.debug(f"Cost: ${amount_usd:.4f} ({category}) - {description}")

    def add_revenue(
        self,
        source: str,
        amount_usd: float,
        amount_sui: float = 0.0,
        description: str = "",
    ):
        entry = RevenueEntry(
            timestamp=time.time(),
            source=source,
            amount_usd=amount_usd,
            amount_sui=amount_sui,
            description=description,
        )
        self.revenues.append(entry)
        log.info(f"Revenue: +${amount_usd:.4f} ({source}) - {description}")

    @property
    def total_costs(self) -> float:
        return sum(c.amount_usd for c in self.costs)

    @property
    def total_revenue(self) -> float:
        return sum(r.amount_usd for r in self.revenues)

    @property
    def net_pnl(self) -> float:
        return self.total_revenue - self.total_costs

    @property
    def is_profitable(self) -> bool:
        return self.net_pnl > 0

    @property
    def uptime_hours(self) -> float:
        return (time.time() - self._start_time) / 3600

    def costs_by_category(self) -> dict[str, float]:
        cats: dict[str, float] = {}
        for c in self.costs:
            cats[c.category] = cats.get(c.category, 0) + c.amount_usd
        return dict(sorted(cats.items(), key=lambda x: -x[1]))

    def revenue_by_source(self) -> dict[str, float]:
        sources: dict[str, float] = {}
        for r in self.revenues:
            sources[r.source] = sources.get(r.source, 0) + r.amount_usd
        return dict(sorted(sources.items(), key=lambda x: -x[1]))

    def hourly_rate(self) -> dict:
        hours = max(self.uptime_hours, 0.01)
        return {
            "cost_per_hour": self.total_costs / hours,
            "revenue_per_hour": self.total_revenue / hours,
            "profit_per_hour": self.net_pnl / hours,
        }

    def get_pnl_report(self) -> dict:
        return {
            "uptime_hours": round(self.uptime_hours, 2),
            "total_costs_usd": round(self.total_costs, 4),
            "total_revenue_usd": round(self.total_revenue, 4),
            "net_pnl_usd": round(self.net_pnl, 4),
            "is_profitable": self.is_profitable,
            "costs_breakdown": self.costs_by_category(),
            "revenue_breakdown": self.revenue_by_source(),
            "hourly": self.hourly_rate(),
            "transactions": len(self.costs) + len(self.revenues),
        }

    def format_dashboard(self) -> str:
        r = self.get_pnl_report()
        status = "PROFITABLE" if r["is_profitable"] else "UNPROFITABLE"
        lines = [
            f"{'=' * 50}",
            f"  SuiPilot P&L Dashboard",
            f"  Status: {status} | Uptime: {r['uptime_hours']:.1f}h",
            f"{'=' * 50}",
            f"  Revenue:  ${r['total_revenue_usd']:>10.4f}",
            f"  Costs:    ${r['total_costs_usd']:>10.4f}",
            f"  Net P&L:  ${r['net_pnl_usd']:>+10.4f}",
            f"{'─' * 50}",
            f"  Revenue breakdown:",
        ]
        for source, amount in r["revenue_breakdown"].items():
            lines.append(f"    {source:<15} ${amount:.4f}")
        lines.append(f"  Cost breakdown:")
        for cat, amount in r["costs_breakdown"].items():
            lines.append(f"    {cat:<15} ${amount:.4f}")
        lines.append(f"{'─' * 50}")
        hourly = r["hourly"]
        lines.append(f"  Hourly rate: ${hourly['profit_per_hour']:+.4f}/hr")
        lines.append(f"  Projected daily: ${hourly['profit_per_hour'] * 24:+.2f}/day")
        lines.append(f"{'=' * 50}")
        return "\n".join(lines)
