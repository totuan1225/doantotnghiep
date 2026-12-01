"""Unit tests for OpenAI-compatible llm_client, Settings API, and coaching integration."""
from __future__ import annotations

import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from fastapi import FastAPI
from app import db, llm_client
from app.api import settings as settings_api
from app.rallyanalysis import coaching


def _init_test_db():
    # Close SQLite handle immediately after schema setup (sqlite3 `with con` does not close on Windows).
    with db.connect() as con:
        con.executescript(db.SCHEMA)
    con.close()


class LLMClientTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._orig_db_path = db.DB_PATH
        db.DB_PATH = Path(self._tmp.name) / "test_llm.db"
        with mock.patch("app.llm_client.db.init_db", side_effect=_init_test_db):
            _init_test_db()
        self._init_patch = mock.patch("app.llm_client.db.init_db", side_effect=_init_test_db)
        self._init_patch.start()

    def tearDown(self):
        self._init_patch.stop()
        db.DB_PATH = self._orig_db_path
        self._tmp.cleanup()

    def test_normalize_base_url(self):
        self.assertEqual(
            llm_client.normalize_base_url("https://api.pgsgrove.com/v1/"),
            "https://api.pgsgrove.com/v1",
        )
        self.assertEqual(
            llm_client.normalize_base_url("https://api.pgsgrove.com/v1/chat/completions"),
            "https://api.pgsgrove.com/v1",
        )
        self.assertEqual(
            llm_client.normalize_base_url("http://localhost:11434/v1/models"),
            "http://localhost:11434/v1",
        )
        with self.assertRaises(ValueError):
            llm_client.normalize_base_url("ftp://bad-scheme.example/v1")

    def test_mask_api_key(self):
        self.assertEqual(llm_client.mask_api_key(""), "")
        self.assertEqual(llm_client.mask_api_key("short"), "•••••")
        self.assertEqual(llm_client.mask_api_key("pgsk_1234567890abcd"), "pgsk_••••abcd")

    def test_extract_json_payload_handles_think_and_fences(self):
        raw = '<think>analyzing movement</think>\n```json\n{"tips": [{"contact_id": "c1", "tip": "Tot", "tone": "praise"}], "general_feedback": []}\n```'
        parsed = llm_client.extract_json_payload(raw)
        self.assertIsInstance(parsed, dict)
        self.assertEqual(parsed["tips"][0]["contact_id"], "c1")

    def test_settings_persistence_masks_secret_and_keeps_key_on_blank_update(self):
        saved = llm_client.save_llm_settings({
            "provider": "openai",
            "base_url": "https://api.pgsgrove.com/v1/",
            "api_key": "pgsk_secret_998877",
            "model": "deepseek-v4.1-flash",
            "language": "vi",
        })
        self.assertTrue(saved["has_api_key"])
        self.assertEqual(saved["api_key_masked"], "pgsk_••••8877")
        self.assertEqual(saved["api_key_source"], "db")
        self.assertNotIn("pgsk_secret_998877", str(saved))

        # Blank api_key preserves saved DB key while switching model
        updated = llm_client.save_llm_settings({
            "base_url": "https://api.pgsgrove.com/v1",
            "api_key": "",
            "model": "mimo-v2.6-flash",
        })
        self.assertEqual(updated["model"], "mimo-v2.6-flash")
        self.assertTrue(updated["has_api_key"])
        self.assertEqual(updated["api_key_masked"], "pgsk_••••8877")

        cleared = llm_client.clear_saved_api_key()
        self.assertEqual(cleared["api_key_source"], "env" if os.getenv("OPENAI_API_KEY") else "none")

    def test_chat_completions_json_retries_without_vision_and_response_format(self):
        calls = []

        class FakeBadRequest(Exception):
            def __init__(self, status_code, message):
                super().__init__(message)
                self.status_code = status_code

        class FakeCompletions:
            def create(self, **kwargs):
                calls.append(kwargs)
                if len(calls) == 1:
                    raise FakeBadRequest(400, "image_url vision is not supported on this model")
                if len(calls) == 2:
                    raise FakeBadRequest(400, "response_format json_object unsupported")
                return types.SimpleNamespace(
                    model="deepseek-v4.1-flash",
                    choices=[types.SimpleNamespace(
                        message=types.SimpleNamespace(
                            content='<think>ok</think>{"tips":[{"contact_id":"c1","tip":"Khuỵu gối thấp hơn khi đỡ bóng.","tone":"improve"}],"general_feedback":[]}'
                        )
                    )],
                )

        fake_client = types.SimpleNamespace(
            chat=types.SimpleNamespace(completions=FakeCompletions())
        )
        with mock.patch("app.llm_client.create_openai_client", return_value=fake_client), \
             mock.patch("openai.BadRequestError", FakeBadRequest), \
             mock.patch("openai.APIStatusError", FakeBadRequest):
            parsed, meta = llm_client.chat_completions_json(
                system="sys",
                user_content=[
                    {"type": "text", "text": '{"shots":[{"contact_id":"c1"}]}'},
                    {"type": "text", "text": "contact_id c1 — contact frame:"},
                    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,AAAA"}},
                ],
                model="deepseek-v4.1-flash",
                api_key="pgsk_test",
                base_url="https://api.pgsgrove.com/v1",
            )
        self.assertEqual(len(calls), 3)
        self.assertIsInstance(calls[1]["messages"][1]["content"], str)
        self.assertNotIn("response_format", calls[2])
        self.assertFalse(meta["used_vision"])
        self.assertEqual(parsed["tips"][0]["tone"], "improve")

    def test_coaching_generate_llm_tips_uses_openai_and_preserves_vietnamese(self):
        llm_client.save_llm_settings({
            "provider": "openai",
            "base_url": "https://api.pgsgrove.com/v1",
            "api_key": "pgsk_test_001122",
            "model": "deepseek-v4.1-flash",
            "language": "vi",
        })
        captured = {}

        def fake_chat_completions_json(**kwargs):
            captured.update(kwargs)
            return ({
                "tips": [{"contact_id": "c1", "tip": "Tiếp tục giữ nhịp bước tách chân ổn định.", "tone": "praise"}],
                "general_feedback": [{"player_label": "Player 1", "praise": "Bám lưới chủ động.", "improve": "Mở vợt sớm hơn ở các pha bóng nhanh."}],
            }, {"provider": "openai", "model": kwargs["model"], "latency_ms": 120, "used_vision": False})

        with mock.patch("app.llm_client.chat_completions_json", side_effect=fake_chat_completions_json):
            tips, general = coaching.generate_llm_tips(
                [{"contact_id": "c1", "player_label": "Player 1"}],
                model="glm-5.3-flash",
            )
        self.assertEqual(captured["model"], "glm-5.3-flash")
        self.assertIn("Vietnamese", captured["system"])
        self.assertIn("c1", tips)
        self.assertEqual(tips["c1"]["tone"], "praise")
        self.assertEqual(len(general), 1)

    def test_settings_http_endpoints(self):
        from fastapi.testclient import TestClient

        test_app = FastAPI()
        test_app.include_router(settings_api.router, prefix="/api")

        with TestClient(test_app) as client:
            r_put = client.put("/api/llm/settings", json={
                "provider": "openai",
                "base_url": "https://api.pgsgrove.com/v1/",
                "api_key": "pgsk_route_9876",
                "model": "deepseek-v4.1-flash-1017",
                "language": "vi",
            })
            self.assertEqual(r_put.status_code, 200)
            body = r_put.json()
            self.assertEqual(body["base_url"], "https://api.pgsgrove.com/v1")
            self.assertEqual(body["model"], "deepseek-v4.1-flash-1017")
            self.assertEqual(body["api_key_masked"], "pgsk_••••9876")
            self.assertNotIn("pgsk_route_9876", r_put.text)

            r_get = client.get("/api/llm/settings")
            self.assertEqual(r_get.status_code, 200)
            self.assertTrue(r_get.json()["has_api_key"])

            with mock.patch("app.llm_client.test_llm_connection", return_value={
                "ok": True,
                "provider": "openai",
                "model": "deepseek-v4.1-flash-1017",
                "base_url": "https://api.pgsgrove.com/v1",
                "latency_ms": 88,
                "reply_preview": "OK",
            }):
                r_test = client.post("/api/llm/settings/test", json={})
                self.assertEqual(r_test.status_code, 200)
                self.assertEqual(r_test.json()["latency_ms"], 88)

            r_del = client.delete("/api/llm/settings/key")
            self.assertEqual(r_del.status_code, 200)

            r_prof_get = client.get("/api/profile")
            self.assertEqual(r_prof_get.status_code, 200)
            self.assertEqual(r_prof_get.json()["dominant_hand"], "right")

            r_prof_put = client.put("/api/profile", json={
                "display_name": "Tuấn Nguyễn",
                "club": "Preus Pickleball",
                "dominant_hand": "left",
                "skill_level": "DUPR 4.0",
                "preferred_mode": "singles",
                "bio": "Luyện third shot drop.",
            })
            self.assertEqual(r_prof_put.status_code, 200)
            self.assertEqual(r_prof_put.json()["display_name"], "Tuấn Nguyễn")
            self.assertEqual(client.get("/api/profile").json()["dominant_hand"], "left")

            with mock.patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False), \
                 mock.patch("app.config.OPENAI_API_KEY", ""), \
                 mock.patch("app.config.ANTHROPIC_API_KEY", ""):
                r_fail = client.post("/api/llm/settings/test", json={"provider": "openai", "api_key": ""})
                self.assertEqual(r_fail.status_code, 400)


if __name__ == "__main__":
    unittest.main()
