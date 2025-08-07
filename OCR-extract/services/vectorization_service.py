import requests
from config.settings import VECTORIZATION_SERVICE_URL

def vectorization_node(state):
    response = requests.post(VECTORIZATION_SERVICE_URL, json={"chunks": state["chunks"]})
    return {"embeddings": response.json()["embeddings"]}
