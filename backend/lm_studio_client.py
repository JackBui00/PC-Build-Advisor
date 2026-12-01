"""Talks to the local LM Studio server."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "http://127.0.0.1:1234"
DEFAULT_MODEL = "qwen/qwen3.5-9b"
SYSTEM_PROMPT = (
    "You are an assistant explaining a PC build compatibility check. "
    "The supplied Prolog verdict and check results are authoritative. "
    "Never change or contradict them, and do not claim a part is compatible "
    "unless the supplied results say so. Use only the supplied build context "
    "for claims about the selected parts. If a specification or answer is not "
    "in that context, say it is not available there. You may explain general "
    "PC concepts, but clearly distinguish general information from checked facts."
)


class LMStudioError(RuntimeError):
    """The chat request failed or came back without a usable answer."""


class LMStudioClient:
    """Sends the checked build and conversation to LM Studio."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        timeout: float = 60,
    ) -> None:
        """Use the supplied settings, then env vars, then the defaults."""
        self.base_url = (base_url or os.getenv("LM_STUDIO_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        # Strip /v1 if it was copied in with the server address.
        if self.base_url.endswith("/v1"):
            self.base_url = self.base_url[:-3]
        self.model = model or os.getenv("LM_STUDIO_MODEL") or DEFAULT_MODEL
        self.api_key = api_key if api_key is not None else os.getenv("LM_STUDIO_API_KEY")
        self.timeout = timeout

    def reply(self, build_context: dict[str, Any], history: list[dict[str, str]]) -> str:
        """Ask about this build using the conversation so far."""
        system_prompt = (
            f"{SYSTEM_PROMPT}\n\nLatest Prolog-checked build context (JSON):\n"
            f"{json.dumps(build_context, ensure_ascii=False)}"
        )
        conversation = "\n\n".join(
            f"{'User' if message['role'] == 'user' else 'Assistant'}:\n{message['content']}"
            for message in history
        )
        body = json.dumps(
            {
                "model": self.model,
                "system_prompt": system_prompt,
                "input": conversation,
                "temperature": 0.2,
                "max_output_tokens": 500,
                "reasoning": "off",
                "stream": False,
                "store": False,
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = Request(
            f"{self.base_url}/api/v1/chat",
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code == 401:
                raise LMStudioError(
                    "LM Studio requires an API token. Set LM_STUDIO_API_KEY and "
                    "restart Streamlit, or disable API authentication in LM Studio."
                ) from exc
            raise LMStudioError(
                f"LM Studio returned HTTP {exc.code}: {detail[:500]}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise LMStudioError(
                "Could not reach LM Studio. Make sure its local server is running "
                f"at {self.base_url} and the model is loaded. ({exc})"
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LMStudioError("LM Studio returned an invalid JSON response.") from exc

        outputs = payload.get("output") if isinstance(payload, dict) else None
        if isinstance(outputs, list):
            messages = [
                item["content"]
                for item in outputs
                if isinstance(item, dict)
                and item.get("type") == "message"
                and isinstance(item.get("content"), str)
                and item["content"].strip()
            ]
            if messages:
                return "\n\n".join(messages).strip()
        raise LMStudioError("LM Studio returned no text message.")

    def list_models(self) -> list[str]:
        """See which model IDs the server reports."""
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = Request(f"{self.base_url}/v1/models", headers=headers, method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code == 401:
                raise LMStudioError(
                    "LM Studio requires an API token. Enter the token in the AI chat "
                    "connection settings."
                ) from exc
            raise LMStudioError(
                f"LM Studio returned HTTP {exc.code}: {detail[:500]}"
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise LMStudioError(
                "Could not reach LM Studio. Check the local server address and make "
                f"sure the server is running. ({exc})"
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LMStudioError("LM Studio returned an invalid JSON response.") from exc

        models = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            raise LMStudioError("LM Studio response did not contain a model list.")
        return [str(model["id"]) for model in models if isinstance(model, dict) and model.get("id")]
