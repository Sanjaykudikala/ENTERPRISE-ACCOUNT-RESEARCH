from langgraph.graph import StateGraph, END
from state import AgentState
from nodes import (
    serp_api_node,
    llm_baseline_node,
    linkedin_node,
    evaluator_node,
    final_analysis_node,
)

def build_graph():
    graph_builder = StateGraph(AgentState)
    graph_builder.add_node("serp_api",      serp_api_node)
    graph_builder.add_node("llm_baseline",  llm_baseline_node)
    graph_builder.add_node("linkedin",      linkedin_node)
    graph_builder.add_node("evaluator",     evaluator_node)
    graph_builder.add_node("final_analysis",final_analysis_node)
    graph_builder.set_entry_point("serp_api")
    graph_builder.add_edge("serp_api",      "llm_baseline")
    graph_builder.add_edge("llm_baseline",  "linkedin")
    graph_builder.add_edge("linkedin",      "evaluator")
    graph_builder.add_edge("evaluator",     "final_analysis")
    graph_builder.add_edge("final_analysis", END)

    return graph_builder.compile()
