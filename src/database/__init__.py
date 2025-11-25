"""
Database module for Content Repurposing Engine

Handles connections to PostgreSQL, ChromaDB, and Redis
"""

import os
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
import hashlib
import json

import asyncpg
from redis import Redis
import chromadb
from chromadb.config import Settings

from dotenv import load_dotenv

load_dotenv()


class DatabaseManager:
    """Manages all database connections and operations"""
    
    def __init__(self):
        self.postgres_pool: Optional[asyncpg.Pool] = None
        self.redis_client: Optional[Redis] = None
        self.chroma_client: Optional[chromadb.Client] = None
        self.vector_collection = None
        
    async def initialize(self):
        """Initialize all database connections"""
        await self._init_postgres()
        self._init_redis()
        self._init_chroma()
        
    async def _init_postgres(self):
        """Initialize PostgreSQL connection pool"""
        self.postgres_pool = await asyncpg.create_pool(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            database=os.getenv("POSTGRES_DB", "content_engine"),
            user=os.getenv("POSTGRES_USER", "content_user"),
            password=os.getenv("POSTGRES_PASSWORD", "content_pass_change_in_production"),
            min_size=2,
            max_size=10,
            command_timeout=60
        )
        print("✅ PostgreSQL connection pool initialized")
        
    def _init_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = Redis(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                db=0,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5
            )
            # Test connection
            self.redis_client.ping()
            print("✅ Redis connection initialized")
        except Exception as e:
            print(f"⚠️  Redis not available: {e}. Caching will be disabled.")
            self.redis_client = None
            
    def _init_chroma(self):
        """Initialize ChromaDB client"""
        self.chroma_client = chromadb.HttpClient(
            host=os.getenv("CHROMA_HOST", "localhost"),
            port=int(os.getenv("CHROMA_PORT", "8001")),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=False
            )
        )
        
        # Get or create collection
        collection_name = "content_documents"
        try:
            self.vector_collection = self.chroma_client.get_collection(collection_name)
            print(f"✅ ChromaDB collection '{collection_name}' loaded")
        except:
            self.vector_collection = self.chroma_client.create_collection(
                name=collection_name,
                metadata={"description": "Source documents for content generation"}
            )
            print(f"✅ ChromaDB collection '{collection_name}' created")
            
    async def close(self):
        """Close all database connections"""
        if self.postgres_pool:
            await self.postgres_pool.close()
        if self.redis_client:
            self.redis_client.close()
        print("✅ Database connections closed")


class SessionManager:
    """Manages user sessions"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
        
    async def create_session(self, session_id: str, user_id: Optional[str] = None, 
                           metadata: Optional[Dict] = None) -> Dict:
        """Create a new session"""
        async with self.db.postgres_pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO sessions (session_id, user_id, metadata)
                VALUES ($1, $2, $3)
                ON CONFLICT (session_id) 
                DO UPDATE SET last_activity = CURRENT_TIMESTAMP
                RETURNING id, session_id, created_at, last_activity
                """,
                session_id,
                user_id,
                json.dumps(metadata or {})
            )
            return dict(row)
            
    async def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session by ID"""
        async with self.db.postgres_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM sessions WHERE session_id = $1",
                session_id
            )
            return dict(row) if row else None
            
    async def get_session_queries(self, session_id: str, limit: int = 10) -> List[Dict]:
        """Get recent queries for a session"""
        async with self.db.postgres_pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT q.* FROM queries q
                JOIN sessions s ON q.session_id = s.id
                WHERE s.session_id = $1
                ORDER BY q.created_at DESC
                LIMIT $2
                """,
                session_id,
                limit
            )
            return [dict(row) for row in rows]


class QueryManager:
    """Manages query tracking and history"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
        
    async def create_query(self, session_id: str, query_text: str, 
                          source_content: str, content_type: Optional[str]) -> str:
        """Create a new query record and return query ID"""
        source_hash = self._hash_content(source_content)
        
        async with self.db.postgres_pool.acquire() as conn:
            # Get session UUID
            session_row = await conn.fetchrow(
                "SELECT id FROM sessions WHERE session_id = $1",
                session_id
            )
            
            if not session_row:
                raise ValueError(f"Session {session_id} not found")
                
            # Create query
            query_row = await conn.fetchrow(
                """
                INSERT INTO queries (session_id, query_text, source_content_hash, content_type, status)
                VALUES ($1, $2, $3, $4, 'processing')
                RETURNING id
                """,
                session_row['id'],
                query_text,
                source_hash,
                content_type
            )
            
            return str(query_row['id'])
            
    async def update_query_status(self, query_id: str, status: str, 
                                 processing_time_ms: Optional[int] = None,
                                 error_message: Optional[str] = None):
        """Update query status"""
        async with self.db.postgres_pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE queries 
                SET status = $1, processing_time_ms = $2, error_message = $3
                WHERE id = $4
                """,
                status,
                processing_time_ms,
                error_message,
                query_id
            )
            
    @staticmethod
    def _hash_content(content: str) -> str:
        """Generate SHA256 hash of content"""
        return hashlib.sha256(content.encode()).hexdigest()


class CacheManager:
    """Manages content caching with PostgreSQL and Redis"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.default_ttl = 3600  # 1 hour
        
    def _generate_cache_key(self, query: str, source_content: str, 
                           content_type: str) -> str:
        """Generate cache key from request parameters"""
        data = f"{query}:{source_content[:500]}:{content_type}"
        return hashlib.sha256(data.encode()).hexdigest()
        
    async def get_cached_content(self, query: str, source_content: str, 
                                content_type: str) -> Optional[Dict]:
        """Get cached content if exists"""
        cache_key = self._generate_cache_key(query, source_content, content_type)
        
        # Try Redis first (fast)
        if self.db.redis_client:
            try:
                cached = self.db.redis_client.get(f"content:{cache_key}")
                if cached:
                    print(f"✅ Cache HIT (Redis): {cache_key[:16]}...")
                    return json.loads(cached)
            except Exception as e:
                print(f"⚠️  Redis error: {e}")
        
        # Fall back to PostgreSQL
        async with self.db.postgres_pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT generated_content, sources, created_at
                FROM content_cache
                WHERE cache_key = $1 
                AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                """,
                cache_key
            )
            
            if row:
                print(f"✅ Cache HIT (PostgreSQL): {cache_key[:16]}...")
                
                # Update access stats
                await conn.execute(
                    """
                    UPDATE content_cache 
                    SET last_accessed = CURRENT_TIMESTAMP, 
                        access_count = access_count + 1
                    WHERE cache_key = $1
                    """,
                    cache_key
                )
                
                result = {
                    "generated_content": row['generated_content'],
                    "sources": json.loads(row['sources']) if isinstance(row['sources'], str) else row['sources'],
                    "cached_at": row['created_at'].isoformat()
                }
                
                # Store in Redis for future fast access
                if self.db.redis_client:
                    try:
                        self.db.redis_client.setex(
                            f"content:{cache_key}",
                            self.default_ttl,
                            json.dumps(result)
                        )
                    except Exception as e:
                        print(f"⚠️  Redis set error: {e}")
                
                return result
                
        print(f"❌ Cache MISS: {cache_key[:16]}...")
        return None
        
    async def cache_content(self, query: str, source_content: str, 
                          content_type: str, generated_content: str,
                          sources: List[Dict], ttl: Optional[int] = None):
        """Cache generated content"""
        cache_key = self._generate_cache_key(query, source_content, content_type)
        source_hash = hashlib.sha256(source_content.encode()).hexdigest()
        ttl = ttl or self.default_ttl
        expires_at = datetime.utcnow() + timedelta(seconds=ttl)
        
        result = {
            "generated_content": generated_content,
            "sources": sources
        }
        
        # Store in PostgreSQL (persistent)
        async with self.db.postgres_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO content_cache 
                (cache_key, query_text, source_content_hash, content_type, 
                 generated_content, sources, expires_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (cache_key) 
                DO UPDATE SET 
                    last_accessed = CURRENT_TIMESTAMP,
                    access_count = content_cache.access_count + 1
                """,
                cache_key,
                query,
                source_hash,
                content_type,
                generated_content,
                json.dumps(sources),
                expires_at
            )
            
        # Store in Redis (fast access)
        if self.db.redis_client:
            try:
                self.db.redis_client.setex(
                    f"content:{cache_key}",
                    ttl,
                    json.dumps(result)
                )
            except Exception as e:
                print(f"⚠️  Redis cache error: {e}")
                
        print(f"✅ Content cached: {cache_key[:16]}...")
        
    async def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        async with self.db.postgres_pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM get_cache_stats()")
            return dict(row) if row else {}


class DocumentManager:
    """Manages source documents and vector embeddings"""
    
    def __init__(self, db: DatabaseManager):
        self.db = db
        
    async def store_document(self, content: str, filename: Optional[str] = None,
                           file_type: Optional[str] = None, 
                           file_size: Optional[int] = None) -> str:
        """Store document and return content hash"""
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        
        async with self.db.postgres_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO source_documents 
                (content_hash, filename, file_type, file_size, text_content)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (content_hash) 
                DO UPDATE SET 
                    last_used = CURRENT_TIMESTAMP,
                    use_count = source_documents.use_count + 1
                """,
                content_hash,
                filename,
                file_type,
                file_size,
                content
            )
            
        return content_hash
        
    async def get_document(self, content_hash: str) -> Optional[Dict]:
        """Get document by hash"""
        async with self.db.postgres_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM source_documents WHERE content_hash = $1",
                content_hash
            )
            return dict(row) if row else None


# Global database instance
db_manager = DatabaseManager()
session_manager = SessionManager(db_manager)
query_manager = QueryManager(db_manager)
cache_manager = CacheManager(db_manager)
document_manager = DocumentManager(db_manager)


# Lifespan context manager for FastAPI
@asynccontextmanager
async def database_lifespan(app):
    """Initialize and cleanup database connections"""
    await db_manager.initialize()
    yield
    await db_manager.close()
