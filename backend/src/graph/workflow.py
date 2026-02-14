#brings state and nodes together: DAG
from langgraph.graph import StateGraph, END
from backend.src.graph.state import VideoAuditState

from backend.src.graph.nodes import (
    index_video_node, audio_content_node
)

def create_graph():
    """
    constructs and complies the langgraph workflow
    Returns:
    Compiled Graph: runnable graph object
    """
    workflow = StateGraph(VideoAuditState)
    workflow.add_node("indexer", index_video_node)
    workflow.add_node("auditor", audio_content_node)
    workflow.set_entry_point("indexer")
    workflow.add_edge("indexer", "auditor")
    workflow.add_edge("auditor", END)
    #compile the graph
    return workflow.compile()

app = create_graph()

