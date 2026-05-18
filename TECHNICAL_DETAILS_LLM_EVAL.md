# LLM Evaluation Framework
**Finance Transaction Extraction — Technical Design & Test Results**
Version 1.0 | March 2026

---

## 1. Introduction & Motivation

Large Language Models (LLMs) are increasingly used as the reasoning layer in production applications — orchestrating tool calls, extracting structured data, and synthesizing results. However, unlike traditional software where correctness is deterministic, LLM behaviour is probabilistic and highly sensitive to model choice, quantization level, prompt phrasing, and hardware constraints.

In this context, a structured evaluation framework is not optional — it is a fundamental engineering requirement for any LLM-powered application. Without evaluation, you cannot:

- Know whether a model actually performs the task reliably
- Compare models objectively across accuracy and performance dimensions
- Identify which prompt phrasings are robust vs fragile
- Detect regressions when models or prompts are updated
- Make informed trade-offs between speed and accuracy in production

This document describes the design, methodology, and results of an LLM evaluation framework built specifically for the Finance Assistant application, targeting the transaction extraction task.

---

## 2. Why LLM Evaluation Is Necessary

### 2.1 Non-Determinism

Unlike a conventional function that returns the same output for the same input, LLMs can produce different outputs on repeated calls for the same prompt. Temperature settings, sampling strategies, and internal model state all introduce variability. Evaluation must run multiple prompt variations and aggregate results to get a stable picture of model behaviour.

### 2.2 Prompt Sensitivity

The same model can produce dramatically different results based on minor changes in prompt phrasing. In our evaluation, Mistral 4B achieved 100% accuracy on 2 of 4 prompt variants and failed entirely on the other 2 — all against identical input data. This prompt sensitivity is more pronounced in smaller models (under 8B parameters) and must be quantified empirically.

### 2.3 Model Capability Varies by Task

No single model is universally best. Different models are optimised for different tasks — instruction following, structured output generation, reasoning, tool use. A model that excels at orchestrating tool calls may perform poorly at structured data extraction, and vice versa. Evaluation across multiple models is required to match each model to its optimal role.

### 2.4 Hardware Constraints Change the Calculus

In local inference environments (Ollama, LM Studio), available VRAM, quantization level, and context window size directly affect both accuracy and latency. A model evaluated in an unconstrained cloud environment may behave very differently on an 8GB VRAM consumer GPU. Evaluation must be run on the actual target hardware.

### 2.5 The Cost of Getting It Wrong

For financial applications, incorrect transaction extraction has direct consequences — missed transactions, incorrect amounts, or hallucinated rows lead to data integrity failures. Evaluation provides a measurable accuracy baseline that the application must meet before going to production.

---

## 3. Evaluation Script Design

### 3.1 Architecture Overview

The evaluation script operates as a standalone test harness that calls the live MCP API endpoint via the mcpo REST proxy. This design choice ensures the evaluation exercises the full production code path rather than a simulated environment.

| Variable | Description |
|---|---|
| `EVAL_HOST` | Target machine running LM Studio or Ollama |
| `EVAL_MODEL` | Model identifier (used in output filename) |
| `EVAL_ACCOUNT` | Account ID passed to the MCP `parse_transactions` API |
| `MCPO_ENDPOINT` | Derived from host — points to mcpo REST proxy |
| `SAMPLE_PDF_TEXT` | Fixed input text extracted from a real bank statement |
| `EXPECTED_TRANSACTIONS` | Ground truth JSON array for scoring |
| `PROMPTS` | List of prompt variants to test |
| `OUTPUT_FILE` | Named `{host}_{model}_eval_results.json` |

### 3.2 Test Flow

For each prompt variant, the script executes the following sequence:

1. Inject the fixed PDF text into the prompt template
2. POST to the mcpo `/parse_transactions` endpoint with `raw_text` and `account` fields
3. Record response time (wall clock from request to response)
4. Parse JSON array from response (strips markdown fences if present)
5. Score extracted transactions against ground truth
6. Append result to output JSON file

### 3.3 Scoring Methodology

Transactions are matched using `date + amount` as a composite primary key (within a 0.01 tolerance for floating point). Once matched, individual fields are scored separately:

- `date`: exact string match in `YYYY-MM-DD` format
- `amount`: float match within 0.01 tolerance
- `balance`: float match within 0.01 tolerance
- `description`: substring match (case-insensitive) to allow minor formatting variation

Three counters are tracked per run: **matched** (correct), **missed** (expected but not returned), and **hallucinated** (returned but not in ground truth). Overall accuracy is `matched / total_expected` expressed as a percentage.

### 3.4 Output

Each test run produces a JSON file named `{host}_{model}_eval_results.json` containing `host`, `model`, `endpoint` metadata and per-prompt results. This allows results from different machines and models to be stored alongside each other for comparison without overwriting.

---

## 4. Prompt Variants Tested

Five prompt variants were defined to test a range of phrasing strategies, from minimal to highly structured:

| Prompt Name | Strategy |
|---|---|
| Basic | Minimal instruction — "extract all transactions from this text" |
| Structured JSON | Explicit JSON schema with field names and types |
| Role + Schema | System role assignment combined with strict field schema |
| Few-shot Example | One input/output example before the actual data |
| Chain of Thought | Step-by-step reasoning instruction before extraction |

---

## 5. Test Results

### 5.1 Mistral 4B

| Prompt | Accuracy | Matched | Hallucinated | Avg Time |
|---|---|---|---|---|
| Basic | 0% | 0/10 | 0 | 6s |
| Structured JSON | 100% | 10/10 | 0 | 6s |
| Role + Schema | 100% | 10/10 | 0 | 6s |
| Few-shot Example | 0% | 0/10 | 0 | 6s |
| Chain of Thought | 0% | 0/10 | 0 | 6s |

> **Observation:** Mistral 4B is highly prompt-sensitive. Structured prompts with explicit field schemas consistently succeed. Open-ended or reasoning-heavy prompts fail entirely. Speed is excellent at 6s average.

### 5.2 Gemma 8B

| Prompt | Accuracy | Matched | Hallucinated | Avg Time |
|---|---|---|---|---|
| Basic | 100% | 10/10 | 0 | 30s |
| Structured JSON | 100% | 10/10 | 0 | 30s |
| Role + Schema | 100% | 10/10 | 0 | 30s |
| Few-shot Example | 100% | 10/10 | 0 | 30s |
| Chain of Thought | 100% | 10/10 | 0 | 30s |

> **Observation:** Gemma 8B achieves perfect accuracy across all prompt variants. It is robust to prompt phrasing and can handle open-ended instructions reliably. The trade-off is a 5x increase in response time compared to Mistral 4B.

### 5.3 Qwen3.5 9B

| Prompt | Accuracy (Think ON) | Accuracy (Think OFF) | Time ON | Time OFF | Notes |
|---|---|---|---|---|---|
| All variants | 50% | 50% | 50s | 18s | Disabling thinking improves speed 3x but accuracy unchanged |

> **Observation:** Qwen3.5 9B underperforms relative to its parameter count for this task. Disabling thinking mode significantly improves speed but does not improve accuracy. The model is not well-suited for financial transaction extraction in this configuration.

---

## 6. Conclusions & Recommendations

### 6.1 Key Findings

- Different LLMs produce different results based on training data, architecture, and fine-tuning. There is no universally optimal model for all tasks.
- Prompt sensitivity is inversely correlated with model size. Smaller models (Mistral 4B) require precisely structured prompts while larger models (Gemma 8B) handle varied phrasing reliably.
- Bigger models are generally more accurate but slower. The Gemma 8B / Mistral 4B result shows a 5x speed difference for equivalent accuracy on the optimal prompt.
- Thinking mode in reasoning-optimised models (Qwen3) trades speed for accuracy. Disabling it improved speed by 64% but also degraded accuracy — indicating the reasoning was doing real work.
- For production use, the best-performing prompt must be locked in and not varied — prompt drift is a source of regression.

### 6.2 Recommended Production Setup

Based on evaluation results, the recommended two-model production strategy is:

- **Primary:** Mistral 4B with `Structured JSON` or `Role + Schema` prompt — 6s response, 100% accuracy on validated prompts
- **Fallback:** Gemma 8B — triggered when Mistral returns unparseable JSON or transaction count is below expected threshold

This hybrid approach delivers Mistral's speed on the happy path with Gemma's robustness as a safety net. The fallback trigger rate in production should be monitored to guide further prompt optimisation.

### 6.3 Ongoing Evaluation Recommendations

- Re-run evals whenever the model is updated or replaced
- Re-run evals when PDF statement formats change (new bank, new layout)
- Track fallback trigger rate in production as a leading indicator of model degradation
- Expand the ground truth dataset beyond the initial test statement for broader coverage

---

## 7. Running the Evaluation Script

### Prerequisites

```bash
pip install requests rich
```

### Configuration

Edit the top of `llm_eval.py` before each test run:

```python
EVAL_HOST    = "localhost"   # machine running Ollama/LM Studio
EVAL_MODEL   = "mistral-7b"  # model under test
EVAL_ACCOUNT = "XXXX-1234"   # account ID for parse_transactions API
```

### Run

```bash
python llm_eval.py
```

### Output

Results are saved to `{host}_{model}_eval_results.json` in the working directory. Run across multiple models and machines to accumulate a comparable result set.

---

*End of Document*
