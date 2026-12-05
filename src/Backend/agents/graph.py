from langgraph.graph import END, StateGraph

from src.BackendBackendagents.execution_agent import execution_agent_node
from src.BackendBackendagents.market_intel import market_intel_node
from src.BackendBackendagents.portfolio_manager import portfolio_manager_node
from src.BackendBackendagents.risk_analyst import risk_analyst_node
from src.BackendBackendagents.state import AgentGraphState
from src.BackendBackendengines.accounting import AccountingEngine
from src.BackendBackendengines.execution import ExecutionEngine
from src.BackendBackendengines.risk import RiskEngine


def _route_after_market_intel(state: AgentGraphState) -> str:
    return "error_end" if state.get("errors") else "portfolio_manager"


def _route_after_pm(state: AgentGraphState) -> str:
    if state.get("errors"):
        return "error_end"
    if not state.get("proposals"):
        return "no_trades_end"
    return "risk_analyst"


def build_portfolio_graph(
    accounting_engine: AccountingEngine | None = None,
    risk_engine: RiskEngine | None = None,
    execution_engine: ExecutionEngine | None = None,
):
    """Compile the multi-agent decision & deterministic execution workflow in LangGraph."""
    acct = accounting_engine or AccountingEngine()
    risk = risk_engine or RiskEngine()
    exec_engine = execution_engine or ExecutionEngine(risk_engine=risk)

    graph = StateGraph(AgentGraphState)
    graph.add_node("market_intel", market_intel_node)
    graph.add_node("portfolio_manager", lambda s: portfolio_manager_node(s, accounting_engine=acct))
    graph.add_node("risk_analyst", lambda s: risk_analyst_node(s, risk_engine=risk))
    graph.add_node("execution_agent", lambda s: execution_agent_node(s, execution_engine=exec_engine))

    graph.set_entry_point("market_intel")
    graph.add_conditional_edges(
        "market_intel",
        _route_after_market_intel,
        {
            "portfolio_manager": "portfolio_manager",
            "error_end": END,
        },
    )
    graph.add_conditional_edges(
        "portfolio_manager",
        _route_after_pm,
        {
            "risk_analyst": "risk_analyst",
            "no_trades_end": END,
            "error_end": END,
        },
    )
    graph.add_edge("risk_analyst", "execution_agent")
    graph.add_edge("execution_agent", END)

    return graph.compile()