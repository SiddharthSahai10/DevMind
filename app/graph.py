import sqlite3
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from .state import DevMindState
from .nodes import (perception_node, memory_node, supervisor_node, research_node, fix_node, guardrail_node,
                    approval_node, execution_node, synthesizer_node, route_after_supervisor, route_after_research,
                    route_after_guardrail, route_after_approval)

conn = sqlite3.connect(database="devmind.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(DevMindState)

graph.add_node("perception_node", perception_node)
graph.add_node("memory_node", memory_node)
graph.add_node("supervisor_node", supervisor_node)
graph.add_node("research_node", research_node)
graph.add_node("fix_node", fix_node)
graph.add_node("guardrail_node", guardrail_node)
graph.add_node("approval_node", approval_node)
graph.add_node("execution_node", execution_node)
graph.add_node("synthesizer_node", synthesizer_node)

graph.add_edge(START, "perception_node")
graph.add_edge("perception_node", "memory_node")
graph.add_edge("memory_node", "supervisor_node")
graph.add_conditional_edges("supervisor_node", route_after_supervisor)
graph.add_conditional_edges("research_node", route_after_research)
graph.add_edge("fix_node", "guardrail_node")
graph.add_conditional_edges("guardrail_node", route_after_guardrail)
graph.add_conditional_edges("approval_node", route_after_approval)
graph.add_edge("execution_node", "synthesizer_node")
graph.add_edge("synthesizer_node", END)

devmind_graph = graph.compile(checkpointer=checkpointer)
