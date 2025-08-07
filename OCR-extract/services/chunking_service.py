import requests
from config.settings import CHUNKING_SERVICE_URL

def chunking_node(state):
    response = requests.post(CHUNKING_SERVICE_URL, json={"text": state["text"]})
    return {"chunks": response.json()["chunks"]}
