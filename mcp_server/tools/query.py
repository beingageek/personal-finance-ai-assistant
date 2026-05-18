"""
MCP Tools for financial queries.
Provides read-only access to transaction data and analytics.
"""

import json
import os
from pathlib import Path
from typing import Optional
from mcp.server.fastmcp import FastMCP
from loguru import logger
from mcp.server.transport_security import TransportSecuritySettings

from mcp_server.db import (
    get_engine,
    get_session,
    get_transactions as get_transactions_fn,
    get_monthly_summary as get_monthly_summary_fn,
    get_category_trends as get_category_trends_fn,
    search_merchant as search_merchant_fn,
    get_accounts as get_accounts_fn,
    find_invalid_transaction_types,
    get_transaction_aggregates_from_db
)

# Get config from environment
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQLITE_DB_PATH = str(
    _PROJECT_ROOT / os.getenv("SQLITE_DB_PATH", "data/database/finance.db")
)

# MCP Server instance for queries
server = FastMCP(
    "Finance Query",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    stateless_http=True,
)


@server.tool()
async def get_transactions(
    start_date: str = None,
    end_date: str = None,
    category: str = None,
    account: str = None,
) -> str:
    """Get transactions with optional date range, category, and account filters."""
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        transactions = get_transactions_fn(
            session,
            start_date=start_date,
            end_date=end_date,
            category=category,
            account=account,
        )

        if not transactions:
            session.close()
            return "No transactions found matching the criteria."

        lines = []
        for tx in transactions[:100]:  # limit to 100 for readability
            lines.append(
                f"{tx.date} | {tx.description:30s} | ${tx.amount:10.2f} | {tx.type:6s} | {tx.category or 'N/A'}"
            )

        result = f"Found {len(transactions)} transactions:\n\n" + "\n".join(lines)
        if len(transactions) > 100:
            result += f"\n\n... and {len(transactions) - 100} more"

        session.close()
        return result

    except Exception as e:
        logger.error(f"Query tool error: {e}")
        return f"Error executing query: {e}"


@server.tool()
async def get_monthly_summary(year: int, month: int) -> str:
    """Get monthly spending summary with totals by category."""
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        summary = get_monthly_summary_fn(session, year, month)

        lines = [
            f"Monthly Summary: {summary['period']}",
            f"Total Credits:   ${summary['total_credit']:10.2f}",
            f"Total Debits:    ${summary['total_debit']:10.2f}",
            f"Net:             ${summary['net']:10.2f}",
            f"Transactions:    {summary['transaction_count']}",
            "",
            "By Category:",
        ]

        for cat, data in sorted(summary["by_category"].items()):
            cat_net = data["credit"] - data["debit"]
            lines.append(
                f"  {cat:20s}: ${cat_net:10.2f} ({data['count']} transactions)"
            )

        session.close()
        return "\n".join(lines)

    except Exception as e:
        logger.error(f"Query tool error: {e}")
        return f"Error executing query: {e}"


@server.tool()
async def get_category_trends(category: str, months: int = 12) -> str:
    """Get category spending trends over past N months."""
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        trends = get_category_trends_fn(session, category, months=months)

        if not trends:
            session.close()
            return f"No data found for category: {category}"

        lines = [f"Spending trends for {category} (past {months} months):", ""]
        for trend in trends:
            net = trend["credit"] - trend["debit"]
            lines.append(
                f"{trend['period']}: ${net:10.2f} ({trend['count']} transactions)"
            )

        session.close()
        return "\n".join(lines)

    except Exception as e:
        logger.error(f"Query tool error: {e}")
        return f"Error executing query: {e}"


@server.tool()
async def search_merchant(name: str) -> str:
    """Search transactions by merchant name (case-insensitive)."""
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        transactions = search_merchant_fn(session, name)

        if not transactions:
            session.close()
            return f"No transactions found for merchant: {name}"

        lines = []
        for tx in transactions[:50]:
            lines.append(f"{tx.date} | {tx.description} | ${tx.amount:.2f} ({tx.type})")

        result = (
            f"Found {len(transactions)} transactions for '{name}':\n\n"
            + "\n".join(lines)
        )
        if len(transactions) > 50:
            result += f"\n\n... and {len(transactions) - 50} more"

        session.close()
        return result

    except Exception as e:
        logger.error(f"Query tool error: {e}")
        return f"Error executing query: {e}"


@server.tool()
async def get_accounts() -> str:
    """Get list of all registered accounts."""
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)

        accounts = get_accounts_fn(session)

        if not accounts:
            session.close()
            return "No accounts registered."

        lines = ["Registered accounts:"]
        for acc in accounts:
            lines.append(
                f"  - {acc.name} ({acc.account_type or 'unknown'}) @ {acc.bank or 'N/A'}"
            )

        session.close()
        return "\n".join(lines)

    except Exception as e:
        logger.error(f"Query tool error: {e}")
        return f"Error executing query: {e}"

@server.tool()
async def get_invalid_debit_credit_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    account: Optional[str] = None,
    category: Optional[str] = None
) -> str:
    """Find invalid transaction records where 'debit' type has a positive value, or 'credit' type has a negative value.
    These are transactions that might be incorrectly identified."""
    logger.info(f"Finding invalid transactions from {start_date} to {end_date}, for account {account} and category {category}")
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)
        result = find_invalid_transaction_types(session, start_date, end_date, account, category)
        session.close()
        logger.info(f"Returning {len(result)} for possible invalid transactions")
        return f"Found {len(result)} transactions:\n\n" + "\n".join(result)
    except Exception as e:
        logger.error(f"Failed in getting invalid transactions: {e}")
        return "Failed to find invalid debit and credit transactions"
    
@server.tool()
async def get_transaction_aggregates(
    start_date: str,
    end_date: str,
    account: str
) -> str:
    """Find aggregate of transaction records. This gives a summary of number of transactions, and total amount
    of the transactions for the different 'debit' and 'credit' types."""
    logger.info(f"Finding transaction aggregates from {start_date} to {end_date} for account {account}")
    try:
        engine = get_engine(SQLITE_DB_PATH)
        session = get_session(engine)
        logger.info("Fetching results...")
        result = get_transaction_aggregates_from_db(session, start_date, end_date, account)
        lines = []
        for tx in result[:len(result)]:
            lines.append(
                f"{tx['account']} | {tx['source_file']} | {tx['type']} | {tx['transaction_count']} | {tx['total_amount']}"
            )

        result = f"Found {len(result)} results:\n\n" + "\n\n".join(lines)
        session.close()
        return result
    except Exception as e:
        logger.error(f"Failed to find transaction aggregates: {e}")
        return "Failed to find transaction aggregates"


async def init_query_mcp():
    """Initialize query MCP server."""
    logger.info("Query MCP server initialized")
    return server
