"""
Test: Rate Limiting Exploit Demonstrations
===========================================

Demonstrates that the rate limiter correctly blocks
excessive requests and provides helpful error messages.

Run with: python tests/test_rate_limit.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from security import RateLimiter


def test_normal_usage():
    """VALID: Normal usage within rate limits should succeed."""
    limiter = RateLimiter(max_requests=10, window_seconds=60)
    print("  Sending 5 requests (under the limit of 10)...")
    for i in range(5):
        limiter.check()
    print(f"  All 5 requests succeeded. Remaining: {limiter.remaining}")
    return True


def test_rapid_fire_exceeds_limit():
    """EXPLOIT: Rapid-fire requests exceeding the rate limit."""
    limiter = RateLimiter(max_requests=10, window_seconds=60)
    print("  Sending 15 rapid requests (limit is 10)...")
    blocked_at = None
    for i in range(15):
        try:
            limiter.check()
            print(f"    Request {i + 1}: OK (remaining: {limiter.remaining})")
        except RuntimeError as e:
            if blocked_at is None:
                blocked_at = i + 1
            print(f"    Request {i + 1}: BLOCKED — {e}")

    if blocked_at == 11:
        print(f"  BLOCKED correctly at request #{blocked_at}")
        return True
    return False


def test_burst_attack():
    """EXPLOIT: Simulate a script that loops search_papers 100 times."""
    limiter = RateLimiter(max_requests=10, window_seconds=60)
    print("  Simulating burst attack: 100 rapid calls...")
    successful = 0
    blocked = 0
    for i in range(100):
        try:
            limiter.check()
            successful += 1
        except RuntimeError:
            blocked += 1

    print(f"  Successful: {successful}, Blocked: {blocked}")
    if successful == 10 and blocked == 90:
        print("  BLOCKED — only 10 of 100 requests succeeded")
        return True
    return False


def test_window_reset():
    """VALID: After the window passes, requests should be allowed again."""
    limiter = RateLimiter(max_requests=3, window_seconds=2)
    print("  Exhausting limit (3 requests in 2s window)...")
    for i in range(3):
        limiter.check()

    try:
        limiter.check()
        return False
    except RuntimeError:
        print("  Request #4 correctly blocked.")

    print("  Waiting 2.5 seconds for window to reset...")
    time.sleep(2.5)

    try:
        limiter.check()
        print(f"  Request allowed again! Remaining: {limiter.remaining}")
        return True
    except RuntimeError:
        return False


def test_error_message_has_wait_time():
    """Verify the error message includes a helpful wait time."""
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    limiter.check()
    limiter.check()
    try:
        limiter.check()
        return False
    except RuntimeError as e:
        message = str(e)
        if "Try again in" in message:
            print(f"  PASSED — error includes wait time: '{message}'")
            return True
        return False


if __name__ == "__main__":
    tests = [
        ("Normal Usage (within limits)", test_normal_usage),
        ("Rapid Fire: 15 requests (limit 10)", test_rapid_fire_exceeds_limit),
        ("Burst Attack: 100 requests", test_burst_attack),
        ("Window Reset (waits for cooldown)", test_window_reset),
        ("Error Message Has Wait Time", test_error_message_has_wait_time),
    ]

    print("=" * 60)
    print("RATE LIMITING EXPLOIT TESTS")
    print("=" * 60)

    passed = 0
    for name, test_fn in tests:
        print(f"\n[TEST] {name}")
        if test_fn():
            passed += 1

    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{len(tests)} tests passed")
    print("=" * 60)