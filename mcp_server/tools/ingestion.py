"""
MCP Tools for document ingestion.
Handles PDF processing, transaction extraction, and database recording.
"""

import os
from pathlib import Path
from typing import Optional
from mcp.server.fastmcp import FastMCP
from loguru import logger

from mcp_server.db import (
    get_engine,
    get_session,
    Transaction,
    get_or_create_account,
    transaction_exists,
    insert_transaction,
    delete_transactions
)
from mcp_server.parsers import (
    extract_text as extract_text_fn,
    list_pdf_files as list_pdf_files_fn,
)
from mcp_server.utils.dedup import compute_tx_hash
from mcp_server.utils.ollama_client import LocalLLMClient, LLM_EXTRACTION_MODEL
from mcp.server.transport_security import TransportSecuritySettings

# Get config from environment
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQLITE_DB_PATH = str(
    _PROJECT_ROOT / os.getenv("SQLITE_DB_PATH", "data/database/finance.db")
)
PDF_INPUT_DIR = str(_PROJECT_ROOT / os.getenv("PDF_INPUT_DIR", "data/statements"))

# Initialize LLM client (will be set once per server)
llm_client: Optional[LocalLLMClient] = None

# MCP Server instance for ingestion
server = FastMCP(
    "Finance Ingestion",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    stateless_http=True,  # Ingestion server is stateless; all state is in the database
)


@server.tool()
async def list_pdf_files(directory: str = PDF_INPUT_DIR) -> str:
    """List all PDF files in the statements directory ready for processing."""
    files = list_pdf_files_fn(directory)
    if files:
        return f"Found {len(files)} PDF files:\n" + "\n".join(files)
    return "No PDF files found."

@server.tool()
async def extract_text(filepath: str) -> str:
    """Extract text from a PDF file"""
    if llm_client is None:
        logger.error("LLM client not initialized")
        return []
    raw_text = extract_text_fn(filepath)
    logger.info(f"Parsing raw_text of length {len(raw_text)}")
    return raw_text

@server.tool()
async def parse_transactions_from_file(filepath: str, account: str) -> list[dict]:
    """Extract text from a PDF file and use LLM to parse financial transactions (with JSON validation)."""
    if llm_client is None:
        logger.error("LLM client not initialized")
        return []
    raw_text = extract_text_fn(filepath)
    logger.info(f"Parsing raw_text of length {len(raw_text)}")

    transactions = await llm_client.extract_transactions_from_text(raw_text, account)
    
    # Log out the tx_list as string value separated with new lines
    tx_list_str = [
        f"- {tx.date}: {tx.description} | {tx.amount} ({tx.type}) | {tx.category or 'Uncategorized'}"
        for tx in transactions
    ]
    formatted_list = "\n".join(tx_list_str)
    logger.info(f"Parsed {len(transactions)} transactions:\n{formatted_list}")
    
    # Return the original tx_list in JSON format (list of dicts)
    return [tx.model_dump() for tx in transactions]

@server.tool()
async def parse_transactions_from_text(raw_text: str, account: str) -> list[dict]:
    """Use LLM to extract transactions from raw text (with JSON validation)."""
    if llm_client is None:
        logger.error("LLM client not initialized")
        return []
    logger.info(f"Parsing raw_text of length {len(raw_text)}")

    transactions = await llm_client.extract_transactions_from_text(raw_text, account)
    
    # Log out the tx_list as string value separated with new lines
    tx_list_str = [
        f"- {tx.date}: {tx.description} | {tx.amount} ({tx.type}) | {tx.category or 'Uncategorized'}"
        for tx in transactions
    ]
    formatted_list = "\n".join(tx_list_str)
    logger.info(f"Parsed {len(transactions)} transactions:\n{formatted_list}")
    
    # Return the original tx_list in JSON format (list of dicts)
    return [tx.model_dump() for tx in transactions]


@server.tool()
async def write_to_db(
    transactions: list[dict], account: str, source_file: str = "unknown"
) -> str:
    """Write extracted transactions to SQLite database with deduplication."""
    if not transactions or not account:
        return "Error: transactions and account are required"

    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        # Ensure account exists
        account_obj = get_or_create_account(session, account)

        inserted_count = 0
        skipped_count = 0
        errors = []

        for tx_data in transactions:
            try:
                tx_hash = compute_tx_hash(
                    tx_data["date"],
                    tx_data["amount"],
                    tx_data["description"],     # TODO: remove extra spaces and change all to lowercase for better deduplication?
                    account,
                )

                # Check for duplicate
                if transaction_exists(session, tx_hash):
                    skipped_count += 1
                    logger.info(
                        f"Skipped duplicate transaction: {tx_data['date']} {tx_data['description']}"
                    )
                    continue

                # Create transaction record
                tx = Transaction(
                    hash=tx_hash,
                    date=tx_data["date"],
                    description=tx_data["description"],
                    amount=tx_data["amount"],
                    type=tx_data["type"],
                    category=tx_data.get("category"),
                    account=account,
                    source_file=source_file,
                )

                insert_transaction(session, tx)
                inserted_count += 1

            except Exception as e:
                errors.append(f"{tx_data.get('date', 'unknown')}: {str(e)}")
                logger.error(f"Error inserting transaction: {e}")

        session.close()

        result = f"Inserted {inserted_count} transactions, skipped {skipped_count} duplicates"
        if errors:
            result += f"\nErrors:\n" + "\n".join(errors[:5])  # show first 5 errors

        return result

    except Exception as e:
        logger.error(f"Database error: {e}")
        return f"Error writing to database: {e}"


@server.tool()
async def delete_transactions_from_db(
    transaction_ids: list[int]
) -> str:
    """Delete error tranasction records from SQLite database"""
    if not transaction_ids:
        return "Error: No transaction IDs to delete"
    try:
        logger.info(f"Deleting transactions with ids: {','.join(map(str, transaction_ids))}")
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)
        delete_transactions(session, transaction_ids)
        session.close()
        return "Successfully deleted transactions."
    
    except Exception as e:
        logger.error(f"Database error: {e}")
        return f"Error writing to database: {e}"


async def init_ingestion_mcp():
    """Initialize ingestion MCP server and LLM client."""
    global llm_client
    llm_client = LocalLLMClient(model=LLM_EXTRACTION_MODEL)
    logger.info("Ingestion MCP server with local LLM client initialized")
    return server
