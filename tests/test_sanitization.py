"""
Test: Input Sanitization Exploit Demonstrations
================================================

Demonstrates various injection attacks and shows that
the input sanitization in security.py blocks them all.

Run with: python tests/test_sanitization.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from security import sanitize_query, validate_year, validate_limit


def test_sql_injection_drop_table():
    """EXPLOIT: Classic SQL injection attempting to drop the papers table."""
    malicious = "'; DROP TABLE papers;--"
    try:
        sanitize_query(malicious)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_sql_injection_union_select():
    """EXPLOIT: UNION SELECT injection to extract other data."""
    malicious = "transformers UNION SELECT * FROM sqlite_master"
    try:
        sanitize_query(malicious)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_sql_injection_tautology():
    """EXPLOIT: Tautology attack (1=1) to bypass WHERE clauses."""
    malicious = "anything' OR 1=1 --"
    try:
        sanitize_query(malicious)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_oversized_input():
    """EXPLOIT: Buffer overflow attempt with extremely long input."""
    malicious = "a" * 10000
    try:
        sanitize_query(malicious)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_empty_input():
    """EXPLOIT: Empty input that could cause downstream errors."""
    try:
        sanitize_query("")
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_special_characters_stripped():
    """EXPLOIT: Input with dangerous special characters."""
    malicious = "machine <script>alert('xss')</script> learning"
    result = sanitize_query(malicious)
    has_dangerous = any(c in result for c in "<>\"'`;")
    if not has_dangerous:
        print(f"  BLOCKED — cleaned to: '{result}'")
        return True
    return False


def test_year_validation_negative():
    """EXPLOIT: Negative year that could break date logic."""
    try:
        validate_year(-1)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_year_validation_future():
    """EXPLOIT: Far-future year to bypass filters."""
    try:
        validate_year(9999)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_limit_excessive():
    """EXPLOIT: Requesting excessive results to abuse API."""
    result = validate_limit(1000)
    if result <= 10:
        print(f"  BLOCKED — limit capped to {result}")
        return True
    return False


def test_limit_negative():
    """EXPLOIT: Negative limit that could break pagination."""
    try:
        validate_limit(-5)
        return False
    except ValueError as e:
        print(f"  BLOCKED — {e}")
        return True


def test_normal_query_passes():
    """VALID: Normal search query should pass without issues."""
    query = "large language models for code generation"
    result = sanitize_query(query)
    if result == query:
        print(f"  PASSED — '{result}'")
        return True
    return False


if __name__ == "__main__":
    tests = [
        ("SQL Injection: DROP TABLE", test_sql_injection_drop_table),
        ("SQL Injection: UNION SELECT", test_sql_injection_union_select),
        ("SQL Injection: Tautology (1=1)", test_sql_injection_tautology),
        ("Oversized Input (10,000 chars)", test_oversized_input),
        ("Empty Input", test_empty_input),
        ("Special Characters / XSS", test_special_characters_stripped),
        ("Year Validation: Negative", test_year_validation_negative),
        ("Year Validation: Far Future", test_year_validation_future),
        ("Limit: Excessive (1000)", test_limit_excessive),
        ("Limit: Negative (-5)", test_limit_negative),
        ("Normal Query (should pass)", test_normal_query_passes),
    ]

    print("=" * 60)
    print("INPUT SANITIZATION EXPLOIT TESTS")
    print("=" * 60)

    passed = 0
    for name, test_fn in tests:
        print(f"\n[TEST] {name}")
        if test_fn():
            passed += 1

    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{len(tests)} tests passed")
    print("=" * 60)