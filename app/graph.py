import sqlite3
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from .state import DevMindState
from .nodes import perception_node, memory_node, supervisor_node, route_after_supervisor, research_node, synthesizer_node

conn = sqlite3.connect(database="devmind.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=conn)

graph = StateGraph(DevMindState)

graph.add_node("perception_node", perception_node)
graph.add_node("memory_node", memory_node)
graph.add_node("supervisor_node", supervisor_node)
graph.add_node("research_node", research_node)
graph.add_node("synthesizer_node", synthesizer_node)

graph.add_edge(START, "perception_node")
graph.add_edge("perception_node", "memory_node")
graph.add_edge("memory_node", "supervisor_node")
graph.add_conditional_edges("supervisor_node", route_after_supervisor)
graph.add_edge("research_node", "synthesizer_node")
graph.add_edge("synthesizer_node", END)

devmind_graph = graph.compile(checkpointer=checkpointer)
