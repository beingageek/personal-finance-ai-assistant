import os
import sys
from pathlib import Path
from loguru import logger

# Project root is three levels up (from mcp_server/utils/logger.py)
_PROJECT_ROOT = Path(__file__).resolve().parents[2]

def setup_global_logger():
    """Confingure global loguru logging to both console and file with timestamps."""
    log_level = os.getenv("LOG_LEVEL", "DEBUG")  # Defaulting to DEBUG to help trace LLM times
    
    # Remove default handler
    logger.remove()

    # Create logs directory if it doesn't exist
    log_dir = _PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    
    # Format includes full timestamp with ms, level, module:function:line, and message
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    # 1. Console (stderr) sink
    logger.add(
        sink=sys.stderr,
        level=log_level,
        format=log_format,
    )

    # 2. File sink (with rotation and retention)
    log_file_path = log_dir / "mcp_server.log"
    logger.add(
        sink=str(log_file_path),
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="10 MB",
        retention="10 days",
        encoding="utf8",
    )
    
    logger.info(f"Global logger initialized. Logs are saved to {log_file_path}")
    return logger
