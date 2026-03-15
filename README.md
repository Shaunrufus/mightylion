# MightyLion — Autonomous AI Agent Platform

> A self-hosted autonomous AI agent system controlled via Telegram and mobile browser.
> Executes tasks, controls your PC, builds apps, and integrates with ALPHA voice assistant.

![Status](https://img.shields.io/badge/status-active-brightgreen)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![n8n](https://img.shields.io/badge/n8n-self--hosted-orange)
![License](https://img.shields.io/badge/license-MIT-green)

---

## What MightyLion Can Do

- 🤖 Receive commands via Telegram or mobile browser
- 🖥️ Control your PC (screenshot, open apps, type, click, shell commands)
- 🏗️ Build complete web apps using 5 AI agents in sequence
- 🧠 Remember context across sessions
- 🎙️ Integrate with ALPHA voice assistant
- 🔄 Self-upgrade by creating new n8n workflows autonomously
- 📊 Multi-model routing (Claude, Gemini, Groq based on task)

---

## Architecture

\\\
Telegram / Mobile UI
        ↓
   n8n Master Orchestrator (port 5678)
        ↓
   Task Router → PC Bridge / LLM / Multi-Agent Builder
        ↓
   PC Bridge (port 8765) → Windows PC Control
\\\

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Workflow Engine | n8n (self-hosted Docker) |
| PC Control | Python Flask (PC Bridge) |
| LLM Brain | OpenRouter (Claude, Gemini) + Groq |
| Tunnel | ngrok (permanent domain) |
| Mobile UI | Vanilla HTML/JS |
| Voice | ALPHA (separate repo) |

---

## Project Structure

\\\
MightLionWorkspace/
├── mightylion_pc_bridge.py    # PC control server (port 8765)
├── mightylion_mobile.html     # Mobile web UI
├── mightlion_smart.html       # Smart UI with model selector
├── start_alpha_tunnel.py      # Cloudflare tunnel + Telegram notification
├── START_ALL.bat              # One-click startup script
├── memory.json                # Bot conversation memory
├── backup-now.ps1             # Workflow backup script
├── .env.example               # Environment variables template
└── projects/                  # Apps built by Multi-Agent Builder
\\\

---

## Quick Start

### 1. Prerequisites
- Docker Desktop
- Python 3.10+
- ngrok account (free)

### 2. Clone and setup
\\\ash
git clone https://github.com/Shaunrufus/mightylion.git
cd mightylion
copy .env.example .env
# Edit .env with your API keys
\\\

### 3. Start everything
\\\
Double-click START_ALL.bat
\\\

### 4. Set Telegram webhook
\\\powershell
Invoke-RestMethod -Uri "https://api.telegram.org/bot<TOKEN>/setWebhook" -Method POST -Body (@{url="https://<ngrok-domain>/webhook/mightlion"} | ConvertTo-Json) -ContentType "application/json"
\\\

---

## Multi-Agent App Builder

Send to Telegram bot:
\\\
build: password generator with dark UI
\\\

Choose model:
\\\
build: password generator with dark UI [smart]
\\\

Models available:
- \[fast]\ — Groq Llama 70B (Free)
- \[gemini]\ — Gemini 2.0 Flash (~.001)
- \[smart]\ — Claude Sonnet 4.5 (Best quality)
- \[genius]\ — Claude Opus 4.5 (Most powerful)

---

## PC Bridge Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| /status | GET | System status |
| /screenshot | POST | Take screenshot |
| /open_app | POST | Open application |
| /shell | POST | Run shell command |
| /type | POST | Type text |
| /click | POST | Mouse click |
| /system_info | GET | CPU/RAM stats |
| /ocr | POST | Read screen text |

---

## Roadmap

- [x] Telegram bot control
- [x] PC Bridge (screenshot, apps, shell)
- [x] Multi-agent app builder
- [x] Model selection with cost estimates
- [x] ALPHA voice integration
- [x] One-click startup
- [ ] Oracle Cloud deployment (always-on)
- [ ] WhatsApp integration
- [ ] MightyHub dashboard
- [ ] Multi-user support

---

## Related

- [ALPHA Voice Assistant](https://github.com/Shaunrufus/ALPHA) — Voice interface for MightyLion

---

Built by [Shaun Rufus](https://github.com/Shaunrufus)
