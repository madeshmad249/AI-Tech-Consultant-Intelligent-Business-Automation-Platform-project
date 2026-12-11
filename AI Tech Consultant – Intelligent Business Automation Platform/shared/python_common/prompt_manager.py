import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parent.parent / "prompts" / "registry.json"


class PromptManager:
    """Versioned system prompt store supporting updates and rollbacks."""

    def __init__(self, registry_path: Optional[Path] = None) -> None:
        self.registry_path = registry_path or DEFAULT_REGISTRY_PATH

    def _load(self) -> dict[str, Any]:
        if not self.registry_path.exists():
            return {"prompts": {}}
        return json.loads(self.registry_path.read_text(encoding="utf-8"))

    def _save(self, data: dict[str, Any]) -> None:
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def get_active_prompt(self, prompt_key: str) -> dict[str, Any]:
        data = self._load()
        entry = data.get("prompts", {}).get(prompt_key)
        if not entry:
            return {"version": "v0.0.0", "model": "claude-sonnet-4-20250514", "system_prompt": ""}
        current_ver = entry["current_version"]
        for ver in entry["versions"]:
            if ver["version"] == current_ver:
                return ver
        return entry["versions"][-1]

    def list_prompts(self) -> dict[str, Any]:
        return self._load().get("prompts", {})

    def add_version(
        self,
        prompt_key: str,
        version: str,
        system_prompt: str,
        model: str,
        notes: str,
        author: str = "admin",
    ) -> dict[str, Any]:
        data = self._load()
        prompts = data.setdefault("prompts", {})
        entry = prompts.setdefault(prompt_key, {"current_version": version, "versions": []})
        new_ver = {
            "version": version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "author": author,
            "notes": notes,
            "system_prompt": system_prompt,
        }
        entry["versions"].append(new_ver)
        entry["current_version"] = version
        self._save(data)
        return new_ver

    def rollback(self, prompt_key: str, target_version: str) -> dict[str, Any]:
        data = self._load()
        entry = data.get("prompts", {}).get(prompt_key)
        if not entry:
            raise KeyError(f"Unknown prompt key: {prompt_key}")
        matching = [v for v in entry["versions"] if v["version"] == target_version]
        if not matching:
            raise ValueError(f"Version {target_version} not found for {prompt_key}")
        entry["current_version"] = target_version
        self._save(data)
        return matching[0]
