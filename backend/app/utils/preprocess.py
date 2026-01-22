import re

def clean_text(text: str):
    text = re.sub(r"\s+", " ", text).strip()
    return text
