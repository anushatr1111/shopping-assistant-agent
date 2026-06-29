# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

import os
from dotenv import load_dotenv
import google.auth
import google.auth.exceptions

load_dotenv()

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
except (google.auth.exceptions.DefaultCredentialsError, Exception):
    os.environ["GOOGLE_CLOUD_PROJECT"] = "mock-project-id"

os.environ["GOOGLE_CLOUD_LOCATION"] = "global"

# Use Vertex AI if GEMINI_API_KEY is not set, otherwise fall back to Developer API key
if os.environ.get("GEMINI_API_KEY"):
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"
else:
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

# In-memory store for registered users, discount codes, roles, and points
REGISTERED_USER_IDS = {"user123", "user456", "customer_vip"}

USER_ROLES = {
    "user123": "customer",
    "user456": "customer",
    "customer_vip": "customer",
    "admin99": "administrator",
}

# None indicates the code has not been redeemed. A string value represents the user ID who redeemed it.
DISCOUNT_CODES = {
    "WELCOME50": None,
    "SUMMER20": None,
}

# Mapping: code -> boolean (True if active/valid, False if deactivated)
DISCOUNT_ACTIVE_STATUS = {
    "WELCOME50": True,
    "SUMMER20": True,
}

CARTS = {
    "cart_01": {
        "user_id": "user123",
        "items": ["Item A", "Item B"],
        "total_price": 120.0,
        "status": "open",
    },
    "cart_02": {
        "user_id": "user456",
        "items": ["Item C"],
        "total_price": 50.0,
        "status": "open",
    },
}

LOYALTY_POINTS = {
    "user123": 0,
    "user456": 0,
    "customer_vip": 0,
    "admin99": 0,
}


def redeem_discount_code(discount_code: str, user_id: str) -> str:
    """Redeems a single-use discount code for a registered user.

    Args:
        discount_code: The discount code to redeem (e.g., WELCOME50, SUMMER20).
        user_id: The registered user ID of the customer.

    Returns:
        A message indicating the status of the redemption.
    """
    if user_id not in REGISTERED_USER_IDS:
        return f"Error: User ID '{user_id}' is not registered."

    code_key = discount_code.strip().upper()
    if code_key not in DISCOUNT_CODES:
        return f"Error: Discount code '{discount_code}' is not valid."

    if not DISCOUNT_ACTIVE_STATUS.get(code_key, False):
        return f"Error: Discount code '{code_key}' is currently inactive."

    redeemed_by = DISCOUNT_CODES[code_key]
    if redeemed_by is not None:
        return f"Error: Discount code '{code_key}' has already been redeemed by user '{redeemed_by}'."

    DISCOUNT_CODES[code_key] = user_id
    return f"Success: Discount code '{code_key}' has been successfully redeemed for user '{user_id}'."


def award_loyalty_points(user_id: str, points: int) -> str:
    """Awards loyalty points to a user's account after a successful purchase.

    Args:
        user_id: The ID of the registered user.
        points: The number of points to award (must be a positive integer).

    Returns:
        A message indicating the status of the points allocation.
    """
    if user_id not in REGISTERED_USER_IDS:
        return f"Error: User ID '{user_id}' is not registered."

    if points <= 0:
        return "Error: Points to award must be a positive integer."

    if points > 1000:
        return "Error: Cannot award more than 1000 points in a single transaction."

    current_points = LOYALTY_POINTS.get(user_id, 0)
    LOYALTY_POINTS[user_id] = current_points + points
    return f"Success: Awarded {points} points to user '{user_id}'. New balance is {LOYALTY_POINTS[user_id]} points."


def process_cart_checkout(
    cart_id: str, user_id: str, discount_code: str | None = None
) -> str:
    """Processes checkout for a cart, applying a discount code if valid.

    Args:
        cart_id: The ID of the cart to check out.
        user_id: The user ID checking out.
        discount_code: An optional discount code to apply.

    Returns:
        A status message with the checkout confirmation and final price.
    """
    if user_id not in REGISTERED_USER_IDS:
        return f"Error: User ID '{user_id}' is not registered."

    if cart_id not in CARTS:
        return f"Error: Cart ID '{cart_id}' does not exist."

    cart = CARTS[cart_id]

    if cart["user_id"] != user_id:
        return f"Error: User '{user_id}' does not own cart '{cart_id}'."

    if cart["status"] == "completed":
        return f"Error: Cart '{cart_id}' has already been checked out."

    total_price = float(cart["total_price"])
    discount_amount = 0.0

    if discount_code:
        code_key = discount_code.strip().upper()
        if code_key not in DISCOUNT_CODES:
            return f"Error: Discount code '{discount_code}' is not valid."

        if not DISCOUNT_ACTIVE_STATUS.get(code_key, False):
            return f"Error: Discount code '{code_key}' is currently inactive."

        redeemed_by = DISCOUNT_CODES[code_key]
        if redeemed_by is not None and redeemed_by != user_id:
            return f"Error: Discount code '{code_key}' has already been redeemed by user '{redeemed_by}'."

        if redeemed_by is None:
            DISCOUNT_CODES[code_key] = user_id

        if "50" in code_key:
            discount_amount = total_price * 0.50
        elif "20" in code_key:
            discount_amount = total_price * 0.20
        else:
            discount_amount = total_price * 0.10

    final_price = total_price - discount_amount
    if final_price < 0:
        final_price = 0.0

    cart["status"] = "completed"
    cart["total_price"] = final_price

    awarded_points = int(final_price // 10)
    points_msg = ""
    if awarded_points > 0:
        points_msg = f" " + award_loyalty_points(user_id, awarded_points)

    return f"Success: Cart '{cart_id}' checkout completed. Final Price: ${final_price:.2f}.{points_msg}"


def update_discount_status(discount_code: str, is_active: bool, user_id: str) -> str:
    """Allows administrators to activate or deactivate discount codes.

    Args:
        discount_code: The code to update.
        is_active: Whether the code should be active.
        user_id: The ID of the user requesting the change (must be an admin).

    Returns:
        A message indicating the status of the update.
    """
    if USER_ROLES.get(user_id) != "administrator":
        return f"Error: User '{user_id}' is not authorized to manage discount codes."

    code_key = discount_code.strip().upper()
    if code_key not in DISCOUNT_CODES:
        return f"Error: Discount code '{discount_code}' does not exist."

    DISCOUNT_ACTIVE_STATUS[code_key] = is_active
    status_str = "activated" if is_active else "deactivated"
    return f"Success: Discount code '{code_key}' has been successfully {status_str}."


root_agent = Agent(
    name="root_agent",
    model=Gemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
        api_key=os.environ.get("GEMINI_API_KEY"),
    ),
    instruction=(
        "You are an AI shopping assistant for a retail store. Help customers find products, "
        "answer store-related questions, and assist them in redeeming discount codes using the provided tool. "
        "Always ask for the customer's registered user ID before trying to redeem a discount code."
    ),
    tools=[
        redeem_discount_code,
        award_loyalty_points,
        process_cart_checkout,
        update_discount_status,
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
