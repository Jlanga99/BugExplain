import json
import chromadb
from sentence_transformers import SentenceTransformer

# Load lightweight embedding model (safe for low RAM)
model = SentenceTransformer("sentence-transformers/paraphrase-MiniLM-L3-v2")

# Initialize Chroma vector DB
chroma_client = chromadb.PersistentClient(path="data/processed/embeddings")

collection = chroma_client.get_or_create_collection(
    name="bugs",
    metadata={"hnsw:space": "cosine"}  # use cosine similarity
)

# Load raw bug samples
with open("data/raw/sample_bugs.json", "r", encoding="utf-8") as f:
    bugs = json.load(f)

# Prepare documents & embeddings
documents = []
embeddings = []
ids = []

for bug in bugs:
    text = bug["title"] + " " + bug["body"]

    # Normalize embedding for better ranking
    emb = model.encode(text, normalize_embeddings=True).tolist()

    documents.append(text)
    embeddings.append(emb)
    ids.append(f"{bug['id']}")   # cleaner ID (bug001, bug002...)

# Insert into Chroma (replaces duplicates automatically)
collection.add(
    documents=documents,
    embeddings=embeddings,
    ids=ids
)

print("[OK] Ingestion complete! Vector index is ready.")
