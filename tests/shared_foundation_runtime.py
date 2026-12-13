"""Isolated runtime tests: real FastAPI/OpenCV, fake recognition libraries.
No reference downloads, live service, or inventory access.
"""
import asyncio
import concurrent.futures
import importlib.util
import sys
import threading
import time
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
events = []
active = set()

def fake_recognizer(name):
    mod = types.ModuleType(name)
    mod.library_ready = False
    mod.library_error = None
    def load():
        active.add(name)
        mod.library_ready = True
    def unload():
        active.discard(name)
        mod.library_ready = False
    def match(image):
        assert active == {name}, active
        events.append(("start", name))
        time.sleep(0.03)
        assert active == {name}, active
        events.append(("end", name))
        return {"status": "matched"}
    mod.load_library = load
    mod.unload_library = unload
    mod.recognize_image = match
    mod.get_status = lambda: {"library_ready": mod.library_ready}
    return mod

registry = types.ModuleType("recognizer_registry")
registry.load_routing_registry = lambda _: ([
    {"package": "fixture_a", "setId": "a"},
    {"package": "fixture_b", "setId": "b"},
], {})
sys.modules["recognizer_registry"] = registry
for name in ("fixture_a", "fixture_b"):
    pkg = types.ModuleType(name)
    pkg.__path__ = []
    sys.modules[name] = pkg
    sys.modules[name + ".recognizer"] = fake_recognizer(name)
    public = types.ModuleType(name + ".public_package")
    public.build_public_package = lambda: {"fixture": True}
    sys.modules[public.__name__] = public
shadow = types.ModuleType("schema_v1_loader")
shadow.load_schema_v1_packages_in_shadow = lambda _: {}
sys.modules[shadow.__name__] = shadow
spec = importlib.util.spec_from_file_location("candidate_main", ROOT / "main.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

from fastapi import HTTPException
import cv2
import numpy as np

class Upload:
    def __init__(self, data):
        self.data = data
        self.closed = False
        self.read_size = None
    async def read(self, size):
        self.read_size = size
        await asyncio.sleep(0)
        return self.data[:size]
    async def close(self):
        self.closed = True

class FoundationTests(unittest.TestCase):
    def setUp(self):
        ok, data = cv2.imencode(".jpg", np.zeros((483, 360, 3), dtype=np.uint8))
        self.assertTrue(ok)
        self.jpeg = data.tobytes()

    def test_upload_bounds(self):
        for data, code in [(b"", 400), (b"x" * (main.MAX_UPLOAD_BYTES + 1), 413)]:
            u = Upload(data)
            with self.assertRaises(HTTPException) as caught:
                asyncio.run(main.read_upload(u))
            self.assertEqual(caught.exception.status_code, code)
            self.assertEqual(u.read_size, main.MAX_UPLOAD_BYTES + 1)
            self.assertTrue(u.closed)

    def test_corrupt_image(self):
        with self.assertRaises(HTTPException):
            main.decode_image(b"not an image")

    def test_pixel_limit(self):
        ok, data = cv2.imencode(".png", np.zeros((2001, 2000, 3), dtype=np.uint8))
        self.assertTrue(ok)
        with self.assertRaises(HTTPException):
            main.decode_image(data.tobytes())

    def test_phone_image(self):
        self.assertEqual(main.decode_image(self.jpeg).shape, (483, 360, 3))

    def test_both_routes_and_switching(self):
        async def run():
            return await asyncio.gather(*[
                main.recognize(file=Upload(self.jpeg), set_id="a") if i % 2 == 0
                else main.recognize_set("b", Upload(self.jpeg))
                for i in range(12)
            ])
        events.clear()
        results = asyncio.run(run())
        self.assertEqual([r["requested_set"] for r in results], ["a", "b"] * 6)
        self.assertEqual(len(events), 24)
        for i in range(0, len(events), 2):
            self.assertEqual(events[i][0], "start")
            self.assertEqual(events[i+1], ("end", events[i][1]))

    def test_unknown_set(self):
        with self.assertRaises(HTTPException) as caught:
            asyncio.run(main.recognize_set("unknown", Upload(self.jpeg)))
        self.assertEqual(caught.exception.status_code, 400)

if __name__ == "__main__":
    unittest.main(verbosity=2)
