import pytest

from app.agent import (
    CARTS,
    DISCOUNT_ACTIVE_STATUS,
    DISCOUNT_CODES,
    LOYALTY_POINTS,
    award_loyalty_points,
    process_cart_checkout,
    redeem_discount_code,
    update_discount_status,
)


@pytest.fixture(autouse=True)
def reset_in_memory_stores():
    """Fixture to reset the stores before each test."""
    # Reset DISCOUNT_CODES
    for key in list(DISCOUNT_CODES.keys()):
        DISCOUNT_CODES[key] = None
    # Reset DISCOUNT_ACTIVE_STATUS
    for key in list(DISCOUNT_ACTIVE_STATUS.keys()):
        DISCOUNT_ACTIVE_STATUS[key] = True
    # Reset LOYALTY_POINTS
    for key in list(LOYALTY_POINTS.keys()):
        LOYALTY_POINTS[key] = 0
    # Reset CARTS
    CARTS["cart_01"] = {
        "user_id": "user123",
        "items": ["Item A", "Item B"],
        "total_price": 120.0,
        "status": "open",
    }
    CARTS["cart_02"] = {
        "user_id": "user456",
        "items": ["Item C"],
        "total_price": 50.0,
        "status": "open",
    }


def test_successful_redemption():
    """Test that a registered user can successfully redeem a valid code."""
    res = redeem_discount_code("WELCOME50", "user123")
    assert "Success" in res
    assert DISCOUNT_CODES["WELCOME50"] == "user123"


def test_unregistered_user_fails():
    """Test that an unregistered user cannot redeem any code."""
    res = redeem_discount_code("WELCOME50", "unregistered_user")
    assert "Error" in res
    assert "not registered" in res.lower()
    assert DISCOUNT_CODES["WELCOME50"] is None


def test_invalid_code_fails():
    """Test that an invalid discount code returns an error."""
    res = redeem_discount_code("INVALID_CODE", "user123")
    assert "Error" in res
    assert "not valid" in res.lower()


def test_single_use_restriction():
    """Test that a discount code can only be redeemed once."""
    res1 = redeem_discount_code("WELCOME50", "user123")
    assert "Success" in res1

    # Same user trying to redeem again
    res2 = redeem_discount_code("WELCOME50", "user123")
    assert "Error" in res2
    assert "already been redeemed" in res2.lower()

    # Another user trying to redeem the same code
    res3 = redeem_discount_code("WELCOME50", "user456")
    assert "Error" in res3
    assert "already been redeemed" in res3.lower()


def test_case_insensitivity_and_whitespace():
    """Test that code validation ignores surrounding spaces and letter case."""
    res = redeem_discount_code("   summer20   ", "customer_vip")
    assert "Success" in res
    assert DISCOUNT_CODES["SUMMER20"] == "customer_vip"


def test_award_loyalty_points_success():
    """Test successful allocation of loyalty points."""
    res = award_loyalty_points("user123", 100)
    assert "Success" in res
    assert LOYALTY_POINTS["user123"] == 100


def test_award_loyalty_points_unregistered_fails():
    """Test that points cannot be awarded to unregistered users."""
    res = award_loyalty_points("unregistered_user", 100)
    assert "Error" in res
    assert "not registered" in res.lower()


def test_award_loyalty_points_non_positive_fails():
    """Test that zero or negative points are rejected."""
    res1 = award_loyalty_points("user123", 0)
    assert "Error" in res1
    res2 = award_loyalty_points("user123", -50)
    assert "Error" in res2


def test_award_loyalty_points_limit_fails():
    """Test that pointing allocation values exceeding the threshold are blocked."""
    res = award_loyalty_points("user123", 1001)
    assert "Error" in res
    assert "cannot award more than" in res.lower()


def test_checkout_success_no_discount():
    """Test cart checkout without discount, checking correct totals and points allocation."""
    res = process_cart_checkout("cart_01", "user123")
    assert "Success" in res
    assert CARTS["cart_01"]["status"] == "completed"
    assert CARTS["cart_01"]["total_price"] == 120.0
    # Spent $120, should receive 12 points
    assert LOYALTY_POINTS["user123"] == 12


def test_checkout_success_with_discount():
    """Test checkout applying a 50% discount code, checking final totals and points allocation."""
    res = process_cart_checkout("cart_01", "user123", "WELCOME50")
    assert "Success" in res
    assert CARTS["cart_01"]["status"] == "completed"
    # $120.0 - 50% = $60.0
    assert CARTS["cart_01"]["total_price"] == 60.0
    # Code marked as redeemed by user123
    assert DISCOUNT_CODES["WELCOME50"] == "user123"
    # Spent $60, should receive 6 points
    assert LOYALTY_POINTS["user123"] == 6


def test_checkout_unregistered_user_fails():
    """Test checkout rejection for unregistered users."""
    res = process_cart_checkout("cart_01", "unregistered_user")
    assert "Error" in res


def test_checkout_nonexistent_cart_fails():
    """Test checkout rejection for nonexistent carts."""
    res = process_cart_checkout("cart_99", "user123")
    assert "Error" in res


def test_checkout_hijack_fails():
    """Test checkout rejection when user does not own the cart."""
    res = process_cart_checkout("cart_01", "user456")
    assert "Error" in res
    assert "does not own cart" in res.lower()


def test_checkout_double_checkout_fails():
    """Test that a completed cart cannot be checked out again."""
    res1 = process_cart_checkout("cart_01", "user123")
    assert "Success" in res1
    res2 = process_cart_checkout("cart_01", "user123")
    assert "Error" in res2
    assert "already been checked out" in res2.lower()


def test_update_discount_status_admin_success():
    """Test that an administrator can configure coupon active status."""
    res = update_discount_status("WELCOME50", False, "admin99")
    assert "Success" in res
    assert DISCOUNT_ACTIVE_STATUS["WELCOME50"] is False


def test_update_discount_status_non_admin_fails():
    """Test that non-administrators are blocked from updating coupon status."""
    res = update_discount_status("WELCOME50", False, "user123")
    assert "Error" in res
    assert "not authorized" in res.lower()


def test_checkout_inactive_discount_fails():
    """Test that inactive codes are blocked during checkout."""
    update_discount_status("WELCOME50", False, "admin99")
    res = process_cart_checkout("cart_01", "user123", "WELCOME50")
    assert "Error" in res
    assert "currently inactive" in res.lower()
