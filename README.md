# HardwareMind AI 🧠
### A local-first Linux hardware Q&A assistant

HardwareMind AI answers natural-language questions about a Linux laptop by collecting real system information through fixed, read-only inspection tools. An optional local Ollama model selects the relevant tools and explains the verified results.

## Why this project is different
- **Tool calling, not guessing:** the assistant gathers hardware facts before answering.
- **Allow-listed execution:** the model can select only registered tool IDs. It cannot provide shell commands.
- **No shell:** commands run with `subprocess.run(..., shell=False)`, fixed executable/arguments and a timeout.
- **Least privilege:** the application does not run as root and does not invoke sudo. Firmware memory topology may be unavailable without permission.
- **Uncertainty-aware:** missing utilities and inaccessible data are reported as unavailable.
- **Local-first AI:** Ollama can run on the same machine. No external LLM API is required.
- **Transparent preview mode:** sample specifications are explicitly labelled and are never presented as live measurements.

## Architecture

```text
User question
     |
     v
Tool selector (local Ollama function calling)
     |  fallback: deterministic intent router
     v
Allow-listed tool registry
     |
     v
Fixed Linux commands (shell=False, timeout)
     |
     v
Parsers -> normalized JSON
     |
     v
Ollama answer synthesis (facts only)
     |
     v
Streamlit chat UI + inspection trace
```

## Features
- CPU: model, architecture, sockets, cores and threads (`lscpu`)
- Memory: total, used and available memory (`free -b`)
- Storage: disk model, size, transport and SSD/HDD/NVMe estimate (`lsblk`)
- GPU: display and 3D controller listing (`lspci`)
- Optional firmware memory topology (`dmidecode -t memory`, unprivileged attempt)
- Follow-up chat within a Streamlit session
- Refreshable hardware cache
- Preview mode for non-Linux development machines

## Run locally

### 1. Requirements
- Python 3.10+
- Linux for live hardware inspection
- `lscpu`, `free`, `lsblk`, `lspci` (install `pciutils` if `lspci` is missing)
- Optional: Ollama and a tool-capable local model

### 2. Install

```bash
git clone https://github.com/YOUR-USERNAME/HardwareMind-AI.git
cd HardwareMind-AI

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Optional local AI

Install Ollama from https://ollama.com/ and pull a model:

```bash
ollama pull qwen2.5:3b
```

Keep Ollama running locally. In HardwareMind AI, leave **Use local Ollama AI** enabled and use model `qwen2.5:3b`.

If Ollama is not running, the app automatically falls back to a deterministic intent router and verified-data response formatter.

### 4. Start the app

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Windows / hosted preview

The assignment asks for a Linux laptop assistant. Live hardware inspection is intentionally Linux-only. On Windows or a hosted Streamlit instance, switch on **Preview with sample hardware** to explore the UI. Sample values are illustrative and clearly labelled; they are not measurements from your machine.

A public Streamlit deployment runs on a remote server and therefore cannot inspect a visitor's personal laptop. Use the local app for the real hardware demonstration. A hosted preview is only for showcasing the interface.

## Safety design
1. The model calls `inspect_hardware` with an enum of known categories.
2. The application validates every category against its registry.
3. Each category maps to a fixed executable and fixed arguments.
4. `shell=False`, a six-second timeout, bounded output and a minimal environment are used.
5. No user-controlled command string, arbitrary path, shell operator or model-supplied flag reaches subprocess.
6. No command changes system state.
7. The app never requests root access. Firmware data that requires elevated permissions is reported as unavailable.

## Limitations / honest reporting
- `dmidecode` may be absent or permission-restricted.
- Firmware slot counts and maximum capacity are not always exposed and may be inaccurate.
- `lsblk` transport/rotation metadata is used to estimate disk type; it is not a full hardware benchmark.
- `lspci` may show a GPU controller without identifying the exact marketed GPU name.
- RAM upgrade compatibility cannot be guaranteed from slot count alone. Check the laptop manufacturer's model-specific documentation.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Demo questions
- How much RAM do I have?
- Tell me about my CPU.
- Is my SSD NVMe?
- What graphics hardware do I have?
- Can I upgrade my RAM?

## Deployment
You can deploy the Streamlit interface from GitHub using Streamlit Community Cloud. The deployed app is a remote preview and does **not** inspect a viewer's own laptop. Follow https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app.

## Suggested demo recording
1. Introduce HardwareMind AI and the problem it solves.
2. Show the CPU/RAM/storage/GPU overview.
3. Ask 3–4 questions.
4. Expand “See what the assistant inspected” to show normalized JSON.
5. Explain allow-listed tools, `shell=False`, timeouts and local Ollama.
6. State the limitations honestly.

---
Built as an AI Engineering assignment prototype.
