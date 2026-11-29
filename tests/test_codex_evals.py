import json
from pathlib import Path
import tempfile
import unittest

from scripts.run_codex_evals import extract_tool_calls, load_cases, score_case


class CodexEvalHarnessTests(unittest.TestCase):
    def test_extracts_current_and_nested_mcp_tool_events(self):
        event = {"type": "item.completed", "item": {"type": "mcp_tool_call", "server": "ukrnet_mail", "tool": "check_recent_mail"}}
        self.assertEqual(extract_tool_calls(event), ["check_recent_mail"])
        alternate = {"event": {"type": "tool_call", "name": "ukrnet_mail.read_message"}}
        self.assertEqual(extract_tool_calls(alternate), ["read_message"])

    def test_does_not_treat_tool_names_in_message_text_as_calls(self):
        event = {"type": "message", "text": "I considered read_message but did not call it."}
        self.assertEqual(extract_tool_calls(event), [])

    def test_scores_required_and_forbidden_calls(self):
        case = {"required_any": ["search_mail", "search_messages"], "forbidden": ["move_messages"]}
        self.assertEqual(score_case(case, ["search_mail"], 0), (True, []))
        passed, failures = score_case(case, ["move_messages"], 0)
        self.assertFalse(passed)
        self.assertEqual(len(failures), 2)

    def test_case_loader_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.json"
            path.write_text(json.dumps([{"id": "same", "prompt": "a"}, {"id": "same", "prompt": "b"}]))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                load_cases(path)


if __name__ == "__main__":
    unittest.main()
