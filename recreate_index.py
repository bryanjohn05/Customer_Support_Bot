import os
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv

load_dotenv()

INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

# 1️⃣ Delete old index (1536-dim)
if INDEX_NAME in pc.list_indexes().names():
    print(f"Deleting index: {INDEX_NAME}")
    pc.delete_index(INDEX_NAME)

# 2️⃣ Create new index with CORRECT dimension
print("Creating index with dimension = 3072")

pc.create_index(
    name=INDEX_NAME,
    dimension=3072,              # 🔥 MUST MATCH AZURE EMBEDDINGS
    metric="cosine",
    spec=ServerlessSpec(
        cloud="aws",
        region="us-east-1"        # use the region your Pinecone project uses
    )
)

print("✅ Pinecone index recreated successfully.")
