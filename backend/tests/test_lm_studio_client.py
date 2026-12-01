"""Tests for the LM Studio chat adapter without requiring a running server."""

import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import URLError

from backend.lm_studio_client import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    LMStudioClient,
    LMStudioError,
)


class LMStudioClientTests(unittest.TestCase):
    """Cover request construction and common local-server responses."""

    def response(self, content):
        """Create a small fake LM Studio REST chat response."""
        return BytesIO(json.dumps({"output": [{"type": "message", "content": content}]}).encode())

    @patch("backend.lm_studio_client.urlopen")
    def test_sends_latest_build_context_to_configured_model(self, mock_urlopen):
        mock_urlopen.return_value = self.response("The memory type does not match.")
        client = LMStudioClient()
        context = {"verdict": "incompatible", "checks": [{"name": "memory_board"}]}
        history = [{"role": "user", "content": "Why did it fail?"}]

        answer = client.reply(context, history)

        self.assertEqual(answer, "The memory type does not match.")
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, f"{DEFAULT_BASE_URL}/api/v1/chat")
        body = json.loads(request.data)
        self.assertEqual(body["model"], DEFAULT_MODEL)
        self.assertEqual(body["reasoning"], "off")
        self.assertEqual(body["input"], "User:\nWhy did it fail?")
        self.assertIn('"verdict": "incompatible"', body["system_prompt"])
        self.assertIsNone(request.get_header("Authorization"))

    @patch("backend.lm_studio_client.urlopen")
    def test_uses_environment_overrides_and_optional_auth_token(self, mock_urlopen):
        mock_urlopen.return_value = self.response("Answer")
        with patch.dict(
            "os.environ",
            {
                "LM_STUDIO_BASE_URL": "http://localhost:4321/v1/",
                "LM_STUDIO_MODEL": "local-qwen-id",
                "LM_STUDIO_API_KEY": "local-token",
            },
            clear=True,
        ):
            client = LMStudioClient()
            client.reply({"verdict": "compatible"}, [{"role": "user", "content": "Explain"}])

        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:4321/api/v1/chat")
        self.assertEqual(request.get_header("Authorization"), "Bearer local-token")
        self.assertEqual(json.loads(request.data)["model"], "local-qwen-id")

    @patch("backend.lm_studio_client.urlopen")
    def test_lists_models_for_connection_check(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(
            json.dumps({"data": [{"id": "qwen/qwen3.5-9b"}]}).encode()
        )
        models = LMStudioClient().list_models()

        self.assertEqual(models, ["qwen/qwen3.5-9b"])
        self.assertEqual(
            mock_urlopen.call_args.args[0].full_url,
            f"{DEFAULT_BASE_URL}/v1/models",
        )

    @patch("backend.lm_studio_client.urlopen", side_effect=URLError("connection refused"))
    def test_reports_server_unavailable(self, _mock_urlopen):
        client = LMStudioClient()

        with self.assertRaisesRegex(LMStudioError, "Could not reach LM Studio"):
            client.reply({"verdict": "compatible"}, [{"role": "user", "content": "Hi"}])

    @patch("backend.lm_studio_client.urlopen", side_effect=TimeoutError("request timed out"))
    def test_reports_server_timeout(self, _mock_urlopen):
        client = LMStudioClient()

        with self.assertRaisesRegex(LMStudioError, "Could not reach LM Studio"):
            client.reply({"verdict": "compatible"}, [{"role": "user", "content": "Hi"}])

    @patch("backend.lm_studio_client.urlopen")
    def test_rejects_response_without_chat_content(self, mock_urlopen):
        mock_urlopen.return_value = BytesIO(b'{"output": []}')
        client = LMStudioClient()

        with self.assertRaisesRegex(LMStudioError, "returned no text message"):
            client.reply({"verdict": "compatible"}, [{"role": "user", "content": "Hi"}])


if __name__ == "__main__":
    unittest.main()
