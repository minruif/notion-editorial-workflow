#!/usr/bin/env python3
"""Notion draft tool — list writing pages, write draft content, update status.

Usage by Agent:
  # List pages in 'writing' status
  python3 {baseDir}/scripts/draft_article.py --list-writing

  # Write draft content to a page (content from stdin)
  echo "Article content..." | python3 {baseDir}/scripts/draft_article.py --write-draft PAGE_ID

  # Update page status
  python3 {baseDir}/scripts/draft_article.py --update-status PAGE_ID done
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
    parser = argparse.ArgumentParser(description="Notion draft article tool.")
    parser.add_argument("--config", default=str(SKILL_ROOT / "config.toml"))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list-writing", action="store_true", help="List pages in 'writing' status.")
    group.add_argument("--write-draft", metavar="PAGE_ID", help="Write draft content (from stdin) to page.")
    group.add_argument("--update-status", nargs=2, metavar=("PAGE_ID", "STATUS"), help="Update page status.")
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

    if args.list_writing:
        pages = notion.query_pages_by_status(config.workflow.writing_status)
        result = [{"page_id": p.page_id, "title": p.title} for p in pages]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.write_draft:
        content = sys.stdin.read().strip()
        if not content:
            print(json.dumps({"error": "No content provided on stdin."}))
            return 1
        try:
            notion.append_text_blocks(args.write_draft, content)
            print(json.dumps({"page_id": args.write_draft, "status": "ok", "chars_written": len(content)}))
            return 0
        except Exception as e:
            print(json.dumps({"page_id": args.write_draft, "status": "error", "error": str(e)}))
            return 1

    if args.update_status:
        page_id, status = args.update_status
        try:
            notion.update_status(page_id, status)
            print(json.dumps({"page_id": page_id, "new_status": status, "status": "ok"}))
            return 0
        except Exception as e:
            print(json.dumps({"page_id": page_id, "status": "error", "error": str(e)}))
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
