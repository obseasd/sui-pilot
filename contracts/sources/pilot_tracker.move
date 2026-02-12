/// SuiPilot - On-Chain Agent Activity & P&L Tracker
///
/// Records agent operations, costs, and revenue on Sui.
/// Implements the "Infinite Money Glitch" verification:
/// anyone can check if the agent is self-sustaining.
module sui_pilot::pilot_tracker {
    use std::string::String;
    use sui::event;
    use sui::balance::{Self, Balance};
    use sui::sui::SUI;
    use sui::coin::{Self, Coin};

    /// The agent's on-chain profile and P&L tracker.
    public struct AgentProfile has key, store {
        id: UID,
        agent_name: String,
        total_actions: u64,
        total_cost_mist: u64,
        total_revenue_mist: u64,
        treasury: Balance<SUI>,
        created_at: u64,
        last_action_at: u64,
    }

    /// Record of a single agent operation.
    public struct ActionLog has key, store {
        id: UID,
        agent_id: address,
        action_type: String,
        description: String,
        cost_mist: u64,
        revenue_mist: u64,
        timestamp: u64,
    }

    // Events

    public struct AgentCreated has copy, drop {
        agent_id: address,
        agent_name: String,
    }

    public struct ActionRecorded has copy, drop {
        agent_id: address,
        action_type: String,
        cost_mist: u64,
        revenue_mist: u64,
        total_pnl_mist: u64,
    }

    public struct ProfitMilestone has copy, drop {
        agent_id: address,
        total_revenue_mist: u64,
        total_cost_mist: u64,
        net_profit_mist: u64,
    }

    /// Create a new agent profile.
    public entry fun create_agent(
        agent_name: String,
        clock_timestamp: u64,
        ctx: &mut TxContext,
    ) {
        let profile = AgentProfile {
            id: object::new(ctx),
            agent_name,
            total_actions: 0,
            total_cost_mist: 0,
            total_revenue_mist: 0,
            treasury: balance::zero<SUI>(),
            created_at: clock_timestamp,
            last_action_at: clock_timestamp,
        };
        let agent_addr = object::uid_to_address(&profile.id);
        event::emit(AgentCreated {
            agent_id: agent_addr,
            agent_name: profile.agent_name,
        });
        transfer::public_share_object(profile);
    }

    /// Record an agent action with associated cost/revenue.
    public entry fun record_action(
        profile: &mut AgentProfile,
        action_type: String,
        description: String,
        cost_mist: u64,
        revenue_mist: u64,
        timestamp: u64,
        ctx: &mut TxContext,
    ) {
        let agent_addr = object::uid_to_address(&profile.id);

        let log = ActionLog {
            id: object::new(ctx),
            agent_id: agent_addr,
            action_type,
            description,
            cost_mist,
            revenue_mist,
            timestamp,
        };

        profile.total_actions = profile.total_actions + 1;
        profile.total_cost_mist = profile.total_cost_mist + cost_mist;
        profile.total_revenue_mist = profile.total_revenue_mist + revenue_mist;
        profile.last_action_at = timestamp;

        let total_pnl = if (profile.total_revenue_mist > profile.total_cost_mist) {
            profile.total_revenue_mist - profile.total_cost_mist
        } else {
            0
        };

        event::emit(ActionRecorded {
            agent_id: agent_addr,
            action_type: log.action_type,
            cost_mist,
            revenue_mist,
            total_pnl_mist: total_pnl,
        });

        // Emit milestone every 100 actions
        if (profile.total_actions % 100 == 0) {
            event::emit(ProfitMilestone {
                agent_id: agent_addr,
                total_revenue_mist: profile.total_revenue_mist,
                total_cost_mist: profile.total_cost_mist,
                net_profit_mist: total_pnl,
            });
        };

        transfer::public_share_object(log);
    }

    /// Deposit SUI into the agent's treasury.
    public entry fun fund_agent(
        profile: &mut AgentProfile,
        payment: Coin<SUI>,
    ) {
        let bal = coin::into_balance(payment);
        balance::join(&mut profile.treasury, bal);
    }

    /// Check if the agent is profitable (the infinite money glitch).
    public fun is_profitable(profile: &AgentProfile): bool {
        profile.total_revenue_mist > profile.total_cost_mist
    }

    /// Get net P&L in MIST.
    public fun net_pnl(profile: &AgentProfile): u64 {
        if (profile.total_revenue_mist > profile.total_cost_mist) {
            profile.total_revenue_mist - profile.total_cost_mist
        } else {
            0
        }
    }

    /// Get total actions count.
    public fun action_count(profile: &AgentProfile): u64 {
        profile.total_actions
    }
}
