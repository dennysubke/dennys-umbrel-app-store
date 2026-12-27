"""Offline usage records. The test never makes a billed AI request."""
from datetime import datetime, timedelta, timezone
import json
import random

now = datetime.now(timezone.utc).replace(microsecond=0)
rng = random.Random(174)
inputs = [
    ("Research", "anthropic", "claude-sonnet-4-5", 3200),
    ("Code Review", "openai", "gpt-5", 1800),
    ("Translations", "gemini", "gemini-2.5-flash", 900),
]
for step in range(72):
    stamp = now - timedelta(minutes=(72-step) * 5)
    for index, (name, provider, model, base) in enumerate(inputs):
        n = int(base * (0.5 + rng.random() + ((step + index * 6) % 18) / 8))
        print(json.dumps(dict(ts=stamp.isoformat().replace("+00:00", "Z"),
                              integration=name, provider=provider, model=model,
                              request_id=f"example-{index}-{step}", prompt_tokens=n,
                              completion_tokens=n // 3, cost_usd=round(n / 160000, 5),
                              latency_ms=300 + n // 4)))
