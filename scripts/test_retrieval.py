import chromadb
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
chroma_client = chromadb.PersistentClient(path="data/processed/embeddings")
collection = chroma_client.get_or_create_collection("bugs")

query = "App crashing when logging in"
query_emb = model.encode(query).tolist()

results = collection.query(
    query_embeddings=[query_emb],
    n_results=2
)

print("Query:", query)
print("\nTop matches:")
for doc in results["documents"][0]:
    print(" -", doc)
