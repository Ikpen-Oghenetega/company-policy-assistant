
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.ingestion import ingest_policies


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DB_DIR = PROJECT_ROOT / "data" / "chroma_db"

COLLECTION_NAME = "company_policies"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Number of chunks to retrieve per question
TOP_K = 5


# --------------------------------------------------
# 2. INITIALISE THE EMBEDDING MODEL
# --------------------------------------------------

print("Loading embedding model...")

embedding_model = SentenceTransformer(EMBEDDING_MODEL)

print("Embedding model loaded successfully!")


# --------------------------------------------------
# 3. INITIALISE CHROMADB
# --------------------------------------------------

client = chromadb.PersistentClient(
    path=str(DB_DIR)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


# --------------------------------------------------
# 4. GENERATE EMBEDDINGS
# --------------------------------------------------

def generate_embeddings(texts):
    """
    Convert a list of texts into numerical vectors.
    """

    embeddings = embedding_model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embeddings.tolist()


# --------------------------------------------------
# 5. STORE POLICY CHUNKS
# --------------------------------------------------

def build_vector_database():
    """
    Process policy documents, generate embeddings
    and store them in ChromaDB.
    """

    print("\nLoading policy chunks...")

    chunks = ingest_policies()

    if not chunks:
        raise ValueError("No policy chunks were generated.")

    print(f"Total chunks loaded: {len(chunks)}")

    # Rebuild the collection to prevent duplicate records
    existing_ids = collection.get()["ids"]

    if existing_ids:
        collection.delete(ids=existing_ids)

    print("\nGenerating embeddings...")

    texts = [
        chunk["embedding_text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(texts)

    print("Embeddings generated!")

    # Prepare unique IDs
    ids = [
        (
            f"{chunk['doc_id']}_"
            f"section_{chunk['section']}_"
            f"part_{chunk['part']}"
        )
        for chunk in chunks
    ]

    # Store original text and citation metadata
    metadatas = [
        {
            "doc_id": chunk["doc_id"],
            "section": chunk["section"],
            "heading": chunk["heading"],
            "part": chunk["part"],
            "original_text": chunk["text"]
        }
        for chunk in chunks
    ]

    # Insert into ChromaDB
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas
    )

    print("\nVector database created successfully!")

    print(f"Stored records: {collection.count()}")

    return collection.count()


# --------------------------------------------------
# 6. RETRIEVE RELEVANT POLICY CHUNKS
# --------------------------------------------------

def retrieve_documents(question, top_k=TOP_K):
    """
    Search the vector database for policy chunks
    relevant to the employee's question.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if collection.count() == 0:
        raise RuntimeError(
            "Vector database is empty. Run ingestion first."
        )

    query_embedding = generate_embeddings([question])

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    retrieved_chunks = []

    for i in range(len(results["ids"][0])):

        metadata = results["metadatas"][0][i]

        retrieved_chunks.append({
            "doc_id": metadata["doc_id"],
            "section": metadata["section"],
            "heading": metadata["heading"],
            "text": metadata["original_text"],
            "distance": results["distances"][0][i]
        })

    return retrieved_chunks


# --------------------------------------------------
# 7. TEST THE RETRIEVAL SYSTEM
# --------------------------------------------------

if __name__ == "__main__":

    build_vector_database()

    print("\n" + "=" * 50)
    print("TESTING SEMANTIC RETRIEVAL")
    print("=" * 50)

    test_question = "How many days of annual leave do employees receive?"

    print(f"\nQuestion: {test_question}")

    results = retrieve_documents(test_question)

    for index, result in enumerate(results, start=1):

        print(f"\nRESULT {index}")
        print("-" * 40)

        print(f"Document: {result['doc_id']}")
        print(f"Section: {result['section']}")
        print(f"Heading: {result['heading']}")
        print(f"Distance: {result['distance']:.4f}")
        print(f"Content: {result['text']}")
