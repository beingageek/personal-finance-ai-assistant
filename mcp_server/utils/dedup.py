"""
Transaction deduplication using SHA256 hashing.
Prevents duplicate imports of the same transactions.
"""

import hashlib


def compute_tx_hash(date: str, amount: float, description: str, account: str) -> str:
    """
    Compute SHA256 hash of transaction to use as dedup key.
    
    Args:
        date: ISO 8601 date (YYYY-MM-DD)
        amount: transaction amount (can be positive or negative)
        description: merchant/transaction description
        account: account identifier
    
    Returns:
        SHA256 hash (hex string)
    """
    # Normalize amount to avoid float precision issues
    amount_str = f"{amount:.2f}"
    
    # Combine fields for hashing
    combined = f"{date}|{amount_str}|{description.strip()}|{account.strip()}"
    
    # Compute hash
    hash_obj = hashlib.sha256(combined.encode('utf-8'))
    return hash_obj.hexdigest()
