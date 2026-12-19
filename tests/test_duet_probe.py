"""Offline checks for the narrow Duet bridge, without starting a tunnel."""

import hashlib
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import duet_probe as probe
from app.remote import RemoteApp
from fastapi import FastAPI
from fastapi.testclient import TestClient


class ProbeTest(unittest.TestCase):
    def test_existing_tunnel(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(probe, "GRANT", Path(temp) / "test.json"),
            TestClient(RemoteApp(FastAPI())) as client,
        ):
            key = "a" * 64
            url = "/remote-mcp/" + key + "/mcp"
            req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
            self.assertEqual(client.post(url, json=req).status_code, 404)
            for ttl in (-1, 8000, 120):
                probe.GRANT.write_text(
                    json.dumps(
                        {
                            "hash": hashlib.sha256(key.encode()).hexdigest(),
                            "expires": time.time() + ttl,
                        }
                    )
                )
                self.assertEqual(
                    client.post(url.replace(key, "f" * 64), json=req).status_code, 404
                )
                r = client.post(url, json=req)
                if ttl != 120:
                    self.assertEqual(r.status_code, 404)
                else:
                    self.assertEqual(
                        [item["name"] for item in r.json()["result"]["tools"]],
                        ["aiiq_duet_probe"],
                    )
            self.assertEqual(client.get("/api/remote").status_code, 401)
            log = probe.GRANT.with_suffix(".log").read_text()
            self.assertNotIn(key, log)
            self.assertIn("tools/list", log)

    def test_contract(self):
        with (
            TestClient(probe.app) as client,
            patch.object(probe, "remaining", 1),
            patch.object(probe, "read_probe", return_value="sample") as read,
        ):

            def rpc(method, **params):
                return client.post(
                    probe.PATH,
                    json={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": method,
                        "params": params,
                    },
                )

            self.assertEqual(client.post("/mcp", json={}).status_code, 404)
            self.assertEqual(client.get(probe.PATH).status_code, 405)
            self.assertEqual(
                client.post(
                    probe.PATH, json={}, headers={"origin": "https://example.org"}
                ).status_code,
                403,
            )
            self.assertEqual(
                client.post(probe.PATH, json={"x": "a" * 33000}).status_code, 413
            )
            tools = rpc("tools/list").json()["result"]["tools"]
            self.assertEqual([t["name"] for t in tools], ["aiiq_duet_probe"])
            self.assertIn("error", rpc("tools/call", name="read_file").json())
            self.assertIn(
                "error",
                rpc("tools/call", name=probe.NAME, arguments={"path": "other"}).json(),
            )
            read.assert_not_called()
            self.assertEqual(
                rpc("tools/call", name=probe.NAME).json()["result"]["content"][0][
                    "text"
                ],
                "sample",
            )
            self.assertEqual(rpc("tools/call", name=probe.NAME).status_code, 429)
            read.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
