from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from .config import NotionConfig


@dataclass(frozen=True)
class PageSummary:
    page_id: str
    title: str
    properties: dict[str, Any]


class NotionClient:
    def __init__(self, config: NotionConfig) -> None:
        self.config = config
        self.base_url = "https://api.notion.com/v1"
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {config.api_key}",
                "Notion-Version": "2022-06-28",
                "Content-Type": "application/json",
            }
        )

    def query_pages_by_status(self, status_value: str) -> list[PageSummary]:
        response = self.session.post(
            f"{self.base_url}/databases/{self.config.database_id}/query",
            json={
                "page_size": 100,
                "filter": {
                    "property": self.config.status_property,
                    "select": {"equals": status_value},
                },
            },
            timeout=30,
        )
        response.raise_for_status()
        items = response.json().get("results", [])
        return [self._to_page_summary(item) for item in items]

    def get_page(self, page_id: str) -> dict[str, Any]:
        response = self.session.get(f"{self.base_url}/pages/{page_id}", timeout=30)
        response.raise_for_status()
        return response.json()

    def query_recent_titles(self) -> list[str]:
        response = self.session.post(
            f"{self.base_url}/databases/{self.config.database_id}/query",
            json={"page_size": 100},
            timeout=30,
        )
        response.raise_for_status()
        items = response.json().get("results", [])
        return [self._to_page_summary(item).title for item in items]

    def create_page(self, title: str, status_value: str) -> str:
        payload = {
            "parent": {"database_id": self.config.database_id},
            "properties": {
                self.config.title_property: {"title": [{"text": {"content": title}}]},
                self.config.status_property: {"select": {"name": status_value}},
            }
        }
        
        response = self.session.post(
            f"{self.base_url}/pages",
            json=payload,
            timeout=30,
        )
        if response.status_code != 200:
            import logging
            logger = logging.getLogger("agent_workflow.notion")
            logger.error("Notion page creation failed: %s", response.text)
        response.raise_for_status()
        return response.json()["id"]

    def update_status(self, page_id: str, status_value: str) -> None:
        response = self.session.patch(
            f"{self.base_url}/pages/{page_id}",
            json={
                "properties": {
                    self.config.status_property: {
                        "select": {"name": status_value},
                    }
                }
            },
            timeout=30,
        )
        response.raise_for_status()

    def append_text_blocks(self, page_id: str, text: str, chunk_size: int = 1800) -> None:
        for chunk in _chunk_text(text, chunk_size):
            response = self.session.patch(
                f"{self.base_url}/blocks/{page_id}/children",
                json={
                    "children": [
                        {
                            "object": "block",
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": [
                                    {
                                        "type": "text",
                                        "text": {"content": chunk},
                                    }
                                ]
                            },
                        }
                    ]
                },
                timeout=30,
            )
            response.raise_for_status()

    def read_rich_text(self, properties: dict[str, Any], field_name: str) -> str:
        rich_text = properties.get(field_name, {}).get("rich_text", [])
        return " ".join(item.get("plain_text", "") for item in rich_text).strip()

    def read_select(self, properties: dict[str, Any], field_name: str) -> str | None:
        select = properties.get(field_name, {}).get("select")
        return select.get("name") if select else None

    def read_multi_select(self, properties: dict[str, Any], field_name: str) -> list[str]:
        items = properties.get(field_name, {}).get("multi_select", [])
        return [item.get("name", "") for item in items if item.get("name")]

    def _to_page_summary(self, item: dict[str, Any]) -> PageSummary:
        properties = item.get("properties", {})
        title_property = properties.get(self.config.title_property, {})
        title_items = title_property.get("title", [])
        title = "".join(piece.get("plain_text", "") for piece in title_items).strip() or "Untitled"
        return PageSummary(page_id=item["id"], title=title, properties=properties)


def _chunk_text(text: str, chunk_size: int) -> list[str]:
    clean = text.strip()
    if not clean:
        return []
    return [clean[index : index + chunk_size] for index in range(0, len(clean), chunk_size)]
