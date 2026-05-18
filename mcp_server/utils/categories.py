"""
Category inference helpers using keyword matching.
LLM will handle sophisticated categorization, but this provides fallback.
"""

from typing import Optional

# Default category mappings
CATEGORY_KEYWORDS = {
    "Groceries": ["grocery", "supermarket", "whole foods", "trader joe", "safeway", "kroger", "publix", "trader jo's"],
    "Dining": ["restaurant", "cafe", "pizza", "burger", "taco", "bar & grill", "bistro", "brewpub", "diner"],
    "Gas": ["shell", "chevron", "exxon", "bp", "sunoco", "citgo", "gas station", "fuel"],
    "Utilities": ["electric", "gas company", "water dept", "internet", "phone", "comcast", "verizon", "at&t"],
    "Healthcare": ["pharmacy", "doctor", "hospital", "clinic", "cvs", "walgreens", "dental", "medical"],
    "Shopping": ["amazon", "walmart", "target", "costco", "mall", "store", "retail"],
    "Entertainment": ["cinema", "movie", "netflix", "spotify", "hulu", "ticket", "theater", "concert"],
    "Transport": ["uber", "lyft", "taxi", "parking", "transit", "metro", "bus"],
    "Insurance": ["insurance", "geico", "state farm", "progressive"],
    "Subscriptions": ["subscription", "monthly", "recurring"],
}


def infer_category(description: str) -> Optional[str]:
    """
    Infer transaction category from description using keyword matching.
    Fallback to None if no match found (LLM will refine).
    
    Args:
        description: transaction description/merchant name
    
    Returns:
        category name or None if no match
    """
    desc_lower = description.lower()
    
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return category
    
    return None


def get_all_categories() -> list[str]:
    """Get list of all known categories."""
    return list(CATEGORY_KEYWORDS.keys())
