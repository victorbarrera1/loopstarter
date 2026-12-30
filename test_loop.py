import json
import subprocess
import sys
import unittest
from pathlib import Path

import loop

ROOT = Path(__file__).resolve().parent


class Tests(unittest.TestCase):
    def setUp(self):
        self.config = loop.parse(loop.DEFAULT.read_text())

    def cli(self, *args, code=0, data=""):
        result = subprocess.run([sys.executable, "loop.py", *args], cwd=ROOT,
                                input=data, text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_correction(self):
        result = self.cli()
        self.assertEqual([e["aciertos"] for e in result["eventos"] if "aciertos" in e], [2, 3])
        self.assertEqual((result["fin"], result["tokens"], result["micro_usd"]),
                         ("aceptado", 200, 280))
        self.assertEqual(loop.evaluate(result["pasos"]), [])

    def test_limit(self):
        result = self.cli("--demo", "limite", code=1)
        self.assertEqual((result["fin"], result["tokens"]), ("tokens", 100))

    def test_veto(self):
        result = self.cli("--demo", "veto", code=1)
        self.assertEqual((result["fin"], result["pasos"]), ("veto", []))

    def test_manual(self):
        data = (ROOT / "respuestas.jsonl").read_text()
        self.assertEqual(self.cli("--config", "manual.json", data=data)["fin"], "aceptado")

    def test_boundaries(self):
        for key, limit, reason, used in [("micro_usd", 139, "costo", 20),
                                         ("micro_usd", 280, "aceptado", 200),
                                         ("vueltas", 1, "vueltas", 100)]:
            self.setUp()
            self.config["limites"][key] = limit
            result = loop.run(self.config)
            self.assertEqual((result["fin"], result["tokens"]), (reason, used))

    def test_worker(self):
        self.config["worker"]["adaptador"] = "json"
        for answer in ['{}', 'x', '{"accion":"probar","pasos":["shell"]}',
                       '{"accion":"probar","pasos":["guiones"],"ok":true}']:
            self.assertEqual(loop.run(self.config, lambda _: answer)["fin"], "respuesta_invalida")
        self.assertEqual(loop.run(self.config, lambda _: '{"accion":"publicar"}')["fin"], "veto")

    def test_config(self):
        for bad in [-1, False, 0.2, "0"]:
            self.config["limites"]["tokens"] = bad
            with self.assertRaises(ValueError):
                loop.run(self.config)
        with self.assertRaises(ValueError):
            loop.parse('{"x":1,"x":2}')

    def test_trace(self):
        from export_trace import rows
        events = list(rows(self.cli()))
        self.assertEqual(len(events), len({e["event_id"] for e in events}))
        self.assertEqual(sum(e["input_tokens"] + e["output_tokens"] for e in events), 200)
        self.assertAlmostEqual(sum(e["estimated_cost_usd"] for e in events), 0.00028)
        self.assertTrue(all(e["simulated"] for e in events))
