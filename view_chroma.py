import chromadb

# Connect to your existing ChromaDB database
db_location = "./chrome_langchain_db"

client = chromadb.PersistentClient(path=db_location)


# Step 1: List all collections
collections = client.list_collections()

print("\nAvailable Collections:")
for collection in collections:
    print(collection.name)


# Step 2: Open your restaurant reviews collection
collection = client.get_collection(
    name="restaurant_reviews"
)


# Step 3: Get total number of records
total_records = collection.count()

print(f"\nTotal Records: {total_records}")


# Step 4: Retrieve stored records
results = collection.get(
    include=["documents", "metadatas", "embeddings"],
    limit=10
)


# Step 5: Display records
for i, doc_id in enumerate(results["ids"]):

    print("\n" + "=" * 60)

    print("Document ID:", doc_id)

    print("Document:", results["documents"][i])

    print("Metadata:", results["metadatas"][i])

    embedding = results["embeddings"][i]

    print("Embedding Dimensions:", len(embedding))

    print("First 10 Embedding Values:", embedding[:10])

print("\n" + "=" * 60)