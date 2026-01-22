from app.db.chroma_client import get_chroma

def retrieve_similar(query_embedding):
    chroma = get_chroma()
    collection = chroma.get_or_create_collection("bugs")

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5
    )
    return results
