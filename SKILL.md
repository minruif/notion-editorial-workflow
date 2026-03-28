---
name: notion-editorial-workflow
description: >
  Automated editorial pipeline for Notion. Generates topics, drafts articles, and
  runs multi-round self-review. Trigger on "generate topics", "check notion status",
  "run editorial workflow", or when asked to configure the Notion Editorial Workflow.
---

# Notion Editorial Workflow

Automate topic discovery, article drafting, and "de-AI" review — all orchestrated by the Agent, with deterministic Python scripts handling Notion API operations.

## Notion I/O Scripts

All scripts output JSON. Use `{baseDir}` for paths.

### Topic Tool

```bash
# List recent titles (for de-duplication)
python3 {baseDir}/scripts/push_topic.py --list-recent

# Push a single topic
python3 {baseDir}/scripts/push_topic.py --title "Title" --note "Detailed note..."

# Push multiple topics via JSON on stdin
echo '[{"title":"T1","note":"N1"},{"title":"T2","note":"N2"}]' \
  | python3 {baseDir}/scripts/push_topic.py --json-stdin
```

### Draft Tool

```bash
# List pages in 'writing' status
python3 {baseDir}/scripts/draft_article.py --list-writing

# Write content to a page (content from stdin)
echo "Article content..." \
  | python3 {baseDir}/scripts/draft_article.py --write-draft <PAGE_ID>

# Update page status
python3 {baseDir}/scripts/draft_article.py --update-status <PAGE_ID> done
```

### Validate Config

```bash
# Human-readable validation with connectivity test
python3 {baseDir}/scripts/validate_config.py

# Machine-readable config dump (JSON, for Agent use)
python3 {baseDir}/scripts/validate_config.py --dump-json
```

---

## Workflow: Topic Generation

When the user asks to **generate topics** or **push new topics**, follow these steps:

1. **Read config** — run `validate_config.py --dump-json` to get `topic_count`, `generation_lang`, and other workflow settings.
2. **Get recent titles** — run `push_topic.py --list-recent` to retrieve existing titles for de-duplication.
3. **Read guidelines** — load `{baseDir}/assets/default-topic-requirements.md` (topic framework) and `{baseDir}/assets/default-style-guide.md` (writing style, citation preferences).
4. **Generate topics** — using your own reasoning, create `topic_count` original topics in `generation_lang`. Each topic should include a title and a detailed analysis note. Ensure zero overlap with the recent titles from step 2.
5. **Push to Notion** — pipe the topics as JSON into `push_topic.py --json-stdin`, or call `--title/--note` for each.
6. **Notify the user** — Always end with a clear, structured summary of what was pushed (titles + count). Example format:
     > 📚 **[Topic Push Complete]** — Generated 3 new topics:
     > 1. Topic Title A
     > 2. Topic Title B
     > 3. Topic Title C
     >
     > All written to Notion with status `topic`. Change any to `writing` when you're ready for me to draft.

     When triggered by cron, the `delivery` mechanism will automatically forward this summary to the user's IM channel (Feishu / Telegram / Discord / etc.).

## Workflow: Article Drafting & Review

When the user asks to **draft articles** or **run the writer**, or on a scheduled cron trigger:

1. **Read config** — run `validate_config.py --dump-json` to get `max_review_rounds` and status field names.
2. **List pending pages** — run `draft_article.py --list-writing` to find pages with `writing` status. If none, report "no pending topics" and stop.
3. **For each page**:
   a. **Draft an outline** based on the page title and `{baseDir}/assets/default-style-guide.md`.
   b. **Write the full article** following the style guide.
   c. **Self-review loop** (up to `max_review_rounds`, default 5):
      - Review the article for: clarity, style fit, human tone (de-AI), compliance risk, factual confidence.
      - If the article passes all checks → mark as **PASS**.
      - If not → revise and re-review.
   d. **Write content to Notion** — pipe the final article + review summary into `draft_article.py --write-draft <PAGE_ID>`.
   e. **Update status**:
      - If review passed: `draft_article.py --update-status <PAGE_ID> done`
      - If max rounds exceeded: `draft_article.py --update-status <PAGE_ID> needs_human`
3. **Notify the user** — Always end with a clear, structured summary for each page processed. Example format:
     > ✍️ **[Drafting Complete]** — Processed 2 pages:
     > - "Topic Title A" → ✅ Passed review (round 3/5) → status: `done`
     > - "Topic Title B" → ⚠️ Max rounds exceeded → status: `needs_human`
     >
     > Pages marked `needs_human` require your manual review in Notion.

     When triggered by cron, the `delivery` mechanism will automatically forward this summary to the user's IM channel.

---

## Configuration & Onboarding

If the user asks to configure or use this skill for the first time, please act as an onboarding setup assistant. Use the user's current language for interaction.

**Core Rules**: Ask only one question at a time, appending a progress indicator like `(1/5)`. **Strictly follow all 5 steps in order without skipping.**

1. **(1/5) Introduction**: Welcome the user and briefly explain what the skill does (Automated topic discovery, article drafting, and multi-round AI review). Ask if they are ready to proceed with the setup.

2. **(2/5) Notion Structure Guide**: Inform the user that their Notion Database needs a `Title` column and a `Status` select property. The Status must contain 5 values: `topic`, `writing`, `review`, `done`, `needs_human`. Confirm they are ready.

3. **(3/5) Notion Credentials**: Ask the user to provide:
   - **Notion API Key**: Starts with `ntn_` or `secret_`, created at [Notion My Integrations](https://www.notion.so/my-integrations). Remind the user to connect the Integration to their Database.
   - **Database ID**: The 32-character hex string in the browser URL after the workspace name and before `?v=`.

4. **(4/5) Preferences (Language, Quantity, Templates)**:
   - Ask for the desired output language (e.g., English, Chinese, Japanese).
   - Ask how many topics they want generated per run (default is 3, but this is fully customizable).
   - Inform the user that it reads `{baseDir}/assets/default-topic-requirements.md` and `{baseDir}/assets/default-style-guide.md` by default. Proactively ask if they have specific topic directions, writing styles, or citation requirements, and assist them in modifying the templates.

5. **(5/5) Write Configuration & Scheduling** ⚠️ Do not skip:
   - **A) Write to config.toml**:
     ```toml
     [notion]
     api_key = "<User's Notion API Key>"
     database_id = "<User's Database ID>"
     status_property = "Status"
     title_property = "Title"

     [workflow]
     topic_count = 3
     generation_lang = "<User's chosen language code>"
     max_review_rounds = 5
     ```
   - **B) Run Validation**: Execute `python3 {baseDir}/scripts/validate_config.py` to ensure the configuration is correct.
   - **C) Optional Cron Scheduling**: Ask the user if they want to enable scheduled automation. Make it explicitly clear that both the **frequency of topic generation** and the **frequency of draft polling** are fully customizable (e.g., topics every Friday or every month; drafting every 6 hours or once a day). If they agree, output these customized commands for them to execute:
     ```bash
     # Topic Generation (Customizable frequency, example: Every Friday at 6 PM)
     openclaw cron add \
       --name "Editorial topic push" \
       --cron "0 18 * * 5" \
       --tz "America/New_York" \
       --session isolated \
       --message "Run the Notion Editorial Workflow topic generation: read {baseDir}/SKILL.md and follow the 'Workflow: Topic Generation' steps." \
       --announce

     # Article Drafting Auto-Polling (Customizable frequency, example: Every 6 hours)
     openclaw cron add \
       --name "Editorial draft polling" \
       --cron "0 */6 * * *" \
       --tz "America/New_York" \
       --session isolated \
       --message "Run the Notion Editorial Workflow article drafting: read {baseDir}/SKILL.md and follow the 'Workflow: Article Drafting & Review' steps." \
       --announce
     ```
   - **D) Explain Workflow Logic**:
     > "Configuration complete! This skill will operate according to your settings:
     > 1. **Auto-Push Topics**: According to your scheduled frequency, I will generate [custom quantity] new topics (automatically deduplicated), write to Notion, and mark as `topic`.
     > 2. **Auto-Drafting & Review**: Thanks to the auto-drafting cron schedule, you don't need to manually ask me to start writing! I will automatically poll the Notion DB based on your chosen frequency. Whenever I wake up and find topics moved to the `writing` status, I will autonomously draft the article and conduct up to 5 rounds of self-review.
     > 3. **Status Flow**: If it passes review, it's marked as `done`; if it exceeds max rounds, it's marked as `needs_human` awaiting your takeover."

---

## Notes for the Agent

- Use `{baseDir}` for all skill-relative paths. Do not hardcode workspace paths.
- Scripts use `SKILL_ROOT = Path(__file__).resolve().parent.parent` internally — they work regardless of shell CWD.
- All secrets are in `{baseDir}/config.toml` (git-ignored). Do not prompt for secrets after onboarding.
- Topic framework: `{baseDir}/assets/default-topic-requirements.md`. Writing style: `{baseDir}/assets/default-style-guide.md`.
- No separate LLM configuration needed — you (the Agent) handle all reasoning with your own model.
- No separate notification setup needed — OpenClaw cron `delivery` forwards your replies to the user's IM channel.
