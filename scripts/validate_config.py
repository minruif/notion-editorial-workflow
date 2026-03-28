#!/usr/bin/env python3
"""Validate config.toml — check Notion credentials and connectivity."""
import argparse
import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate skill configuration.")
    parser.add_argument("--config", default=str(SKILL_ROOT / "config.toml"))
    parser.add_argument("--dump-json", action="store_true", help="Output config values as JSON (for Agent consumption).")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = SKILL_ROOT / config_path

    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        print("   Copy config.example.toml to config.toml and fill in your values.")
        return 1

    try:
        from src.agent_workflow.config import load_config
        config = load_config(config_path)
    except Exception as e:
        print(json.dumps({"error": str(e)}) if args.dump_json else f"❌ Configuration error: {e}")
        return 1

    if args.dump_json:
        print(json.dumps({
            "notion": {"database_id": config.notion.database_id, "status_property": config.notion.status_property, "title_property": config.notion.title_property},
            "workflow": {"topic_count": config.workflow.topic_count, "generation_lang": config.workflow.generation_lang, "max_review_rounds": config.workflow.max_review_rounds,
                         "topic_status": config.workflow.topic_status, "writing_status": config.workflow.writing_status, "done_status": config.workflow.done_status, "needs_human_status": config.workflow.needs_human_status}
        }, indent=2))
        return 0

    errors = []
    warnings = []

    # Notion checks
    if not config.notion.api_key:
        errors.append("[notion] api_key is empty.")
    elif not (config.notion.api_key.startswith("ntn_") or config.notion.api_key.startswith("secret_")):
        warnings.append("[notion] api_key does not start with 'ntn_' or 'secret_'.")
    if not config.notion.database_id:
        errors.append("[notion] database_id is empty.")
    elif len(config.notion.database_id.replace("-", "")) != 32:
        warnings.append("[notion] database_id length looks unusual (expected 32 hex chars).")

    # Workflow checks
    if config.workflow.topic_count < 1:
        errors.append("[workflow] topic_count must be >= 1.")

    # Connectivity check
    if not errors:
        try:
            from src.agent_workflow.notion import NotionClient
            notion = NotionClient(config.notion)
            titles = notion.query_recent_titles()
            print(f"✅ Notion connectivity OK — found {len(titles)} existing pages.")
        except Exception as e:
            warnings.append(f"Notion API test failed: {e}")

    if errors:
        print("❌ Validation FAILED:")
        for e in errors:
            print(f"   ERROR: {e}")
        for w in warnings:
            print(f"   WARNING: {w}")
        return 1

    if warnings:
        print("⚠️  Validation PASSED with warnings:")
        for w in warnings:
            print(f"   WARNING: {w}")
    else:
        print("✅ Validation PASSED — all checks OK.")

    print(f"\n   Notion DB:   {config.notion.database_id}")
    print(f"   Language:    {config.workflow.generation_lang}")
    print(f"   Topics/run:  {config.workflow.topic_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
