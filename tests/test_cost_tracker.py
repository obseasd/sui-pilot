"""Tests for SuiPilot cost tracker."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cost_tracker import CostTracker


def test_empty_tracker():
    t = CostTracker()
    assert t.total_costs == 0
    assert t.total_revenue == 0
    assert t.net_pnl == 0
    assert not t.is_profitable


def test_add_cost():
    t = CostTracker()
    t.add_cost("gas", 0.005, 0.003, "Transaction gas")
    assert t.total_costs == 0.005
    assert len(t.costs) == 1


def test_add_revenue():
    t = CostTracker()
    t.add_revenue("staking", 0.018, 0.012, "Staking reward")
    assert t.total_revenue == 0.018
    assert len(t.revenues) == 1


def test_profitability():
    t = CostTracker()
    t.add_revenue("staking", 0.020)
    t.add_cost("gas", 0.005)
    assert t.is_profitable
    assert t.net_pnl == 0.015


def test_unprofitable():
    t = CostTracker()
    t.add_revenue("staking", 0.005)
    t.add_cost("gas", 0.020)
    assert not t.is_profitable


def test_costs_by_category():
    t = CostTracker()
    t.add_cost("gas", 0.005)
    t.add_cost("gas", 0.003)
    t.add_cost("compute", 0.001)

    cats = t.costs_by_category()
    assert cats["gas"] == 0.008
    assert cats["compute"] == 0.001


def test_revenue_by_source():
    t = CostTracker()
    t.add_revenue("staking", 0.010)
    t.add_revenue("staking", 0.005)
    t.add_revenue("trading", 0.003)

    sources = t.revenue_by_source()
    assert sources["staking"] == 0.015
    assert sources["trading"] == 0.003


def test_pnl_report():
    t = CostTracker()
    t.add_cost("gas", 0.005)
    t.add_revenue("staking", 0.020)

    report = t.get_pnl_report()
    assert report["total_costs_usd"] == 0.005
    assert report["total_revenue_usd"] == 0.02
    assert report["net_pnl_usd"] == 0.015
    assert report["is_profitable"]


def test_dashboard_format():
    t = CostTracker()
    t.add_cost("gas", 0.005)
    t.add_revenue("staking", 0.020)

    dashboard = t.format_dashboard()
    assert "PROFITABLE" in dashboard
    assert "Revenue" in dashboard
    assert "Costs" in dashboard
