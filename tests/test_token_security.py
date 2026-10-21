import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FAKE_TOKEN = str(123456789) + ":" + ("x" * 35)


def load_app(token):
    env = dict(os.environ)
    env.pop("BOT_TOKEN", None)
    if token is not None:
        env["BOT_TOKEN"] = token
    spec = importlib.util.spec_from_file_location("groupinfo_security_test_app", ROOT / "groupInfo.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with mock.patch.dict(os.environ, env, clear=True):
        spec.loader.exec_module(module)
    return module


class TokenSecurityTests(unittest.TestCase):
    def test_missing_or_blank_token_fails_closed(self):
        for token in (None, "", "  ", "\t\n"):
            with self.subTest(token=repr(token)):
                with self.assertRaisesRegex(RuntimeError, "BOT_TOKEN must be set"):
                    load_app(token)

    def test_configured_token_is_used(self):
        app = load_app(FAKE_TOKEN)
        self.assertEqual(app.BOT_TOKEN, FAKE_TOKEN)
        self.assertEqual(app.BOT_API_URL, "https://api.telegram.org/bot" + FAKE_TOKEN)

    def test_http_failure_does_not_log_credential(self):
        app = load_app(FAKE_TOKEN)
        response = mock.Mock()
        response.raise_for_status.side_effect = app.requests.HTTPError(
            "401 Client Error for url: " + app.BOT_API_URL + "/sendMessage"
        )
        with mock.patch.object(app.requests, "post", return_value=response):
            with self.assertLogs(app.logger, level="ERROR") as logs:
                self.assertFalse(app.send_message(42, "test"))
        self.assertNotIn(FAKE_TOKEN, "\n".join(logs.output))
        self.assertIn("HTTPError", "\n".join(logs.output))

    def test_connection_failure_does_not_log_credential(self):
        app = load_app(FAKE_TOKEN)
        error = app.requests.ConnectionError("Connection failed: " + app.BOT_API_URL)
        with mock.patch.object(app.requests, "post", side_effect=error):
            with self.assertLogs(app.logger, level="ERROR") as logs:
                self.assertFalse(app.send_message(42, "test"))
        self.assertNotIn(FAKE_TOKEN, "\n".join(logs.output))

    def test_existing_bot_commands_and_health_remain_usable(self):
        app = load_app(FAKE_TOKEN)
        client = app.app.test_client()
        self.assertEqual(client.get("/health").get_json(), {"status": "ok"})
        for command in ("/start", "/groupid"):
            with self.subTest(command=command):
                with mock.patch.object(app.requests, "post") as post:
                    result = client.post("/webhook", json={
                        "message": {"chat": {"id": 42, "title": "Test"}, "text": command}
                    })
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.get_json(), {"ok": True})
                post.assert_called_once()
                self.assertEqual(post.call_args.args[0], app.BOT_API_URL + "/sendMessage")
                self.assertEqual(post.call_args.kwargs["json"]["chat_id"], 42)
                self.assertEqual(post.call_args.kwargs["json"]["parse_mode"], "HTML")
                self.assertEqual(post.call_args.kwargs["timeout"], 10)

    def test_join_event_still_sends_group_id(self):
        app = load_app(FAKE_TOKEN)
        with mock.patch.object(app.requests, "post") as post:
            result = app.app.test_client().post("/webhook", json={
                "my_chat_member": {"chat": {"id": 42, "title": "Test"},
                                   "new_chat_member": {"status": "member"}}
            })
        self.assertEqual(result.status_code, 200)
        self.assertIn("<code>42</code>", post.call_args.kwargs["json"]["text"])

    def test_no_token_literals_in_repository_files(self):
        pattern = re.compile(r"[0-9]{6,12}:[A-Za-z0-9_-]{30,}")
        files = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        ).decode().split("\0")
        for relative in filter(None, files):
            path = ROOT / relative
            if path.is_file():
                self.assertIsNone(pattern.search(path.read_text()), relative)

    def test_private_env_files_are_ignored(self):
        for relative in (".env", ".env.production", ".env.local"):
            result = subprocess.run(["git", "check-ignore", relative], cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 0, relative)
        result = subprocess.run(["git", "check-ignore", ".env.example"], cwd=ROOT, capture_output=True)
        self.assertEqual(result.returncode, 1)
        dockerignore = (ROOT / ".dockerignore").read_text().splitlines()
        for rule in (".git", ".env", ".env.*", "!.env.example"):
            self.assertIn(rule, dockerignore)


if __name__ == "__main__":
    unittest.main()
