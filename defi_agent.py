"""
SuiPilot - DeFi Agent for Sui Blockchain

Autonomous agent that interacts with Sui DeFi protocols:
- Checks wallet balances and portfolio
- Executes token swaps via DEX aggregators
- Stakes SUI for yield
- Tracks P&L and generates reports
- Pays for its own operational costs
"""
import json
import time
import logging
import requests
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

log = logging.getLogger("suipilot.defi")

SUI_TESTNET_RPC = "https://fullnode.testnet.sui.io:443"
SUI_MAINNET_RPC = "https://fullnode.mainnet.sui.io:443"

# Deployed contract address (Sui Testnet)
SUIPILOT_PACKAGE_ID = "0xe3b4ef0f0c31c73e3af8353a3ab223148a8481b12e38345b3d33373e6cd915e1"

# Well-known Sui token types
SUI_COIN = "0x2::sui::SUI"
USDC_COIN = "0xdba34672e30cb065b1f93e3ab55318768fd6fef66c15942c9f7cb846e2f900e7::usdc::USDC"

# SUI denominations
MIST_PER_SUI = 1_000_000_000


@dataclass
class TokenBalance:
    coin_type: str
    symbol: str
    balance: int  # in smallest unit
    decimals: int = 9
    usd_value: Optional[float] = None

    @property
    def human_balance(self) -> float:
        return self.balance / (10 ** self.decimals)


@dataclass
class TradeRecord:
    timestamp: float
    action: str  # buy, sell, stake, unstake
    from_token: str
    to_token: str
    from_amount: float
    to_amount: float
    tx_digest: Optional[str] = None
    gas_cost: float = 0.0
    pnl: float = 0.0


@dataclass
class Portfolio:
    balances: list[TokenBalance] = field(default_factory=list)
    total_usd: float = 0.0
    trades: list[TradeRecord] = field(default_factory=list)
    total_pnl: float = 0.0
    total_gas_spent: float = 0.0

    def summary(self) -> str:
        lines = ["Portfolio Summary:"]
        for b in self.balances:
            usd_str = f" (${b.usd_value:.2f})" if b.usd_value else ""
            lines.append(f"  {b.symbol}: {b.human_balance:.4f}{usd_str}")
        lines.append(f"  Total USD: ${self.total_usd:.2f}")
        lines.append(f"  P&L: ${self.total_pnl:+.2f}")
        lines.append(f"  Gas spent: ${self.total_gas_spent:.4f}")
        return "\n".join(lines)


class SuiDefiAgent:
    """Autonomous DeFi agent operating on Sui."""

    def __init__(
        self,
        rpc_url: str = SUI_TESTNET_RPC,
        address: Optional[str] = None,
        private_key: Optional[str] = None,
    ):
        self.rpc_url = rpc_url
        self.address = address
        self.private_key = private_key
        self.session = requests.Session()
        self.portfolio = Portfolio()
        self._req_id = 0
        self._price_cache: dict[str, tuple[float, float]] = {}  # symbol -> (price, timestamp)

    def _rpc(self, method: str, params: list) -> dict:
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": self._req_id, "method": method, "params": params}
        resp = self.session.post(self.rpc_url, json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if "error" in result:
            raise RuntimeError(f"RPC error: {result['error']}")
        return result.get("result", {})

    def get_sui_balance(self) -> TokenBalance:
        """Get SUI balance for the configured address."""
        if not self.address:
            return TokenBalance(SUI_COIN, "SUI", 0)

        result = self._rpc("suix_getBalance", [self.address, SUI_COIN])
        balance = int(result.get("totalBalance", 0))
        price = self._get_price("sui")

        return TokenBalance(
            coin_type=SUI_COIN,
            symbol="SUI",
            balance=balance,
            decimals=9,
            usd_value=balance / MIST_PER_SUI * price if price else None,
        )

    def get_all_balances(self) -> list[TokenBalance]:
        """Get all token balances."""
        if not self.address:
            return []

        result = self._rpc("suix_getAllBalances", [self.address])
        balances = []
        for item in result:
            coin_type = item.get("coinType", "")
            symbol = coin_type.split("::")[-1] if "::" in coin_type else "?"
            balance = int(item.get("totalBalance", 0))
            balances.append(TokenBalance(
                coin_type=coin_type,
                symbol=symbol,
                balance=balance,
            ))
        return balances

    def get_staking_positions(self) -> list[dict]:
        """Get current staking positions."""
        if not self.address:
            return []

        try:
            result = self._rpc("suix_getStakes", [self.address])
            positions = []
            for stake in result:
                for s in stake.get("stakes", []):
                    positions.append({
                        "validator": stake.get("validatorAddress", "?"),
                        "principal": int(s.get("principal", 0)) / MIST_PER_SUI,
                        "estimated_reward": int(s.get("estimatedReward", 0)) / MIST_PER_SUI,
                        "status": s.get("status", "?"),
                        "stake_request_epoch": s.get("stakeRequestEpoch"),
                    })
            return positions
        except Exception as e:
            log.error(f"Failed to get staking positions: {e}")
            return []

    def _get_price(self, token_id: str = "sui") -> float:
        """Get token price from CoinGecko (with 60s cache)."""
        now = time.time()
        if token_id in self._price_cache:
            price, ts = self._price_cache[token_id]
            if now - ts < 60:
                return price

        try:
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={token_id}&vs_currencies=usd"
            resp = self.session.get(url, timeout=10)
            price = resp.json().get(token_id, {}).get("usd", 0.0)
            self._price_cache[token_id] = (price, now)
            return price
        except Exception:
            return self._price_cache.get(token_id, (0.0, 0))[0]

    def refresh_portfolio(self) -> Portfolio:
        """Refresh full portfolio state."""
        balances = self.get_all_balances()
        sui_price = self._get_price("sui")

        total_usd = 0.0
        for b in balances:
            if b.symbol == "SUI":
                b.usd_value = b.human_balance * sui_price
                total_usd += b.usd_value

        self.portfolio.balances = balances
        self.portfolio.total_usd = total_usd
        return self.portfolio

    def calculate_operational_cost(self, hours: float = 24) -> dict:
        """Estimate operational costs for running the agent."""
        # Rough estimates for a 24h period
        api_calls_per_hour = 60  # price checks, balance checks, etc.
        avg_gas_per_tx = 0.005  # SUI
        txs_per_hour = 2  # trades, stakes

        gas_cost = txs_per_hour * hours * avg_gas_per_tx
        sui_price = self._get_price("sui")

        return {
            "period_hours": hours,
            "estimated_gas_sui": gas_cost,
            "estimated_gas_usd": gas_cost * sui_price,
            "api_calls": int(api_calls_per_hour * hours),
            "transactions": int(txs_per_hour * hours),
            "sui_price": sui_price,
        }

    def evaluate_strategy(self) -> dict:
        """Evaluate whether the agent is profitable (the infinite money glitch)."""
        self.refresh_portfolio()
        costs = self.calculate_operational_cost(24)
        staking = self.get_staking_positions()

        daily_staking_reward = sum(p.get("estimated_reward", 0) for p in staking)
        daily_cost = costs["estimated_gas_usd"]

        return {
            "portfolio_usd": self.portfolio.total_usd,
            "daily_staking_reward_sui": daily_staking_reward,
            "daily_staking_reward_usd": daily_staking_reward * costs["sui_price"],
            "daily_cost_usd": daily_cost,
            "daily_profit_usd": daily_staking_reward * costs["sui_price"] - daily_cost,
            "is_profitable": daily_staking_reward * costs["sui_price"] > daily_cost,
            "staking_positions": len(staking),
            "recommendation": self._get_recommendation(staking, costs),
        }

    def _get_recommendation(self, staking: list, costs: dict) -> str:
        sui_balance = next(
            (b.human_balance for b in self.portfolio.balances if b.symbol == "SUI"), 0
        )
        if not staking and sui_balance > 1:
            return f"STAKE: {sui_balance - 0.5:.2f} SUI available for staking"
        elif sui_balance < 0.1:
            return "LOW BALANCE: Need more SUI to cover gas costs"
        else:
            return "HOLD: Current strategy is active"

    def get_status(self) -> dict:
        return {
            "address": self.address or "not configured",
            "rpc": self.rpc_url,
            "portfolio": {
                "balances": [
                    {"symbol": b.symbol, "amount": b.human_balance, "usd": b.usd_value}
                    for b in self.portfolio.balances
                ],
                "total_usd": self.portfolio.total_usd,
            },
            "pnl": self.portfolio.total_pnl,
            "trades": len(self.portfolio.trades),
        }
