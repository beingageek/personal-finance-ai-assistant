"""
Database schema using SQLAlchemy ORM.
Defines models for transactions, accounts, and sync logs.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, Session

Base = declarative_base()


class Transaction(Base):
    """Core transaction record."""

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hash = Column(String(64), unique=True, nullable=False, index=True)  # SHA256 hash for dedup
    date = Column(String(10), nullable=False, index=True)  # ISO 8601: YYYY-MM-DD
    description = Column(String(255), nullable=False)  # raw merchant string
    amount = Column(Float, nullable=False)  # positive = credit, negative = debit
    type = Column(String(10), nullable=False)  # 'debit' | 'credit'
    category = Column(String(50))  # LLM-inferred category
    account = Column(String(100), nullable=False, index=True)  # source account identifier
    source_file = Column(String(255))  # original PDF filename
    synced = Column(Boolean, default=False, index=True)  # synced to Firefly III
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    sync_logs = relationship("SyncLog", back_populates="transaction")

    def __repr__(self):
        return f"<Transaction(id={self.id}, date={self.date}, amount={self.amount}, account={self.account})>"


class Account(Base):
    """Account registry."""

    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    bank = Column(String(100))
    account_type = Column(String(20))  # 'checking' | 'savings' | 'credit'
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Account(id={self.id}, name={self.name}, bank={self.bank})>"


class SyncLog(Base):
    """Sync tracking for Firefly III."""

    __tablename__ = "sync_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    firefly_id = Column(String(100))  # Firefly III transaction ID
    synced_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    transaction = relationship("Transaction", back_populates="sync_logs")

    def __repr__(self):
        return f"<SyncLog(transaction_id={self.transaction_id}, firefly_id={self.firefly_id})>"


def get_engine(db_path: str):
    """Create SQLAlchemy engine for SQLite database."""
    return create_engine(f"sqlite:///{db_path}", echo=False)


def init_db(db_path: str):
    """Initialize database by creating all tables."""
    import os
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine


def get_session(engine):
    """Get a database session."""
    from sqlalchemy.orm import sessionmaker

    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    return SessionLocal()
