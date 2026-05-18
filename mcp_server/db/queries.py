"""
Database query utilities for common operations.
Separates business logic from ORM definitions.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from .schema import Transaction, Account, SyncLog


def get_or_create_account(session: Session, name: str, bank: Optional[str] = None, account_type: Optional[str] = None) -> Account:
    """Get existing account or create new one."""
    account = session.query(Account).filter_by(name=name).first()
    if not account:
        account = Account(name=name, bank=bank, account_type=account_type)
        session.add(account)
        session.commit()
    return account


def transaction_exists(session: Session, tx_hash: str) -> bool:
    """Check if transaction with given hash already exists (dedup check)."""
    return session.query(Transaction).filter_by(hash=tx_hash).first() is not None


def insert_transaction(session: Session, tx: Transaction) -> Transaction:
    """Insert a new transaction, return the created record."""
    session.add(tx)
    session.commit()
    session.refresh(tx)
    return tx


def bulk_insert_transactions(session: Session, transactions: List[Transaction]) -> int:
    """Bulk insert transactions, return count of inserted records."""
    session.add_all(transactions)
    session.commit()
    return len(transactions)


def delete_transactions(session: Session, transaction_ids: List[int]):
    sql = text(f"DELETE FROM transactions WHERE id IN ({','.join(map(str, transaction_ids))})")
    session.execute(sql)
    session.commit()


def get_transactions(
    session: Session,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    account: Optional[str] = None,
) -> List[Transaction]:
    """Query transactions with optional filters."""
    query = session.query(Transaction)

    if start_date:
        query = query.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)
    if category:
        query = query.filter(Transaction.category == category)
    if account:
        query = query.filter(Transaction.account == account)

    return query.order_by(Transaction.date.desc()).all()


def get_monthly_summary(session: Session, year: int, month: int) -> dict:
    """Get monthly transaction summary (total credits, debits, by category)."""
    import calendar

    start_date = f"{year:04d}-{month:02d}-01"
    last_day = calendar.monthrange(year, month)[1]
    end_date = f"{year:04d}-{month:02d}-{last_day:02d}"

    transactions = get_transactions(session, start_date=start_date, end_date=end_date)

    total_credit = sum(t.amount for t in transactions if t.type == "credit")
    total_debit = sum(abs(t.amount) for t in transactions if t.type == "debit")
    net = total_credit - total_debit

    # Group by category
    by_category = {}
    for tx in transactions:
        cat = tx.category or "Other"
        if cat not in by_category:
            by_category[cat] = {"credit": 0, "debit": 0, "count": 0}
        if tx.type == "credit":
            by_category[cat]["credit"] += tx.amount
        else:
            by_category[cat]["debit"] += abs(tx.amount)
        by_category[cat]["count"] += 1

    return {
        "period": f"{year:04d}-{month:02d}",
        "total_credit": round(total_credit, 2),
        "total_debit": round(total_debit, 2),
        "net": round(net, 2),
        "transaction_count": len(transactions),
        "by_category": by_category,
    }


def get_category_trends(session: Session, category: str, months: int = 12) -> List[dict]:
    """Get category totals for past N months."""
    from dateutil.relativedelta import relativedelta

    today = datetime.utcnow()
    trends = []

    for i in range(months):
        # Go back N months
        date_obj = today - relativedelta(months=i)
        year = date_obj.year
        month = date_obj.month
        summary = get_monthly_summary(session, year, month)
        
        cat_data = summary["by_category"].get(category, {"credit": 0, "debit": 0, "count": 0})
        trends.append({
            "period": summary["period"],
            "credit": cat_data["credit"],
            "debit": cat_data["debit"],
            "count": cat_data["count"],
        })

    return sorted(trends, key=lambda x: x["period"])  # chronological order


def search_merchant(session: Session, name: str) -> List[Transaction]:
    """Search transactions by merchant name (case-insensitive substring match)."""
    query = session.query(Transaction).filter(
        Transaction.description.ilike(f"%{name}%")
    )
    return query.order_by(Transaction.date.desc()).all()


def get_accounts(session: Session) -> List[Account]:
    """Get all registered accounts."""
    return session.query(Account).order_by(Account.name).all()


def mark_synced(session: Session, transaction_id: int, firefly_id: str) -> None:
    """Mark transaction as synced and log the Firefly ID."""
    tx = session.query(Transaction).filter_by(id=transaction_id).first()
    if tx:
        tx.synced = True
        session.add(tx)

    sync_log = SyncLog(transaction_id=transaction_id, firefly_id=firefly_id)
    session.add(sync_log)
    session.commit()


def get_unsynced_transactions(session: Session) -> List[Transaction]:
    """Get all transactions not yet synced to Firefly III."""
    return session.query(Transaction).filter_by(synced=False).order_by(Transaction.date).all()

def find_duplicate_pairs(
    session: Session,
    start_date: str,
    end_date: str,
) -> List[dict]:
    """Find possible duplicates transactions where date and account are same, and amounts are same or opposite"""
    query = text("""
        WITH filtered_transactions AS (
            SELECT
                id,
                account,
                date,
                amount,
                type,
                description
            FROM
                transactions
            WHERE
                date BETWEEN :start_date AND :end_date
        ),
        same_amount_pairs AS (
            SELECT
                t1.id AS first_id,
                t1.account,
                t1.date AS first_date,
                t1.amount AS first_amount,
                t1.type AS first_type,
                t1.description AS first_description,
                t2.id AS second_id,
                t2.amount AS second_amount,
                t2.type AS second_type,
                t2.description AS second_description,
                'Same amount pair' AS pair_type
            FROM
                filtered_transactions t1
            JOIN
                filtered_transactions t2 ON t1.id < t2.id AND t1.account = t2.account AND t1.date = t2.date AND t1.amount = t2.amount
        ),
        opposite_amount_pairs AS (
            SELECT
                t1.id AS first_id,
                t1.account,
                t1.date AS first_date,
                t1.amount AS first_amount,
                t1.type AS first_type,
                t1.description AS first_description,
                t2.id AS second_id,
                t2.amount AS second_amount,
                t2.type AS second_type,
                t2.description AS second_description,
                'Opposite amount pair' AS pair_type
            FROM
                filtered_transactions t1
            JOIN
                filtered_transactions t2 ON t1.id < t2.id AND t1.account = t2.account AND t1.date = t2.date AND t1.amount = -t2.amount
        )
        SELECT
            first_id,
            account,
            date,
            first_amount,
            first_type,
            first_description,
            second_id,
            second_amount,
            second_type,
            second_description,
            pair_type
        FROM
            same_amount_pairs
        UNION ALL
        SELECT
            first_id,
            account,
            date,
            first_amount,
            first_type,
            first_description,
            second_id,
            second_amount,
            second_type,
            second_description,
            pair_type
        FROM
            opposite_amount_pairs
        order by account, date
    """)

    params = {"start_date": start_date, "end_date": end_date}
    result = session.execute(query, params).fetchall()

    # Convert to list of dictionaries
    unique_pairs = []
    for row in result:
        first_id, account, first_date, first_amount, first_type, first_description, second_id, second_amount, second_type, second_description, pair_type = row
        unique_pairs.append({
            "first_id": first_id,
            "account": account,
            "date": first_date,
            "first_amount": first_amount,
            "first_type": first_type,
            "first_description": first_description,
            "second_id": second_id,
            "second_amount": second_amount,
            "second_type": second_type,
            "second_description": second_description,
            "pair_type": pair_type,
        })

    return unique_pairs

def find_invalid_transaction_types(
    session: Session,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    account: Optional[str] = None,
    category: Optional[str] = None,
) -> List[dict]:
    """Find transactions incorrectly tagged as debit but amount > 0, or credit with amount < 0"""

    query = session.query(Transaction).filter(
        ((Transaction.type == 'debit') & (Transaction.amount > 0)) |
        ((Transaction.type == 'credit') & (Transaction.amount < 0))
    )

    if start_date:
        query = query.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)
    if account:
        query = query.filter(Transaction.account == account)
    if category:
        query = query.filter(Transaction.category == category)

    result = query.all()
    
    return [dict(
        id=row.id,
        account_name=row.account_name,
        date=row.date,
        type=row.type,
        amount=row.amount,
        description=row.description,
    ) for row in result]

def get_transaction_aggregates_from_db(
    session: Session, 
    start_date: str, 
    end_date: str,
    account: Optional[str] = None
) -> List[dict]:
    """Aggregate transaction data by account and type within date range"""
    try:
        # Use ORM query for proper parameter binding and column mapping
        query = (
            session.query(
                Transaction.account,
                Transaction.source_file,
                Transaction.type,
                func.count(Transaction.id).label('transaction_count'),
                func.sum(Transaction.amount).label('total_amount')
            )
            .filter(
                Transaction.date >= start_date,
                Transaction.date <= end_date
            )
            .group_by(Transaction.account, Transaction.source_file, Transaction.type)
            .order_by(Transaction.account, Transaction.source_file, Transaction.type)
        )
        if account:
            query = query.filter(Transaction.account == account)
        
        result = query.all()
        
        valid_transactions = [
            {
                "account": row[0],
                "source_file": row[1],
                "type": row[2],
                "transaction_count": row[3],
                "total_amount": row[4],
            }
            for row in result
        ]
        
        return valid_transactions
        
    except Exception as e:
        print(f"Failed to get transaction aggregates: {e}")
        # Optional: re-raise or log error properly based on your app requirements
        return []
