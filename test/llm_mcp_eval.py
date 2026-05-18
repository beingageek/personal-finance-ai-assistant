"""
LLM Eval Script — Finance Transaction Extraction
Tests multiple prompt variations against a local mcpo endpoint,
scores accuracy against expected JSON, and reports response times.

Usage:
    pip install requests rich
    python llm_eval.py
"""

import re
import json
import time
import requests
from rich.console import Console
from rich.table import Table
from rich import print as rprint

console = Console()

# ── Configuration ─────────────────────────────────────────────────────────────

# Host where LM Studio / Ollama is running (used in output filename)
# Examples: "localhost", "192.168.1.50", "workstation-01"
EVAL_HOST = "localhost"

# Model being evaluated (used in output filename)
# Examples: "mistral-7b", "qwen2.5-14b", "llama3.1-8b"
EVAL_MODEL = "llama-cpp-ministral3b"

# mcpo endpoint — host is derived from EVAL_HOST above
MCPO_PORT = 8085
MCPO_ENDPOINT = f"http://{EVAL_HOST}:{MCPO_PORT}/parse_transactions_from_text"  # Adjust path if your endpoint differs

# Timeout per request in seconds
REQUEST_TIMEOUT = 120

# Output filename derived from host + model
def _safe(s: str) -> str:
    """Sanitize string for use in a filename."""
    return re.sub(r"[^\w\-.]", "_", s)

OUTPUT_FILE = f"{_safe(EVAL_HOST)}_{_safe(EVAL_MODEL)}_eval_results.json"

# Account identifier to pass to parse_transactions
EVAL_ACCOUNT = "XXXX-1234"

# ── Sample PDF Text ───────────────────────────────────────────────────────────
# Replace this with your actual extracted PDF text

SAMPLE_PDF_TEXT = """
--- Page 1 ---RACCOON CITY BANK ACCOUNT STATEMENT\nMember FDIC (cid:127) Equal Housing Lender (cid:127) www.raccooncitybank.com\nStatement Period: December 1, 2024 – December 31,\nAccount Holder: CHRIS REDFIELD 2024\nAccount Number: --7823 Account Type: Premium Checking\nAddress: 143 Arklay Drive, Apt 2B | Raccoon City, MO\nRouting Number: 082901250 63901\nOpening Balance Total Credits Total Debits Closing Balance\n$5,880.23 $2,850.00 $3,537.21 $5,193.02\nTransaction Detail\nDate Description Category Reference Amount ($)\n12/03 Direct Deposit - Umbrella Corp Payroll — 2,850.00\n12/05 Holiday Gift Shopping - Amazon Online Shopping — (412.88)\n12/08 Best Buy #1089 Electronics — (329.99)\n12/10 Raccoon City Electric Co. Utility — (210.55)\n12/12 Online Bill Pay - Raccoon City Mortgage Mortgage — (1,250.00)\n12/15 Costco Wholesale #723 Grocery — (287.34)\n12/20 Delta Airlines - Holiday Travel Travel — (548.00)\n12/24 Christmas Dinner - Raccoon Steakhouse Dining — (198.45)\n12/28 ATM Withdrawal - Downtown Branch Cash — (300.00)\nClosing Balance 5,193.02\nPrivacy Notice\nRaccoon City Bank protects your personal information and shares it only as permitted by law. For the full Privacy Notice visit www.racconcitybank.com/privacy or contact Customer Service.\nFDIC Insurance\nDeposits are insured by the FDIC up to $250,000 per depositor, per ownership category. Visit www.fdic.gov for details.\nImportant Notice: Account Terms & Conditions\nYour account is governed by the Raccoon City Bank Personal Account Agreement, the Schedule of Fees, and applicable federal and state regulations.\nBy maintaining your account, you agree to be bound by these terms, which may be amended from time to time upon proper notice. Copies of all governing documents are available at any branch or at www.racooncitybank.com/legal.\nRaccoon City Bank, N.A. (cid:127) P.O. Box 1998, Raccoon City, MO 63901 (cid:127) 1-800-RCB-BANK (cid:127) www.raccooncitybank.com | This statement is for informational purposes only. Please retain for your records.
"""

# ── Expected Ground Truth ─────────────────────────────────────────────────────
# This is the exact JSON your parse_transactions tool should return.
# Adjust field names to match your actual API response schema.

EXPECTED_TRANSACTIONS = [
{"date": "2024-12-03", "description": "Direct Deposit - Umbrella Corp Payroll", "amount": 2850.0, "type": "credit", "category": ""},
{"date": "2024-12-05", "description": "Holiday Gift Shopping - Amazon Online Shopping", "amount": -412.88, "type": "debit", "category": ""},
{"date": "2024-12-08", "description": "Best Buy #1089 Electronics", "amount": -329.99, "type": "debit", "category": ""},
{"date": "2024-12-10", "description": "Raccoon City Electric Co. Utility", "amount": -210.55, "type": "debit", "category": ""},
{"date": "2024-12-12", "description": "Online Bill Pay - Raccoon City Mortgage Mortgage", "amount": -1250.0, "type": "debit", "category": ""},
{"date": "2024-12-15", "description": "Costco Wholesale #723 Grocery", "amount": -287.34, "type": "debit", "category": ""},
{"date": "2024-12-20", "description": "Delta Airlines - Holiday Travel", "amount": -548.0, "type": "debit", "category": ""},
{"date": "2024-12-24", "description": "Christmas Dinner - Raccoon Steakhouse Dining", "amount": -198.45, "type": "debit", "category": ""},
{"date": "2024-12-28", "description": "ATM Withdrawal - Downtown Branch Cash", "amount": -300.0, "type": "debit", "category": ""}
]

# ── Prompt Variations ─────────────────────────────────────────────────────────

PROMPTS = [
    {
        "name": "Basic",
        "text": "Extract all transactions from this bank statement text:\n\n{pdf_text}"
    },
    {
        "name": "Structured JSON",
        "text": (
            "Extract all transactions from the bank statement below.\n"
            "Return ONLY a JSON array. Each object must have: date (YYYY-MM-DD), "
            "description (string), amount (float, negative for debits), type (string: 'debit' or 'credit').\n"
            "No explanation, no markdown.\n\n{pdf_text}"
        )
    },
    {
        "name": "Role + Schema",
        "text": (
            "You are a financial data extraction assistant.\n"
            "Extract every transaction from the bank statement text below.\n"
            "Output ONLY a valid JSON array with these exact fields:\n"
            "  - date: string in YYYY-MM-DD format\n"
            "  - description: string\n"
            "  - amount: float (negative = debit, positive = credit)\n"
            "  - type: string ('debit' or 'credit')\n"
            "Exclude opening/closing balance lines. No commentary.\n\n{pdf_text}"
        )
    },
    {
        "name": "Few-shot example",
        "text": (
            "Extract transactions from a bank statement. Return a JSON array only.\n\n"
            "Example input:\n"
            "12/03 Direct Deposit - Umbrella Corp Payroll —2,850.00\n\n"
            "Example output:\n"
            "date=2024-12-03,description=Direct Deposit - Umbrella Corp Payroll,amount=—2,850.00\n\n"
            "Now extract all transactions from:\n\n{pdf_text}"
        )
    },
    {
        "name": "Chain of thought",
        "text": (
            "Think step by step:\n"
            "1. Identify each transaction line (skip opening/closing balance)\n"
            "2. Parse the date, description, amount (negative=debit), and type ('debit' or 'credit')\n"
            "3. Return all transactions as a JSON array with fields: "
            "date (YYYY-MM-DD), description, amount, type\n"
            "Return ONLY the JSON array at the end.\n\n{pdf_text}"
        )
    },
]

# ── Scoring ───────────────────────────────────────────────────────────────────

def parse_response(raw: str) -> list[dict] | None:
    """Extract JSON array from LLM response, handling markdown fences."""
    raw = raw.strip()
    # Strip markdown code fences if present
    if "```" in raw:
        lines = raw.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        raw = "\n".join(lines).strip()
    # Find first [ and last ]
    start = raw.find("[")
    end = raw.rfind("]")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return None


def normalize_amount(val) -> float:
    """Normalize amount to float, handling strings like '-1,500.00'."""
    if isinstance(val, str):
        val = val.replace(",", "").replace(" ", "")
    return round(float(val), 2)


def score_transactions(actual: list[dict], expected: list[dict]) -> dict:
    """
    Score extracted transactions against expected ground truth.
    Returns per-field accuracy metrics.
    """
    total = len(expected)
    if not actual:
        return {
            "matched": 0,
            "total_expected": total,
            "total_actual": 0,
            "hallucinated": 0,
            "missed": total,
            "field_accuracy": {"date": 0, "description": 0, "amount": 0, "balance": 0},
            "overall_accuracy": 0.0,
        }

    matched_expected = set()
    matched_actual = set()
    field_hits = {"date": 0, "description": 0, "amount": 0, "balance": 0}

    for i, exp in enumerate(expected):
        for j, act in enumerate(actual):
            if j in matched_actual:
                continue
            # Match on date + amount as primary key
            try:
                date_match = str(act.get("date", "")).strip() == str(exp["date"]).strip()
                amount_match = abs(normalize_amount(act.get("amount", 0)) - normalize_amount(exp["amount"])) < 0.01
            except (ValueError, TypeError):
                continue

            if date_match and amount_match:
                matched_expected.add(i)
                matched_actual.add(j)
                # Score individual fields
                if date_match:
                    field_hits["date"] += 1
                if amount_match:
                    field_hits["amount"] += 1
                try:
                    if abs(normalize_amount(act.get("amount", 0)) - normalize_amount(exp["amount"])) < 0.01:
                        field_hits["amount"] += 1
                except (ValueError, TypeError):
                    pass
                act_desc = str(act.get("description", "")).strip().upper()
                exp_desc = str(exp["description"]).strip().upper()
                if act_desc == exp_desc or exp_desc in act_desc or act_desc in exp_desc:
                    field_hits["description"] += 1
                break

    matched = len(matched_expected)
    hallucinated = len(actual) - len(matched_actual)
    missed = total - matched

    field_accuracy = {k: round(v / total * 100, 1) for k, v in field_hits.items()}
    overall = round(matched / total * 100, 1)

    return {
        "matched": matched,
        "total_expected": total,
        "total_actual": len(actual),
        "hallucinated": hallucinated,
        "missed": missed,
        "field_accuracy": field_accuracy,
        "overall_accuracy": overall,
    }


# ── API Call ──────────────────────────────────────────────────────────────────

def call_mcpo(prompt_text: str) -> tuple[str | None, float]:
    """
    Call the mcpo parse_transactions endpoint.
    Returns (raw_response_text, elapsed_seconds).
    Adjust the payload structure to match your actual mcpo tool's input schema.
    """
    payload = {
        "raw_text": prompt_text,
        "account": EVAL_ACCOUNT,
    }
    start = time.time()
    try:
        response = requests.post(
            MCPO_ENDPOINT,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        elapsed = time.time() - start
        response.raise_for_status()
        data = response.json()
        # mcpo wraps tool responses — extract the text content
        # Adjust this path based on your actual response structure
        if isinstance(data, list):
            raw = json.dumps(data)
        elif isinstance(data, dict):
            raw = data.get("result") or data.get("content") or data.get("text") or json.dumps(data)
        else:
            raw = str(data)
        return raw, elapsed
    except requests.exceptions.Timeout:
        return None, time.time() - start
    except requests.exceptions.RequestException as e:
        console.print(f"[red]Request error: {e}[/red]")
        return None, time.time() - start


# ── Main Eval Loop ────────────────────────────────────────────────────────────

def run_eval():
    console.rule("[bold cyan]LLM Transaction Extraction Eval[/bold cyan]")
    console.print(f"Host     : [yellow]{EVAL_HOST}[/yellow]")
    console.print(f"Model    : [yellow]{EVAL_MODEL}[/yellow]")
    console.print(f"Endpoint : [yellow]{MCPO_ENDPOINT}[/yellow]")
    console.print(f"Output   : [yellow]{OUTPUT_FILE}[/yellow]")
    console.print(f"Prompts to test: [yellow]{len(PROMPTS)}[/yellow]")
    console.print(f"Expected transactions: [yellow]{len(EXPECTED_TRANSACTIONS)}[/yellow]\n")

    results = []

    for i, prompt in enumerate(PROMPTS, 1):
        console.rule(f"[bold]Prompt {i}/{len(PROMPTS)}: {prompt['name']}[/bold]")

        # Inject PDF text into prompt
        full_prompt = prompt["text"].format(pdf_text=SAMPLE_PDF_TEXT)
        console.print(f"[dim]{full_prompt[:200]}...[/dim]\n")

        # Call API
        console.print("[cyan]Calling mcpo endpoint...[/cyan]")
        raw_response, elapsed = call_mcpo(full_prompt)

        if raw_response is None:
            console.print("[red]✗ Request failed or timed out[/red]")
            results.append({
                "prompt_name": prompt["name"],
                "elapsed": elapsed,
                "score": None,
                "error": "timeout/error",
            })
            continue

        console.print(f"[green]✓ Response received in {elapsed:.2f}s[/green]")
        console.print(f"[dim]Raw response preview: {raw_response[:300]}[/dim]\n")

        # Parse response
        parsed = parse_response(raw_response)
        if parsed is None:
            console.print("[red]✗ Could not parse JSON from response[/red]")
            results.append({
                "prompt_name": prompt["name"],
                "elapsed": elapsed,
                "score": None,
                "error": "json_parse_failed",
                "raw": raw_response[:500],
            })
            continue

        console.print(f"[green]✓ Parsed {len(parsed)} transactions from response[/green]")

        # Score
        score = score_transactions(parsed, EXPECTED_TRANSACTIONS)
        results.append({
            "prompt_name": prompt["name"],
            "elapsed": elapsed,
            "score": score,
            "error": None,
        })

        # Print per-prompt detail
        rprint(f"  Overall accuracy : [bold green]{score['overall_accuracy']}%[/bold green]")
        rprint(f"  Matched          : {score['matched']} / {score['total_expected']}")
        rprint(f"  Hallucinated     : [{'red' if score['hallucinated'] > 0 else 'green'}]{score['hallucinated']}[/{'red' if score['hallucinated'] > 0 else 'green'}]")
        rprint(f"  Missed           : [{'red' if score['missed'] > 0 else 'green'}]{score['missed']}[/{'red' if score['missed'] > 0 else 'green'}]")
        rprint(f"  Field accuracy   : {score['field_accuracy']}")
        rprint(f"  Response time    : {elapsed:.2f}s\n")

    # ── Summary Table ─────────────────────────────────────────────────────────
    console.rule("[bold cyan]Summary[/bold cyan]")
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Prompt",          style="cyan",  min_width=20)
    table.add_column("Accuracy",        justify="right")
    table.add_column("Matched",         justify="right")
    table.add_column("Hallucinated",    justify="right")
    table.add_column("Missed",          justify="right")
    table.add_column("Date %",          justify="right")
    table.add_column("Amount %",        justify="right")
    table.add_column("Balance %",       justify="right")
    table.add_column("Desc %",          justify="right")
    table.add_column("Time (s)",        justify="right")
    table.add_column("Status",          justify="center")

    for r in results:
        if r["score"]:
            s = r["score"]
            fa = s["field_accuracy"]
            acc_color = "green" if s["overall_accuracy"] >= 90 else "yellow" if s["overall_accuracy"] >= 70 else "red"
            table.add_row(
                r["prompt_name"],
                f"[{acc_color}]{s['overall_accuracy']}%[/{acc_color}]",
                str(s["matched"]),
                f"[{'red' if s['hallucinated'] > 0 else 'green'}]{s['hallucinated']}[/{'red' if s['hallucinated'] > 0 else 'green'}]",
                f"[{'red' if s['missed'] > 0 else 'green'}]{s['missed']}[/{'red' if s['missed'] > 0 else 'green'}]",
                f"{fa['date']}%",
                f"{fa['amount']}%",
                f"{fa['balance']}%",
                f"{fa['description']}%",
                f"{r['elapsed']:.2f}",
                "[green]✓[/green]",
            )
        else:
            table.add_row(
                r["prompt_name"],
                "-", "-", "-", "-", "-", "-", "-", "-",
                f"{r['elapsed']:.2f}",
                f"[red]✗ {r.get('error', 'failed')}[/red]",
            )

    console.print(table)

    # Best prompt recommendation
    scored = [r for r in results if r["score"]]
    if scored:
        best = max(scored, key=lambda r: (r["score"]["overall_accuracy"], -r["elapsed"]))
        fastest = min(scored, key=lambda r: r["elapsed"])
        console.print(f"\n[bold green]Best accuracy :[/bold green] {best['prompt_name']} ({best['score']['overall_accuracy']}%)")
        console.print(f"[bold cyan]Fastest       :[/bold cyan] {fastest['prompt_name']} ({fastest['elapsed']:.2f}s)")

    # Save full results to JSON
    output = {
        "host": EVAL_HOST,
        "model": EVAL_MODEL,
        "endpoint": MCPO_ENDPOINT,
        "results": results,
    }
    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, indent=2, default=str)
    console.print(f"\n[dim]Full results saved to {OUTPUT_FILE}[/dim]")


if __name__ == "__main__":
    run_eval()