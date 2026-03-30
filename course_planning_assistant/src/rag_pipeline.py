"""
Simplified RAG Pipeline using TF-IDF (no external downloads needed)
"""
import json
import os
from pathlib import Path
from typing import List, Dict, Any
import pickle
import re
from collections import Counter
import math


class Document:
    """Document class to hold text and metadata"""
    def __init__(self, content: str, metadata: Dict[str, Any]):
        self.content = content
        self.metadata = metadata
    
    def __repr__(self):
        return f"Document(metadata={self.metadata})"


class DocumentChunker:
    """Chunk documents into smaller pieces for better retrieval"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks"""
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                chunk_text = text[start:end]
                last_period = max(
                    chunk_text.rfind('. '),
                    chunk_text.rfind('.\n'),
                    chunk_text.rfind('? '),
                    chunk_text.rfind('! ')
                )
                
                if last_period > self.chunk_size - 100:
                    end = start + last_period + 1
            
            chunks.append(text[start:end].strip())
            start = end - self.chunk_overlap
        
        return chunks
    
    def chunk_document(self, doc: Document) -> List[Document]:
        """Chunk a single document into multiple smaller documents"""
        chunks = self.chunk_text(doc.content)
        chunked_docs = []
        
        for i, chunk in enumerate(chunks):
            metadata = doc.metadata.copy()
            metadata['chunk_id'] = i
            metadata['total_chunks'] = len(chunks)
            chunked_docs.append(Document(chunk, metadata))
        
        return chunked_docs


class TFIDFRetriever:
    """TF-IDF based retrieval system"""
    
    def __init__(self):
        self.documents: List[Document] = []
        self.idf: Dict[str, float] = {}
        self.tf: List[Dict[str, float]] = []
        self.vocab: set = set()
    
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization"""
        # Convert to lowercase and split on non-alphanumeric
        text = text.lower()
        tokens = re.findall(r'\b\w+\b', text)
        return tokens
    
    def _compute_tf(self, tokens: List[str]) -> Dict[str, float]:
        """Compute term frequency"""
        tf = Counter(tokens)
        max_freq = max(tf.values()) if tf else 1
        # Normalized TF
        return {term: count / max_freq for term, count in tf.items()}
    
    def _compute_idf(self):
        """Compute inverse document frequency"""
        # Count document frequency for each term
        df = Counter()
        for doc_tokens in [self._tokenize(doc.content) for doc in self.documents]:
            df.update(set(doc_tokens))
        
        # Compute IDF
        n_docs = len(self.documents)
        self.idf = {
            term: math.log(n_docs / (1 + count))
            for term, count in df.items()
        }
        self.vocab = set(self.idf.keys())
    
    def add_documents(self, documents: List[Document]):
        """Add documents to the retriever"""
        self.documents.extend(documents)
        
        # Compute TF for each document
        for doc in documents:
            tokens = self._tokenize(doc.content)
            tf = self._compute_tf(tokens)
            self.tf.append(tf)
        
        # Recompute IDF
        self._compute_idf()
        
        print(f"Added {len(documents)} documents. Total: {len(self.documents)}")
        print(f"Vocabulary size: {len(self.vocab)}")
    
    def _compute_tfidf_vector(self, tf: Dict[str, float]) -> Dict[str, float]:
        """Compute TF-IDF vector"""
        return {term: tf_val * self.idf.get(term, 0) for term, tf_val in tf.items()}
    
    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """Compute cosine similarity between two TF-IDF vectors"""
        # Get common terms
        common_terms = set(vec1.keys()) & set(vec2.keys())
        
        if not common_terms:
            return 0.0
        
        # Compute dot product
        dot_product = sum(vec1[term] * vec2[term] for term in common_terms)
        
        # Compute magnitudes
        mag1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        mag2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
        
        if mag1 == 0 or mag2 == 0:
            return 0.0
        
        return dot_product / (mag1 * mag2)
    
    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Search for top-k most relevant documents"""
        # Tokenize and compute TF for query
        query_tokens = self._tokenize(query)
        query_tf = self._compute_tf(query_tokens)
        query_tfidf = self._compute_tfidf_vector(query_tf)
        
        # Compute similarity scores
        scores = []
        for i, doc_tf in enumerate(self.tf):
            doc_tfidf = self._compute_tfidf_vector(doc_tf)
            score = self._cosine_similarity(query_tfidf, doc_tfidf)
            scores.append((score, i))
        
        # Sort by score (descending)
        scores.sort(reverse=True)
        
        # Return top-k
        results = []
        for rank, (score, idx) in enumerate(scores[:k], 1):
            results.append({
                'document': self.documents[idx],
                'score': score,
                'rank': rank
            })
        
        return results
    
    def save(self, path: str):
        """Save the retriever to disk"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        data = {
            'documents': self.documents,
            'idf': self.idf,
            'tf': self.tf,
            'vocab': self.vocab
        }
        
        with open(f"{path}.pkl", 'wb') as f:
            pickle.dump(data, f)
        
        print(f"Retriever saved to {path}.pkl")
    
    @classmethod
    def load(cls, path: str) -> 'TFIDFRetriever':
        """Load retriever from disk"""
        with open(f"{path}.pkl", 'rb') as f:
            data = pickle.load(f)
        
        retriever = cls()
        retriever.documents = data['documents']
        retriever.idf = data['idf']
        retriever.tf = data['tf']
        retriever.vocab = data['vocab']
        
        print(f"Retriever loaded from {path}.pkl ({len(retriever.documents)} documents)")
        return retriever


class RAGPipeline:
    """Complete RAG pipeline for document processing and retrieval"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunker = DocumentChunker(chunk_size, chunk_overlap)
        self.retriever = TFIDFRetriever()
    
    def load_documents_from_json(self, filepath: str) -> List[Document]:
        """Load documents from JSON file"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        documents = []
        for item in data:
            # Create content from all text fields
            content_parts = []
            
            if 'title' in item:
                content_parts.append(item['title'])
            
            if 'description' in item:
                content_parts.append(item['description'])
            
            # Add other text fields
            for key in ['prerequisites', 'co_requisites']:
                if key in item and item[key]:
                    content_parts.append(f"{key}: {item[key]}")
            
            content = '\n\n'.join(content_parts)
            
            # Metadata
            metadata = {k: v for k, v in item.items() if k not in ['description']}
            metadata['source_file'] = os.path.basename(filepath)
            
            documents.append(Document(content, metadata))
        
        return documents
    
    def ingest_documents(self, documents: List[Document]):
        """Ingest documents: chunk and index"""
        print(f"\nIngesting {len(documents)} documents...")
        
        # Step 1: Chunk documents
        print("Chunking documents...")
        chunked_docs = []
        for doc in documents:
            chunks = self.chunker.chunk_document(doc)
            chunked_docs.extend(chunks)
        
        print(f"Created {len(chunked_docs)} chunks from {len(documents)} documents")
        
        # Step 2: Add to retriever
        print("Building TF-IDF index...")
        self.retriever.add_documents(chunked_docs)
        
        print("Ingestion complete!")
    
    def retrieve(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve top-k relevant documents for a query"""
        results = self.retriever.search(query, k)
        
        # Format results with citations
        formatted_results = []
        for result in results:
            doc = result['document']
            formatted_results.append({
                'content': doc.content,
                'metadata': doc.metadata,
                'score': result['score'],
                'rank': result['rank'],
                'citation': self._format_citation(doc.metadata)
            })
        
        return formatted_results
    
    def _format_citation(self, metadata: Dict[str, Any]) -> str:
        """Format citation from metadata"""
        parts = []
        
        if 'title' in metadata:
            title = metadata['title']
            if len(title) > 80:
                title = title[:77] + "..."
            parts.append(title)
        
        if 'source_file' in metadata:
            parts.append(f"[{metadata['source_file']}]")
        
        if 'chunk_id' in metadata:
            parts.append(f"(Chunk {metadata['chunk_id']})")
        
        return " ".join(parts)
    
    def save(self, path: str):
        """Save the pipeline"""
        self.retriever.save(path)
    
    @classmethod
    def load(cls, path: str) -> 'RAGPipeline':
        """Load a saved pipeline"""
        pipeline = cls()
        pipeline.retriever = TFIDFRetriever.load(path)
        return pipeline


def build_index(
    data_dir: str = "data/raw",
    output_path: str = "data/vector_store/catalog_index",
    chunk_size: int = 1000,
    chunk_overlap: int = 200
):
    """Build the retrieval index from catalog data"""
    print("=" * 60)
    print("Building RAG Index (TF-IDF)")
    print("=" * 60)
    
    # Initialize pipeline
    pipeline = RAGPipeline(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    
    # Load all documents
    data_dir = Path(data_dir)
    all_documents = []
    
    # Load courses
    courses_file = data_dir / "courses.json"
    if courses_file.exists():
        courses = pipeline.load_documents_from_json(str(courses_file))
        all_documents.extend(courses)
        print(f"Loaded {len(courses)} courses")
    
    # Load programs
    programs_file = data_dir / "programs.json"
    if programs_file.exists():
        programs = pipeline.load_documents_from_json(str(programs_file))
        all_documents.extend(programs)
        print(f"Loaded {len(programs)} programs")
    
    # Load policies
    policies_file = data_dir / "policies.json"
    if policies_file.exists():
        policies = pipeline.load_documents_from_json(str(policies_file))
        all_documents.extend(policies)
        print(f"Loaded {len(policies)} policies")
    
    print(f"\nTotal documents: {len(all_documents)}")
    
    # Ingest documents
    pipeline.ingest_documents(all_documents)
    
    # Save index
    pipeline.save(output_path)
    
    print("=" * 60)
    print("Index building complete!")
    print("=" * 60)
    
    return pipeline


if __name__ == "__main__":
    # Build the index
    pipeline = build_index()
    
    # Test retrieval
    print("\n" + "=" * 60)
    print("Testing Retrieval")
    print("=" * 60)
    
    test_queries = [
        "What are the prerequisites for CS301 Database Systems?",
        "What courses do I need for a Computer Science major?",
        "Can I repeat a course?",
        "What is the prerequisite for CS401 Machine Learning?"
    ]
    
    for query in test_queries:
        print(f"\nQuery: {query}")
        results = pipeline.retrieve(query, k=3)
        print(f"Found {len(results)} results:")
        for i, result in enumerate(results, 1):
            print(f"\n  {i}. {result['citation']}")
            print(f"     Score: {result['score']:.4f}")
            print(f"     Content preview: {result['content'][:200].replace(chr(10), ' ')}...")
