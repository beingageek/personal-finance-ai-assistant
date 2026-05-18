"""Database package initialization."""

from .schema import Transaction, Account, SyncLog, get_engine, init_db, get_session, Base
from .queries import (
    get_or_create_account,
    transaction_exists,
    insert_transaction,
    bulk_insert_transactions,
    delete_transactions,
    get_transactions,
    get_monthly_summary,
    get_category_trends,
    search_merchant,
    get_accounts,
    mark_synced,
    get_unsynced_transactions,
    find_invalid_transaction_types,
    get_transaction_aggregates_from_db,
)

__all__ = [
    "Transaction",
    "Account",
    "SyncLog",
    "Base",
    "get_engine",
    "init_db",
    "get_session",
    "get_or_create_account",
    "transaction_exists",
    "insert_transaction",
    "bulk_insert_transactions",
    "delete_transactions",
    "get_transactions",
    "get_monthly_summary",
    "get_category_trends",
    "search_merchant",
    "get_accounts",
    "mark_synced",
    "get_unsynced_transactions",
    "find_invalid_transaction_types",
    "get_transaction_aggregates_from_db",
]
