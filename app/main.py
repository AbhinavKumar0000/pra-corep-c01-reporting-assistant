import os
import json
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .api import router
from .vector_store import VectorStore
from .rag import RAGService

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LLM-Assisted Regulatory Reporting System",
    description="Prototype for PRA COREP C 01.00 reporting assistance.",
    version="0.1.0"
)

# Global service instance
rag_service = None

# CORS (Allow all for prototype)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    global rag_service
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GOOGLE_API_KEY not found in environment variables.")
        # We don't raise here to allow app to start, but RAG will fail
    
    logger.info("Initializing Vector Store...")
    try:
        # Load knowledge base
        kb_path = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.json")
        if not os.path.exists(kb_path):
             logger.error(f"Knowledge base not found at {kb_path}")
             return

        with open(kb_path, 'r', encoding='utf-8') as f:
            rules_data = json.load(f)
            
        vector_store = VectorStore(api_key=api_key)
        vector_store.ingest(rules_data)
        
        logger.info("Initializing RAG Service...")
        rag_service = RAGService(vector_store=vector_store, api_key=api_key)
        
        logger.info("System Ready.")
        
    except Exception as e:
        logger.error(f"Startup initialization failed: {e}")

# Include API router
app.include_router(router, prefix="/api")

# Mount static files for frontend
static_path = os.path.join(os.path.dirname(__file__), "..", "static")
if not os.path.exists(static_path):
    os.makedirs(static_path)
    
app.mount("/", StaticFiles(directory=static_path, html=True), name="static")
