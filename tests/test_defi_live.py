"""Live integration tests for Sui DeFi agent.

These tests require internet access and hit the real Sui testnet RPC.
Run with: pytest tests/test_defi_live.py -v
"""
import sys, os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from defi_agent import SuiDefiAgent

# Known testnet address with balance
TEST_ADDRESS = "0x3aee80fd42901aeadce34af11329e8ba4822a6e818d4f2a3654ff82946c7a91a"


@pytest.fixture
def agent():
    return SuiDefiAgent(address=TEST_ADDRESS)


def test_rpc_connection(agent):
    """Test that Sui testnet RPC is reachable."""
    result = agent._rpc("sui_getLatestCheckpointSequenceNumber", [])
    assert result is not None


def test_get_balance(agent):
    """Test balance query for known address."""
    balance = agent.get_sui_balance()
    assert balance.symbol == "SUI"
    assert balance.balance >= 0


def test_get_all_balances(agent):
    """Test all balances query."""
    balances = agent.get_all_balances()
    assert isinstance(balances, list)


def test_get_staking_positions(agent):
    """Test staking positions query."""
    positions = agent.get_staking_positions()
    assert isinstance(positions, list)


def test_portfolio_refresh(agent):
    """Test full portfolio refresh."""
    portfolio = agent.refresh_portfolio()
    assert portfolio.total_usd >= 0


def test_strategy_evaluation(agent):
    """Test strategy evaluation."""
    strategy = agent.evaluate_strategy()
    assert "portfolio_usd" in strategy
    assert "daily_cost_usd" in strategy
    assert "is_profitable" in strategy
    assert "recommendation" in strategy


def test_no_address():
    """Test graceful behavior with no address."""
    agent = SuiDefiAgent(address=None)
    balance = agent.get_sui_balance()
    assert balance.balance == 0
