from sentence_transformers import SentenceTransformer
from app.utils.preprocess import clean_text

# Use the same lightweight model as ingestion
model = SentenceTransformer("sentence-transformers/paraphrase-MiniLM-L3-v2")

def embed_text(text: str):
    # Clean text before embedding
    cleaned = clean_text(text)

    # Normalize embeddings for better cosine similarity
    embedding = model.encode(cleaned, normalize_embeddings=True)

    return embedding.tolist()
