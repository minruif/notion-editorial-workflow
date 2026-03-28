#!/usr/bin/env python3
"""Notion topic tool — push topics or list recent titles.

Usage by Agent:
  # List recent titles (for de-duplication)
  python3 {baseDir}/scripts/push_topic.py --list-recent

  # Push a single topic
  python3 {baseDir}/scripts/push_topic.py --title "Topic Title" --note "Detailed analysis..."

  # Push multiple topics via JSON on stdin
  echo '[{"title":"T1","note":"N1"},{"title":"T2","note":"N2"}]' | python3 {baseDir}/scripts/push_topic.py --json-stdin
"""
import argparse
import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT))

from src.agent_workflow.config import load_config
from src.agent_workflow.notion import NotionClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Notion topic push tool.")
    parser.add_argument("--config", default=str(SKILL_ROOT / "config.toml"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list-recent", action="store_true", help="List recent topic titles as JSON array.")
    group.add_argument("--title", help="Topic title to push.")
    group.add_argument("--json-stdin", action="store_true", help="Read topics from stdin as JSON array.")
    parser.add_argument("--note", default="", help="Topic note/body (used with --title).")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = SKILL_ROOT / config_path

    try:
        config = load_config(config_path)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        return 1

    notion = NotionClient(config.notion)

    if args.list_recent:
        titles = notion.query_recent_titles()
        print(json.dumps(titles, ensure_ascii=False))
        return 0

    if args.json_stdin:
        try:
            topics = json.load(sys.stdin)
        except json.JSONDecodeError as e:
            print(json.dumps({"error": f"Invalid JSON: {e}"}))
            return 1
    else:
        topics = [{"title": args.title, "note": args.note}]

    results = []
    for t in topics:
        title = t.get("title", "Untitled")
        note = t.get("note", "")
        try:
            page_id = notion.create_page(title, config.workflow.topic_status)
            if note:
                notion.append_text_blocks(page_id, note)
            results.append({"title": title, "page_id": page_id, "status": "ok"})
        except Exception as e:
            results.append({"title": title, "status": "error", "error": str(e)})

    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if all(r["status"] == "ok" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
