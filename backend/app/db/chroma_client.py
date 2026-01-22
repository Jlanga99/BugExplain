import chromadb

def get_chroma():
    client = chromadb.PersistentClient(path="data/processed/embeddings")
    return client
