import os

def validate_file(file_path: str):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"{file_path} does not exist")
    if not file_path.lower().endswith((".pdf", ".jpg", ".jpeg", ".png", ".tiff")):
        raise ValueError("Unsupported file type")
