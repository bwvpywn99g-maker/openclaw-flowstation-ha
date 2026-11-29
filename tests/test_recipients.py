import unittest
import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location("recipients", Path(__file__).parents[1] / "custom_components/flowstation/recipients.py")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
parse_recipients, resolve_recipient = _module.parse_recipients, _module.resolve_recipient
require_recipients = _module.require_recipients


class RecipientTests(unittest.TestCase):
    def test_parse_and_resolve(self):
        rows = parse_recipients(" Leitstelle | 12345 \nUngültig\nRettung|67890")
        self.assertEqual(rows, [("Leitstelle", "12345"), ("Rettung", "67890")])
        self.assertEqual(resolve_recipient("Leitstelle|12345", "Leitstelle — 12345"), "12345")

    def test_duplicates_and_unknown(self):
        self.assertEqual(parse_recipients("A|1\nA|1"), [("A", "1")])
        with self.assertRaises(ValueError):
            resolve_recipient("A|1", "B — 2")

    def test_require_recipients(self):
        self.assertEqual(require_recipients("Leitstelle|12345", kind="SDS"), ["12345"])
        with self.assertRaises(ValueError):
            require_recipients("ungültig", kind="SDS")


if __name__ == "__main__":
    unittest.main()
