from langgraph.graph import StateGraph, END
from services.ocr_service import ocr_extraction_node
from services.chunking_service import chunking_node
from services.vectorization_service import vectorization_node

def build_pipeline_graph():
    state_schema = {
        "file": bytes,
        "text": str,
        "chunks": list,
        "embeddings": list
    }

    builder = StateGraph(state_schema)

    builder.add_node("ocr", ocr_extraction_node)
    builder.add_node("chunk", chunking_node)
    builder.add_node("vectorize", vectorization_node)

    builder.set_entry_point("ocr")
    builder.add_edge("ocr", "chunk")
    builder.add_edge("chunk", "vectorize")
    builder.add_edge("vectorize", END)

    return builder.compile()
