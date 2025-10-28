from sentence_transformers import SentenceTransformer
import faiss
import os
import numpy as np
from llama_cpp import Llama

# Load embedding model
embedder = SentenceTransformer("all-MiniLM-L6-v2")  # small, fast

# Load and chunk documents

def load_documents(folder_path, chunk_size=500):
    texts = []
    for filename in os.listdir(folder_path):
        with open(os.path.join(folder_path, filename), 'rb') as f:
            text = f.read()
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
            texts.extend(chunks)
    return texts

documents = load_documents("docs")

# Embed documents
document_embeddings = embedder.encode(documents, convert_to_numpy=True)

# Create FAISS index
dimension = document_embeddings.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(document_embeddings)

# Load local LLM (TinyLLaMA or LLaMA2)
llm = Llama(
    model_path="./models/tinyllama-1.1b-chat-v1.0.Q6_K.gguf",  # path to your GGUF model
    n_ctx=1024,
    n_threads=4,
    n_batch=8
)

# Query pipeline
def rag_query(question, top_k=3):
    # Embed question
    question_embedding = embedder.encode([question], convert_to_numpy=True)

    # Search
    D, I = index.search(question_embedding, top_k)
    relevant_chunks = [documents[i] for i in I[0]]

    # Concatenate context
    context = "\n".join(relevant_chunks)
    
    # Prompt the LLM
    prompt = f"""Use the context below to answer the question.

Context:
{context}

Question: {question}
Answer:"""

    output = llm(prompt, max_tokens=256)
    return output["choices"][0]["text"]

# Run it
if __name__ == "__main__":
    query = input("Ask a question: ")
    answer = rag_query(query)
    print("\nAnswer:", answer.strip())