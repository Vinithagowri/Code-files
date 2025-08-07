from graph.pipeline_graph import build_pipeline_graph

if __name__ == "__main__":
    file_path = "example.pdf"
    with open(file_path, "rb") as f:
        file_bytes = f.read()

    graph = build_pipeline_graph()
    result = graph.invoke({"file": file_bytes})
    print("Embeddings:", result["embeddings"])
