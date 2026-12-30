import unittest

from backend.code_runner import run_challenge


class CodeRunnerTests(unittest.TestCase):
    def test_sum_even_numbers_passes_all_cases_with_a_loop(self):
        source = """def sum_even_numbers(numbers):
    total = 0
    for number in numbers:
        if number % 2 == 0:
            total += number
    return total
"""
        result = run_challenge("sum_even_numbers", source)

        self.assertTrue(result["all_passed"])
        self.assertEqual(result["passed_count"], result["total_count"])

    def test_palindrome_passes_all_cases_with_a_slice(self):
        source = """def is_palindrome(text):
    return text == text[::-1]
"""
        result = run_challenge("is_palindrome", source)

        self.assertTrue(result["all_passed"])
        self.assertEqual(result["passed_count"], result["total_count"])

    def test_wrong_solution_reports_each_test_as_failed(self):
        result = run_challenge(
            "sum_even_numbers",
            "def sum_even_numbers(numbers):\n    return 0\n",
        )

        self.assertFalse(result["all_passed"])
        self.assertEqual(result["passed_count"], 2)
        self.assertEqual(result["total_count"], 5)

    def test_imports_are_rejected_without_execution(self):
        result = run_challenge(
            "sum_even_numbers",
            "import os\ndef sum_even_numbers(numbers):\n    return 0\n",
        )

        self.assertFalse(result["all_passed"])
        self.assertTrue(all(not case["passed"] for case in result["test_cases"]))


if __name__ == "__main__":
    unittest.main()
