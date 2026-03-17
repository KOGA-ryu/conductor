from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from conductor.ingest.packet_loader import load_packet


class PacketLoaderTests(unittest.TestCase):
    def test_valid_benchmark_packet_loads_cleanly(self) -> None:
        packet = _load({
            "schema_version": "1",
            "packet_type": "benchmark_recommendation",
            "tool": "deltabench",
            "diff_id": "feature_x_vs_main",
            "chain_id": "chain-abc",
            "review_target": "engine/scanner_engine.py",
            "targets": [{"type": "file", "path": "engine/scanner_engine.py"}],
            "confidence": "high",
        })
        self.assertEqual(packet["packet_type"], "benchmark_recommendation")

    def test_valid_test_recommendation_packet_loads_cleanly(self) -> None:
        packet = _load({
            "schema_version": "1",
            "packet_type": "test_recommendation",
            "tool": "deltabench",
            "chain_id": "chain-abc",
            "diff_id": "feature_x_vs_main",
            "recommended_tests": [{"target": "tests/test_scanner_engine.py", "target_ref": {"type": "file", "path": "tests/test_scanner_engine.py"}}],
            "status": "recommended",
        })
        self.assertEqual(packet["packet_type"], "test_recommendation")

    def test_valid_review_packet_loads_cleanly(self) -> None:
        packet = _load({
            "schema_version": "1",
            "packet_type": "review_packet",
            "tool": "deltabench",
            "primary_risk_targets": [{"path": "engine/scanner_engine.py"}],
            "confidence": "medium",
        })
        self.assertEqual(packet["packet_type"], "review_packet")

    def test_missing_packet_type_fails_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported packet_type"):
            _load({"schema_version": "1", "tool": "deltabench"})

    def test_missing_tool_fails_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, r"missing required key\(s\): tool"):
            _load({
                "schema_version": "1",
                "packet_type": "benchmark_recommendation",
                "diff_id": "feature_x_vs_main",
                "chain_id": "chain-abc",
                "review_target": "engine/scanner_engine.py",
                "targets": [{"type": "file", "path": "engine/scanner_engine.py"}],
                "confidence": "high",
            })

    def test_invalid_status_fails_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, "invalid status"):
            _load({
                "schema_version": "1",
                "packet_type": "test_recommendation",
                "tool": "deltabench",
                "chain_id": "chain-abc",
                "diff_id": "feature_x_vs_main",
                "recommended_tests": [{"target": "tests/test_scanner_engine.py", "target_ref": {"type": "file", "path": "tests/test_scanner_engine.py"}}],
                "status": "continue",
            })

    def test_invalid_target_shape_fails_clearly(self) -> None:
        with self.assertRaisesRegex(ValueError, r"targets\[0\] missing key: type"):
            _load({
                "schema_version": "1",
                "packet_type": "benchmark_recommendation",
                "tool": "deltabench",
                "diff_id": "feature_x_vs_main",
                "chain_id": "chain-abc",
                "review_target": "engine/scanner_engine.py",
                "targets": [{"path": "engine/scanner_engine.py"}],
                "confidence": "high",
            })

    def test_older_packet_variant_is_normalized_at_boundary(self) -> None:
        packet = _load({
            "schema_version": "1",
            "packet_type": "hotspot_investigation",
            "run_id": "run-123",
            "primary_target": "app/main.py",
            "recommended_actions": [{"action": "run_compare", "target": "app/main.py"}],
            "status": "done",
        })
        self.assertEqual(packet["packet_type"], "action_packet")
        self.assertEqual(packet["tool"], "bluebench")
        self.assertEqual(packet["status"], "verified")
        self.assertEqual(packet["primary_target"], {"type": "file", "path": "app/main.py"})


def _load(payload: dict[str, object]) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "packet.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return load_packet(path)


if __name__ == "__main__":
    unittest.main()
