-- Content Repurposing Engine Database Schema
-- PostgreSQL initialization script

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Sessions table - Track user sessions
CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id VARCHAR(255),  -- For future authentication
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_sessions_session_id ON sessions(session_id);
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_created_at ON sessions(created_at);

-- Queries table - Store all queries and their parameters
CREATE TABLE IF NOT EXISTS queries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES sessions(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    source_content_hash VARCHAR(64),  -- SHA256 hash for deduplication
    content_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_time_ms INTEGER,
    status VARCHAR(20) DEFAULT 'pending',  -- pending, processing, completed, failed
    error_message TEXT
);

CREATE INDEX idx_queries_session_id ON queries(session_id);
CREATE INDEX idx_queries_content_hash ON queries(source_content_hash);
CREATE INDEX idx_queries_created_at ON queries(created_at);
CREATE INDEX idx_queries_status ON queries(status);

-- Generated content cache - Cache generated responses
CREATE TABLE IF NOT EXISTS content_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cache_key VARCHAR(64) UNIQUE NOT NULL,  -- Hash of query + source + type
    query_text TEXT NOT NULL,
    source_content_hash VARCHAR(64) NOT NULL,
    content_type VARCHAR(50) NOT NULL,
    generated_content TEXT NOT NULL,
    sources JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    access_count INTEGER DEFAULT 1,
    expires_at TIMESTAMP,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_cache_key ON content_cache(cache_key);
CREATE INDEX idx_cache_expires_at ON content_cache(expires_at);
CREATE INDEX idx_cache_created_at ON content_cache(created_at);

-- Source documents - Track processed documents
CREATE TABLE IF NOT EXISTS source_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content_hash VARCHAR(64) UNIQUE NOT NULL,
    filename VARCHAR(255),
    file_type VARCHAR(10),
    file_size INTEGER,
    text_content TEXT,
    chunk_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    use_count INTEGER DEFAULT 1,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_documents_content_hash ON source_documents(content_hash);
CREATE INDEX idx_documents_created_at ON source_documents(created_at);

-- Analytics - Track usage patterns
CREATE TABLE IF NOT EXISTS analytics_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES sessions(id) ON DELETE SET NULL,
    event_type VARCHAR(50) NOT NULL,  -- generation_started, generation_completed, export, etc.
    event_data JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_analytics_event_type ON analytics_events(event_type);
CREATE INDEX idx_analytics_created_at ON analytics_events(created_at);
CREATE INDEX idx_analytics_session_id ON analytics_events(session_id);

-- Function to update last_activity on sessions
CREATE OR REPLACE FUNCTION update_session_activity()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE sessions 
    SET last_activity = CURRENT_TIMESTAMP 
    WHERE id = NEW.session_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update session activity
CREATE TRIGGER trigger_update_session_activity
AFTER INSERT ON queries
FOR EACH ROW
EXECUTE FUNCTION update_session_activity();

-- Function to clean up expired cache entries
CREATE OR REPLACE FUNCTION cleanup_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM content_cache 
    WHERE expires_at IS NOT NULL AND expires_at < CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get cache statistics
CREATE OR REPLACE FUNCTION get_cache_stats()
RETURNS TABLE (
    total_entries BIGINT,
    total_hits BIGINT,
    avg_access_count NUMERIC,
    cache_size_mb NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::BIGINT as total_entries,
        SUM(access_count)::BIGINT as total_hits,
        AVG(access_count)::NUMERIC as avg_access_count,
        (SUM(LENGTH(generated_content)) / 1024.0 / 1024.0)::NUMERIC as cache_size_mb
    FROM content_cache;
END;
$$ LANGUAGE plpgsql;

-- Create views for analytics
CREATE OR REPLACE VIEW session_summary AS
SELECT 
    s.session_id,
    s.created_at,
    s.last_activity,
    COUNT(DISTINCT q.id) as total_queries,
    COUNT(DISTINCT q.id) FILTER (WHERE q.status = 'completed') as successful_queries,
    AVG(q.processing_time_ms) as avg_processing_time_ms,
    MAX(q.created_at) as last_query_at
FROM sessions s
LEFT JOIN queries q ON s.id = q.session_id
GROUP BY s.id, s.session_id, s.created_at, s.last_activity;

CREATE OR REPLACE VIEW popular_content_types AS
SELECT 
    content_type,
    COUNT(*) as request_count,
    AVG(processing_time_ms) as avg_processing_time_ms,
    COUNT(*) FILTER (WHERE status = 'completed') as success_count,
    COUNT(*) FILTER (WHERE status = 'failed') as failure_count
FROM queries
WHERE content_type IS NOT NULL
GROUP BY content_type
ORDER BY request_count DESC;

-- Insert initial data
INSERT INTO sessions (session_id, metadata) 
VALUES ('system', '{"type": "system", "description": "System session for background tasks"}')
ON CONFLICT (session_id) DO NOTHING;

-- Grant permissions (adjust as needed for production)
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO content_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO content_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO content_user;

-- Success message
DO $$
BEGIN
    RAISE NOTICE 'Database schema initialized successfully!';
    RAISE NOTICE 'Tables created: sessions, queries, content_cache, source_documents, analytics_events';
    RAISE NOTICE 'Views created: session_summary, popular_content_types';
END $$;
