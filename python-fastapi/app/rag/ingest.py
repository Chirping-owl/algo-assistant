import os
from typing import List
from pathlib import Path
from loguru import logger

from app.rag.vectorstore import vector_store_manager
from app.core.settings import settings


def refresh_corpus(corpus_dir: str = None) -> bool:
    """重建知识库"""
    if corpus_dir is None:
        corpus_dir = os.path.join(settings.VECTOR_STORE_PATH, "../corpus")
    
    logger.info(f"开始重建知识库，数据源: {corpus_dir}")
    
    if not os.path.exists(corpus_dir):
        logger.warning(f"语料库目录不存在: {corpus_dir}")
        return False
    
    return vector_store_manager.recreate_from_dir(corpus_dir)


def add_pdfs(file_paths: List[str]) -> bool:
    """增量添加PDF文件到知识库"""
    logger.info(f"开始添加 {len(file_paths)} 个PDF文件到知识库")
    
    # 验证文件存在性
    valid_paths = []
    for path in file_paths:
        if os.path.exists(path) and path.lower().endswith('.pdf'):
            valid_paths.append(path)
        else:
            logger.warning(f"跳过无效文件: {path}")
    
    if not valid_paths:
        logger.warning("没有有效的PDF文件")
        return False
    
    return vector_store_manager.add_files(valid_paths)


def add_session_files(session_file_paths: List[str]) -> bool:
    """添加会话文件到知识库"""
    logger.info(f"开始添加 {len(session_file_paths)} 个会话文件到知识库")
    
    # 验证文件
    valid_paths = []
    for path in session_file_paths:
        if os.path.exists(path):
            valid_paths.append(path)
        else:
            logger.warning(f"会话文件不存在: {path}")
    
    if not valid_paths:
        logger.warning("没有有效的会话文件")
        return False
    
    return vector_store_manager.add_files(valid_paths)


def ingest_from_directory(directory: str) -> bool:
    """从指定目录摄取文档"""
    logger.info(f"从目录摄取文档: {directory}")
    
    if not os.path.exists(directory):
        logger.error(f"目录不存在: {directory}")
        return False
    
    return vector_store_manager.recreate_from_dir(directory)


def get_knowledge_base_stats() -> dict:
    """获取知识库统计信息"""
    return vector_store_manager.get_stats()


def clear_knowledge_base() -> bool:
    """清空知识库"""
    try:
        vector_store_manager.clear_database()
        logger.info("知识库已清空")
        return True
    except Exception as e:
        logger.error(f"清空知识库失败: {str(e)}")
        return False


# 占位实现保持向后兼容
def ingest(path: str):
    """占位实现，保持向后兼容"""
    logger.info(f"Ingest from {path} (using new implementation)")
    return ingest_from_directory(path)