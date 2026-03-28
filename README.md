# Notion Editorial Workflow

[![OpenClaw Skill](https://img.shields.io/badge/OpenClaw-Native_Skill-blue)](https://github.com/openclaw-ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An Agent-Native, fully automated editorial pipeline for Notion, designed exclusively for the [OpenClaw](https://github.com/openclaw-ai) ecosystem.

This skill transforms your OpenClaw agent into an autonomous digital editor that discovers topics, drafts articles, and rigorously self-reviews its work before marking it as complete.

## 🌟 Key Features

- **Agent-Native Architecture**: No hardcoded LLM configurations or generic vendor prompt wrappers. The reasoning, tone-shaping, and multi-round reflection rely 100% on the innate capabilities of your configured OpenClaw Agent.
- **De-AI Self-Review Loop**: Automatically reviews its own drafts (up to 5 rounds) to eliminate "AI clichés," ensure factual depth, and align with your personalized brand tone. 
- **Automated Workflow via Cron**: Set up simple Notion status property flags (`topic` → `writing` → `review` → `done`), and trigger drafting or polling fully asynchronously via OpenClaw's native cron scheduling.
- **IM Notification Delivery**: Once work is completed, the agent automatically announces operation results to your connected Feishu/Discord/Telegram channels via OpenClaw's IM delivery abstraction.

## 📂 Repository Structure

- `SKILL.md` -> The cognitive blueprint for the Agent. It guides the Agent through topic generation, outline drafting, article writing, and the 5-round review loop. It also includes an onboarding conversational script.
- `src/` & `scripts/` -> Deterministic Python IO tools for interacting with the Notion API (creating pages, appending blocks, reading statuses).
- `assets/` -> Pure Markdown placeholders for your custom `default-style-guide.md` and `default-topic-requirements.md`. Modify these to shape the Agent's soul.
- `config.example.toml` -> The template for local, git-ignored configuration (stores Notion credentials only).

## 🚀 Installation & Onboarding

1. Clone or clone this repository into your OpenClaw workspace:
   ```bash
   cd ~/.openclaw/workspace-<your-agent>/skills
   git clone https://github.com/your-username/notion-editorial-workflow.git
   cd notion-editorial-workflow
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Tell your OpenClaw agent via IM:
   > "Please configure the Notion Editorial Workflow."

The agent will seamlessly read `SKILL.md`, initiate a 5-step conversational onboarding process, construct your `config.toml`, generate cron schedule entries, and assist you in customizing the `assets/` templates.

## 🔧 Prerequisites

- **Python 3.11+** (utilizes the built-in `tomllib`)
- A **Notion** Integration API Key (`ntn_...`) and Database ID.

## 📄 License

MIT License. See `LICENSE` for more details.
