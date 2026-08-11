import os
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from afk.validation_contract import (  # noqa: E402
    ValidationContractError,
    parse_validation_contract,
)


def contract(trusted_files: str) -> str:
    return (
        "schema_version = 1\n\n"
        "[validation]\n"
        'command = ["./scripts/validation-worker.sh"]\n'
        f"trusted_files = {trusted_files}\n"
        "timeout_seconds = 30\n"
    )


class ValidationContractTest(unittest.TestCase):
    def test_repository_owns_an_executable_validation_contract(self):
        parsed = parse_validation_contract(
            (ROOT / "afk.toml").read_text(encoding="utf-8")
        )

        self.assertEqual(parsed["command"], ["./scripts/validation-worker.py"])
        self.assertEqual(parsed["timeout_seconds"], 5400)
        for relative in parsed["trusted_files"]:
            path = ROOT / relative
            self.assertTrue(path.is_file(), relative)
            self.assertTrue(os.access(path, os.X_OK), relative)
        worker = (ROOT / "scripts" / "validation-worker.py").read_text(encoding="utf-8")
        self.assertIn('"timeout_seconds": 5100', worker)

    def test_repository_validation_preserves_the_candidate_working_directory(self):
        harness = (ROOT / "scripts" / "validate.sh").read_text(encoding="utf-8")

        self.assertNotIn('cd "$(dirname "$0")/.."', harness)

    def test_parses_a_normalized_trusted_validator_closure(self):
        parsed = parse_validation_contract(
            contract('["scripts/validation-worker.sh", "scripts/validate.sh"]')
        )

        self.assertEqual(
            parsed["trusted_files"],
            ["scripts/validation-worker.sh", "scripts/validate.sh"],
        )

    def test_requires_a_nonempty_trusted_validator_closure(self):
        for trusted_files in ("[]",):
            with self.subTest(trusted_files=trusted_files):
                with self.assertRaisesRegex(ValidationContractError, "invalid"):
                    parse_validation_contract(contract(trusted_files))

    def test_rejects_ambiguous_or_escaping_trusted_paths(self):
        for path in (
            "./scripts/validate.sh",
            "scripts/../validate.sh",
            "/scripts/validate.sh",
            "scripts\\validate.sh",
        ):
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValidationContractError, "invalid"):
                    parse_validation_contract(contract(f"[{path!r}]"))

    def test_rejects_duplicate_trusted_paths(self):
        with self.assertRaisesRegex(ValidationContractError, "invalid"):
            parse_validation_contract(
                contract('["scripts/validate.sh", "scripts/validate.sh"]')
            )


if __name__ == "__main__":
    unittest.main()
