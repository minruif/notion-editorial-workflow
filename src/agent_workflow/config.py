"""Minimal configuration for notion-editorial-workflow.

Only Notion credentials and workflow preferences.
LLM reasoning is handled by the Agent itself.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class NotionConfig:
    api_key: str
    database_id: str
    status_property: str
    title_property: str


@dataclass(frozen=True)
class WorkflowConfig:
    topic_count: int
    generation_lang: str
    max_review_rounds: int
    topic_status: str
    writing_status: str
    review_status: str
    done_status: str
    needs_human_status: str


@dataclass(frozen=True)
class AppConfig:
    notion: NotionConfig
    workflow: WorkflowConfig


def load_config(config_path: str | Path) -> AppConfig:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("rb") as handle:
        raw = tomllib.load(handle)

    notion = NotionConfig(
        api_key=_required(raw, "notion", "api_key"),
        database_id=_required(raw, "notion", "database_id"),
        status_property=_optional(raw, "notion", "status_property", "Status"),
        title_property=_optional(raw, "notion", "title_property", "Title"),
    )
    workflow = WorkflowConfig(
        topic_count=int(_optional(raw, "workflow", "topic_count", "3")),
        generation_lang=_optional(raw, "workflow", "generation_lang", "en"),
        max_review_rounds=int(_optional(raw, "workflow", "max_review_rounds", "5")),
        topic_status=_optional(raw, "workflow", "topic_status", "topic"),
        writing_status=_optional(raw, "workflow", "writing_status", "writing"),
        review_status=_optional(raw, "workflow", "review_status", "review"),
        done_status=_optional(raw, "workflow", "done_status", "done"),
        needs_human_status=_optional(raw, "workflow", "needs_human_status", "needs_human"),
    )
    return AppConfig(notion=notion, workflow=workflow)


def _required(raw: dict, section: str, key: str) -> str:
    try:
        value = raw[section][key]
    except KeyError as exc:
        raise ValueError(f"Missing config value: [{section}] {key}") from exc
    if value in (None, ""):
        raise ValueError(f"Empty config value: [{section}] {key}")
    return str(value)


def _optional(raw: dict, section: str, key: str, default: str) -> str:
    return str(raw.get(section, {}).get(key, default))
