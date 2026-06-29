import pytest

from app.agent import (
    DISCOUNT_ACTIVE_STATUS,
    DISCOUNT_CODES,
    redeem_discount_code,
)


@pytest.fixture(autouse=True)
def reset_in_memory_stores():
    """Fixture to reset the stores before each test."""
    for key in list(DISCOUNT_CODES.keys()):
        DISCOUNT_CODES[key] = None
    for key in list(DISCOUNT_ACTIVE_STATUS.keys()):
        DISCOUNT_ACTIVE_STATUS[key] = True


def test_redeem_unregistered_user_fails():
    """Verify that unregistered users cannot redeem any discount code."""
    res = redeem_discount_code("WELCOME50", "unregistered_user")
    assert "Error" in res
    assert "not registered" in res.lower()
    assert DISCOUNT_CODES["WELCOME50"] is None


def test_redeem_invalid_code_fails():
    """Verify that invalid discount codes return an error and are not redeemed."""
    res = redeem_discount_code("INVALID_CODE", "user123")
    assert "Error" in res
    assert "not valid" in res.lower()


def test_redeem_inactive_code_fails():
    """Verify that deactivated discount codes are blocked from redemption."""
    # Deactivate the code first
    DISCOUNT_ACTIVE_STATUS["WELCOME50"] = False

    res = redeem_discount_code("WELCOME50", "user123")
    assert "Error" in res
    assert "currently inactive" in res.lower()
    assert DISCOUNT_CODES["WELCOME50"] is None


def test_redeem_single_use_restriction():
    """Verify that discount codes are single-use and cannot be redeemed twice."""
    res1 = redeem_discount_code("WELCOME50", "user123")
    assert "Success" in res1

    # Second redemption by same user
    res2 = redeem_discount_code("WELCOME50", "user123")
    assert "Error" in res2
    assert "already been redeemed" in res2.lower()

    # Second redemption by different user
    res3 = redeem_discount_code("WELCOME50", "user456")
    assert "Error" in res3
    assert "already been redeemed" in res3.lower()


def test_redeem_input_normalization():
    """Verify that inputs are properly sanitized for casing and whitespace."""
    res = redeem_discount_code("   welcome50   ", "user123")
    assert "Success" in res
    assert DISCOUNT_CODES["WELCOME50"] == "user123"
