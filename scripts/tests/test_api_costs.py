import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api_costs  # noqa: E402


def call(provider, model, usage, timestamp="2026-10-04T12:00:00+00:00", tier=None):
    response = {"usage": usage}
    if tier:
        response["service_tier"] = tier
    return {"provider": provider, "request": {"model": model}, "timestamp": timestamp, "response": response}


class Cost(unittest.TestCase):
    def test_openai_cached_written_and_flex(self):
        usage = {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000,
                 "prompt_tokens_details": {"cached_tokens": 500_000, "cache_write_tokens": 250_000}}
        standard = api_costs.call_cost(call("openai", "gpt-6.1-sol", usage))
        self.assertAlmostEqual(standard, 0.25 * 2.00 + 0.5 * 0.10 + 0.25 * 2.50 + 10.00)
        self.assertAlmostEqual(api_costs.call_cost(call("openai", "gpt-6.1-sol", usage, tier="flex")), standard / 2)

    def test_deepseek_peak_hours_and_holidays(self):
        usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0, "prompt_cache_hit_tokens": 0}
        weekday_peak = "2026-10-12T07:00:00+00:00"  # Monday, 07:00 UTC
        self.assertAlmostEqual(api_costs.call_cost(call("deepseek", "deepseek-flash", usage, weekday_peak)), 0.30)
        self.assertAlmostEqual(api_costs.call_cost(call("deepseek", "deepseek-flash", usage, "2026-10-12T12:00:00+00:00")), 0.15)
        holiday = "2026-10-05T07:00:00+00:00"  # Monday in China's National Day holiday
        self.assertAlmostEqual(api_costs.call_cost(call("deepseek", "deepseek-flash", usage, holiday)), 0.15)

    def test_kimi_cache_writes_bill_as_input(self):
        usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0, "prompt_tokens_details": {"cache_write_tokens": 1_000_000}}
        self.assertAlmostEqual(api_costs.call_cost(call("moonshot", "kimi-k3", usage)), 3.00)


if __name__ == "__main__":
    unittest.main()
