-- 添加chunk_id字段和全文检索索引
-- 执行时间：预计1-5分钟（取决于数据量）

-- 1. 添加chunk_id字段
ALTER TABLE document_chunks 
ADD COLUMN IF NOT EXISTS chunk_id BIGINT;

-- 2. 为已有数据生成临时ID（如果有数据的话）
-- 注意：这只是临时方案，实际生产环境应该使用雪花算法重新生成
UPDATE document_chunks 
SET chunk_id = id * 1000000 + document_id 
WHERE chunk_id IS NULL;

-- 3. 设置chunk_id为NOT NULL并创建唯一索引
ALTER TABLE document_chunks 
ALTER COLUMN chunk_id SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_chunk_id 
ON document_chunks(chunk_id);

-- 4. 为chunk_id添加注释
COMMENT ON COLUMN document_chunks.chunk_id IS '唯一分块ID（雪花算法生成，PostgreSQL和Milvus共享）';

-- 5. 为vector_id添加注释（标记为已废弃）
COMMENT ON COLUMN document_chunks.vector_id IS '已废弃，使用chunk_id';

-- 6. 修改documents表的status字段注释
COMMENT ON COLUMN documents.status IS '状态: pending, processing, completed, failed, partial_failed';

-- 7. 安装pg_trgm扩展（如果未安装）用于模糊搜索
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 8. 为content字段创建GIN全文检索索引（支持BM25检索）
-- 注意：这个索引创建可能需要较长时间，建议在数据量小时创建
CREATE INDEX IF NOT EXISTS idx_content_gin 
ON document_chunks USING gin(content gin_trgm_ops);

-- 9. 为content字段创建文本搜索配置（支持中文全文检索）
-- 如果需要更好的中文分词，可以安装zhparser扩展
-- CREATE EXTENSION IF NOT EXISTS zhparser;
-- CREATE TEXT SEARCH CONFIGURATION IF NOT EXISTS chinese_zh (PARSER = zhparser);
-- ALTER TEXT SEARCH CONFIGURATION chinese_zh ADD MAPPING FOR n,v,a,i,e,l WITH simple;

-- 10. 创建复合索引优化常见查询
CREATE INDEX IF NOT EXISTS idx_document_chunks_composite 
ON document_chunks(document_id, chunk_index);

CREATE INDEX IF NOT EXISTS idx_document_chunks_folder 
ON document_chunks(folder_id) 
WHERE folder_id IS NOT NULL;

-- 11. 查看索引创建结果
SELECT 
    tablename,
    indexname,
    indexdef
FROM pg_indexes 
WHERE tablename = 'document_chunks'
ORDER BY indexname;

-- 12. 查看表结构
\d document_chunks;
