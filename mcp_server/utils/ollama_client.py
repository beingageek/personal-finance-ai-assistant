"""
Local LLM client for text extraction and categorization.
Connects to an OpenAI-compatible server like LM Studio.
Handles JSON parsing validation and retry logic.
"""

import json
import os
from typing import Optional
import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from pydantic import BaseModel, ValidationError
from loguru import logger


# Default for LM Studio's local server. Update .env with your settings.
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:1234")
LLM_MODEL = os.getenv("LLM_MODEL", "local-model")  # Model name is often a placeholder for LM Studio
LLM_EXTRACTION_MODEL = os.getenv("LLM_EXTRACTION_MODEL", "local-model")


class Transaction(BaseModel):
    """Pydantic model for transaction validation."""

    date: str  # YYYY-MM-DD
    description: str
    amount: float
    type: str  # 'debit' | 'credit'
    category: Optional[str] = None


class LocalLLMClient:
    """Client for interacting with a local OpenAI-compatible API (e.g., LM Studio)."""

    def __init__(self, base_url: str = LLM_BASE_URL, model: str = LLM_MODEL):
        self.base_url = base_url
        self.model = model
        self.client = httpx.AsyncClient(
            timeout=300.0
        )  # 5-min timeout for long LLM responses

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=4, max=30),
        retry=retry_if_exception_type((httpx.RequestError, json.JSONDecodeError, KeyError, IndexError)),
    )
    async def _call_llm_api(self, prompt: str, model: Optional[str] = None) -> str:
        """
        Call a local OpenAI-compatible API with retry logic.
        Returns raw response text.
        """
        # LM Studio and other local servers use an OpenAI-compatible endpoint.
        url = f"{self.base_url}/v1/chat/completions"
        model_to_use = model or self.model

        logger.debug(
            f"Calling LLM at {url} with model={model_to_use}"
        )
        logger.trace(f"Full prompt: {prompt}")

        response = await self.client.post(
            url,
            json={
                "model": model_to_use,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "temperature": 0.0,  # For deterministic JSON output
            },
        )
        response.raise_for_status()
        data = response.json()

        # The response format is OpenAI-compatible
        content = data["choices"][0]["message"]["content"]
        return content.strip()

    async def extract_transactions_from_text(
        self, raw_text: str, account: str
    ) -> list[Transaction]:
        """
        Use LLM to extract transactions from unstructured text.
        Returns list of validated Transaction objects.
        """
        prompt = f"""
        You are a financial data extraction assistant.\n
        Extract every transaction from the bank statement text below.\n
        Output ONLY a valid JSON array with these exact fields:\n
          - date: string in YYYY-MM-DD format\n
          - description: string\n
          - amount: float (negative = debit, positive = credit)\n
          - type: string ('debit' or 'credit')\n
        Exclude opening/closing balance lines. No commentary.\n\n{raw_text}
        """

        try:
            response_text = await self._call_llm_api(
                prompt, model=LLM_EXTRACTION_MODEL
            )
            logger.debug(f"LLM response: {response_text[:200]}...")

            # The LLM might wrap the JSON in ```json ... ```, so we strip it.
            if response_text.startswith("```json"):
                response_text = response_text[7:-3].strip()
            elif response_text.startswith("```"):
                response_text = response_text[3:-3].strip()

            # Parse JSON
            transactions_data = json.loads(response_text)
            if not isinstance(transactions_data, list):
                logger.error(f"Expected JSON array, got: {type(transactions_data)}")
                return []

            # Validate each transaction
            transactions = []
            for tx_data in transactions_data:
                try:
                    tx = Transaction(**tx_data)
                    transactions.append(tx)
                except ValidationError as e:
                    logger.warning(f"Skipping invalid transaction {tx_data}: {e}")
                    continue

            logger.info(f"Extracted {len(transactions)} valid transactions from text")
            return transactions

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM JSON response: {e}. Response was: {response_text}")
            return []
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse LLM response structure: {e}. Response was: {response_text}")
            return []
        except Exception as e:
            logger.error(f"Error extracting transactions: {e}")
            return []

    async def categorize_transaction(self, description: str) -> Optional[str]:
        """
        Use LLM to suggest best category for a transaction.
        Returns category name or None.
        """
        prompt = f"""Categorize this transaction into one of these categories:
        Groceries, Dining, Gas, Utilities, Healthcare, Shopping, Entertainment, Transport, Insurance, Subscriptions, Other

        Transaction description: {description}

        Return ONLY the category name, nothing else."""

        try:
            response_text = await self._call_llm_api(prompt)
            category = response_text.strip()

            valid_categories = {
                "Groceries",
                "Dining",
                "Gas",
                "Utilities",
                "Healthcare",
                "Shopping",
                "Entertainment",
                "Transport",
                "Insurance",
                "Subscriptions",
                "Other",
            }

            if category in valid_categories:
                return category
            else:
                logger.warning(f"LLM returned invalid category: {category}")
                return None

        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse LLM response structure for categorization: {e}")
            return None
        except Exception as e:
            logger.error(f"Error categorizing transaction: {e}")
            return None
