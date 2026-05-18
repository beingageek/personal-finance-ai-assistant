# Getting Started Guide

Welcome to the **Personal Finance AI Assistant**! Follow this step-by-step guide to set up the environment, spin up the local AI servers, ingest sample bank statements, and run conversational financial queries.

---

## 📋 Prerequisites & Requirements

Before starting, ensure you have the following installed on your machine:
*   [Docker](https://www.docker.com/products/docker-desktop/) (with Docker Compose)
*   [Python 3.12+](https://www.python.org/downloads/) (to generate test files or run local tasks)
*   [Git](https://git-scm.com/)

---

## 🚀 Step-by-Step Setup

### Step 1: Clone the Repository
Clone the repository to your local machine and navigate into the project directory:
```bash
git clone https://github.com/beingageek/personal-finance-ai-assistant.git
cd personal-finance-ai-assistant
```

### Step 2: Make Shell Scripts Executable
Ensure all helper and network utility shell scripts in the `scripts` directory are executable:
```bash
chmod +x scripts/*.sh
```

### Step 3: Run the Setup Script
Run the workspace setup script to automatically initialize all required data folders, database files, and config templates:
```bash
./setup.sh
```
*This will create the target folders `data/database`, `data/firefly_data`, `data/exports`, `data/llm_model`, `data/statements`, and `logs` as well as empty database templates (`finance.db`, `firefly.db`) and a `.env` file.*

### Step 4: Generate Sample Bank Statements
Generate mock transaction statements (PDFs) to test the ingestion pipeline:
```bash
python3 test/gen_statements.py
```
*This places sample bank statements inside `data/statements/` for testing ingestion.*

### Step 5: Choose a Docker Compose Configuration
Depending on your hardware capability, select the appropriate Compose configuration:
*   **CPU-Only Configuration**: Standard `docker-compose.yml` (uses standard image setups).
*   **CUDA-Accelerated Configuration**: If you have a compatible NVIDIA GPU, configure/rename `docker-compose.yml` or use a GPU-enabled base image for the `llama.cpp` container.
*   **Dual LLM Instances**: If you want to run dual `llama.cpp` instances (e.g. one for query/reasoning and one for extraction), use `docker-compose-dual.yml`.

### Step 6: Download & Position the LLM Model
Download a high-quality GGUF model optimized for tool-calling (such as **Ministral 3B** or **Qwen 2.5 7B**):
1. Download the `.gguf` file from Hugging Face.
2. Place the file inside the project directory under:
   ```path
   data/llm_model/
   ```
3. Update the `LLM_MODEL` / `LLM_EXTRACTION_MODEL` filename in your `.env` and configure the mounted model path in `docker-compose.yml` so the server spins up with your selected GGUF.

### Step 7: Build the Containers
Build the custom Docker images (including the MCP server with its Python dependencies):
```bash
docker compose build
```

### Step 8: Start the Services
Start all containers in the background:
```bash
docker compose up -d
```
*This spins up Open WebUI, the llama.cpp server, the MCP server, and the visualization tools.*

### Step 9: Configure and Verify the Docker Network (Optional)
To ensure isolation and local-first privacy, you can configure your firewall rules to lock down container networking:
*   **Configure firewall rules**: `sudo ./scripts/setup_network.sh`
*   **Clean up firewall rules**: `sudo ./scripts/cleanup_network.sh`

Verify that all Docker containers are successfully bridged and able to communicate with each other:
```bash
./scripts/verify_network.sh
```

---

## ⚙️ Open WebUI Setup & Integration

### Step 10: Launch the Interface
Open your web browser and navigate to the Open WebUI client:
👉 **[http://localhost:8080](http://localhost:8080)**

*Create a local owner account on your first login (all accounts and chats remain entirely local on your machine).*

### Step 11: Connect to the Local LLM Server
1. In Open WebUI, navigate to **Settings** > **Admin Settings** > **Connections**.
2. Under **OpenAI API**, add the connection details pointing to your local `llama.cpp` container:
   *   **API URL**: `http://localhost:8081/v1` (or the container name internal resolution `http://llama-cpp:8081/v1`)
3. Save the connection, head back to the chat screen, select your model, and send a short prompt to verify that chat replies work perfectly.

### Step 12: Configure the Model Context Protocol (MCP) Servers
To grant your conversational chat access to local files and financial database utilities:
1. Go to **Settings** > **Admin Settings** > **Webhooks / Connections / MCP**.
2. Add the **Ingestion Agent** tool connection:
   *   **Name**: `Finance Ingestion`
   *   **Type**: `SSE`
   *   **URL**: `http://finance-mcp-server:8080/mcp/ingestion/mcp`
3. Add the **Query Agent** tool connection:
   *   **Name**: `Finance Query`
   *   **Type**: `SSE`
   *   **URL**: `http://finance-mcp-server:8080/mcp/query/mcp`
4. Click **Save/Submit**. Open WebUI will handshake with both MCP tool endpoints, importing the actions into the model's environment.

---

## 💬 Running Your First Prompts

Open a new chat tab in Open WebUI. You can now use conversational prompts to interact with your data. Check [sample_prompts.txt](sample_prompts.txt) for ready-to-use prompts, such as:

*   **List statements**: *"Use the Finance Ingestion tool to list my PDF statements in folder /data/statements/"*
*   **Parse a statement**: *"Process the December 2024 file for Chris Redfield, parse the transactions, and write them to the DB."*
*   **Query transaction totals**: *"Use the Finance Query to get transaction aggregates for account 'Chris Redfield' from 2024-10-01 to 2025-03-31."*

---
Enjoy your fully private, local Personal Finance AI Assistant! 🔒🛡️
