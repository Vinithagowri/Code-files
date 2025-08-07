import requests
from config.settings import OCR_SERVICE_URL

def ocr_extraction_node(state):
    response = requests.post(OCR_SERVICE_URL, files={"file": state["file"]})
    return {"text": response.json()["text"]}
