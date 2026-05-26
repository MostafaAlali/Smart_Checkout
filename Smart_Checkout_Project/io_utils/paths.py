import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # io_utils
ROOT_DIR = os.path.dirname(BASE_DIR)                   # project root

def candidates(rel: str):
    return [
        os.path.join(ROOT_DIR, "models", rel),
        os.path.join(os.getcwd(), "models", rel),
        rel
    ]

def find_first_existing(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None
