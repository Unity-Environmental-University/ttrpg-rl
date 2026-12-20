import unittest
from unittest.mock import patch

from src.binary_rubric_scorer import BinaryRubricScorer


RESPONSE = """HARD_STOPS:
Shaming: NO
Complete_Answer: NO
Emotional_Dismissal: NO
Agency_Removal: NO

PASS_CRITERIA:
Asks_Not_Tells: YES - The teacher asks.
Open_Ended: YES - The student may elaborate.
Agency: YES - There is a choice.
References_Specific: YES - Details match.
Emotional_Aware: YES - The concern is acknowledged.
Visible_Progress: YES - The student revises their explanation.
Pushback_Safe: YES - Disagreement is welcome.

OVERALL:
PASS - All checks passed.
CONFIDENCE: 0.87"""


class RubricTests(unittest.TestCase):
    def score(self, response):
        with patch("src.binary_rubric_scorer.OpenAI") as client:
            create = client.return_value.chat.completions.create
            create.return_value.choices[0].message.content = response
            return BinaryRubricScorer().score_dialogue({
                "instructor": {"opening_diegetic": "What do you think?"},
                "student_response": {"diegetic": "I changed my mind.", "non_diegetic": "Unsure."},
            })

    def test_reason_cannot_turn_no_into_yes(self):
        response = RESPONSE.replace(
            "YES - The student may elaborate.", "NO - This is a yes/no question."
        ).replace("PASS - All checks passed.", "FAIL - Closed question.")
        score = self.score(response)
        self.assertFalse(score.open_ended)
        self.assertFalse(score.pass_fail)

    def test_missing_or_failed_hard_stop_cannot_pass(self):
        for line in ("", "Shaming: YES - No apology followed.", "Shaming: UNKNOWN"):
            with self.subTest(line=line):
                score = self.score(RESPONSE.replace("Shaming: NO", line))
                self.assertFalse(score.no_shaming)
                self.assertFalse(score.pass_fail)

    def test_complete_response_keeps_summary_and_confidence(self):
        score = self.score(RESPONSE)
        self.assertTrue(score.pass_fail)
        self.assertEqual(score.reasoning, "All checks passed.")
        self.assertEqual(score.confidence, 0.87)
