import json
import os
import numpy as np
import google.generativeai as genai
from typing import List, Dict, Any, Tuple
from .models import Rule

class VectorStore:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.embeddings: List[np.ndarray] = []
        self.rules: List[Rule] = []
        self.model = 'models/gemini-embedding-001'

    def ingest(self, rules_data: List[Dict[str, Any]]):
        """
        Ingests rules from the knowledge base, creates embeddings, and stores them in memory.
        """
        print(f"Ingesting {len(rules_data)} rules...")
        self.rules = [Rule(**r) for r in rules_data]
        
        # Prepare text for embedding: combine concept, rule_text, and legal_reference
        texts = []
        for r in self.rules:
            legal_ref = f"{r.legal_reference.regulation} {r.legal_reference.article}"
            if r.legal_reference.paragraph:
                legal_ref += f" {r.legal_reference.paragraph}"
            
            # Rich text representation for better retrieval
            text = f"{r.rule_id} {r.concept} {r.rule_text} {legal_ref} {r.capital_tier} {r.corep_row}"
            texts.append(text)

        # Batch embedding generation to be efficient
        # Gemini embedding API supports batch requests
        try:
             # Processing in batches to avoid hitting limits if any, though embedding-001 is generous
            batch_size = 100
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i+batch_size]
                # Embed content returns a dictionary with 'embedding' key
                # We need to handle list of embeddings for batch
                result = genai.embed_content(
                    model=self.model,
                    content=batch,
                    task_type="retrieval_document"
                )
                
                # Check if result is a dict with 'embedding' (single) or list (batch)
                # The python client behavior for batch might return a dict with 'embedding' as a list of lists
                if 'embedding' in result:
                     # For batch requests, 'embedding' is a list of embeddings
                    self.embeddings.extend([np.array(e) for e in result['embedding']])
                else:
                     # Fallback or weird response structure
                    print("Warning: Unexpected embedding response structure")

        except Exception as e:
            print(f"Error creating embeddings: {e}")
            raise e

        print(f"Successfully ingested {len(self.embeddings)} embeddings.")

    def search(self, query: str, k: int = 5) -> List[Rule]:
        """
        Searches for the top-k most relevant rules for a given query.
        """
        if not self.embeddings:
            return []

        # Create embedding for the query
        try:
            query_embedding_result = genai.embed_content(
                model=self.model,
                content=query,
                task_type="retrieval_query"
            )
            query_vec = np.array(query_embedding_result['embedding'])
        except Exception as e:
            print(f"Error embedding query: {e}")
            return []

        # Calculate cosine similarity
        # embeddings is a list of np arrays. Convert to matrix.
        embed_matrix = np.vstack(self.embeddings)
        
        # Dot product of query vector with all document vectors
        # (Assuming embeddings are normalized? geometric-001 usually are, but let's normalize to be safe)
        
        # Normalize query vector
        query_norm = np.linalg.norm(query_vec)
        if query_norm > 0:
            query_vec = query_vec / query_norm
            
        # Normalize embedding matrix
        row_norms = np.linalg.norm(embed_matrix, axis=1)
        # Avoid division by zero
        row_norms[row_norms == 0] = 1
        embed_matrix = embed_matrix / row_norms[:, np.newaxis]
        
        scores = np.dot(embed_matrix, query_vec)
        
        # Get top-k indices
        top_k_indices = np.argsort(scores)[-k:][::-1]
        
        return [self.rules[i] for i in top_k_indices]
