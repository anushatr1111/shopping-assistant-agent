# AI Shopping Assistant Agent

A production-grade AI Shopping Assistant for a retail store, built on **Agent Development Kit (ADK) 2.0**. This agent includes state management, user role authorizations, cart checkout processing, dynamic loyalty points allocation, and coupon status management, all guarded by strict security boundaries.

---

## 🚀 Key Features & Agent Tools

The shopping assistant agent has access to four core tools configured in `app/agent.py`:

1.  **Redeem Discount Code** (`redeem_discount_code`):
    *   Allows registered customers to redeem single-use coupon codes (e.g., `WELCOME50`, `SUMMER20`).
    *   Enforces single-redemption limit checks and user identity registration checks.
2.  **Process Cart Checkout** (`process_cart_checkout`):
    *   Calculates final totals, applies active discount codes (with user validation), changes cart status to `completed`, and automatically awards loyalty points (1 point per $10 spent).
3.  **Award Loyalty Points** (`award_loyalty_points`):
    *   Allocates points to user accounts.
    *   Enforces input validation bounds (must be positive; max 1000 points per transaction).
4.  **Update Discount Status** (`update_discount_status`):
    *   Restricted to administrators (`admin99`) to activate or deactivate discount codes in the system.

---

## 🔒 Security Boundaries & Guardrails

The project implements active security checks at both the runtime and source-gating levels:

*   **Identity Checks**: Every sensitive tool action validates the caller against `REGISTERED_USER_IDS` and role privileges.
*   **Tampering Prevention**: Price and point calculations assert boundary rules (e.g. no negative totals, positive point bounds).
*   **OS Hook Infiltration**: Pre-execution hooks (`.agents/hooks.json` mapping to `validate_tool_call.py`) intercept `run_command` invocations to block arbitrary shell execution.
*   **Automated Pre-Commit Gating**: Git commits are gated by local hooks executing `semgrep` configured with custom rules (`.semgrep/rules.yaml`) to block hardcoded API keys.

---

## 📂 Project Structure

```
shopping-assistant/
├── .agents/
│   ├── CONTEXT.md             # Project coding standards
│   ├── hooks.json             # Execution hook mappings
│   └── scripts/
│       └── validate_tool_call.py # PreToolUse command validator
├── .semgrep/
│   └── rules.yaml             # Custom Semgrep security rules
├── app/
│   ├── agent.py               # Core agent and tool definitions
│   ├── agent_runtime_app.py    # Runtime server configuration
│   └── app_utils/             # Telemetry & typing helpers
├── tests/
│   ├── unit/
│   │   └── test_discount_codes.py # Core tools test suite
│   ├── test_agent.py          # Outcome-based security test suite
│   └── integration/           # Integration test files
├── .env                       # Local environment configurations (ignored)
├── .pre-commit-config.yaml    # Pre-commit configurations
├── pyproject.toml             # Python package dependencies
└── README.md                  # This documentation file
```

---

## 🛠️ Installation & Setup

### Prerequisites
*   Ensure you have [uv](https://docs.astral.sh/uv/) installed.
*   Install the `agents-cli` global tool:
    ```bash
    uv tool install google-agents-cli
    ```

### Install Dependencies
Activate your virtual environment and install the dependencies:
```bash
# Activate
.\.venv\Scripts\activate

# Install dependencies
agents-cli install
```

### Install Git Pre-Commit Hooks
Deploy the pre-commit configuration:
```bash
pre-commit install -c .pre-commit-config.yaml
```

---

## 🧪 Testing and Quality Checks

### Run Unit & Security Tests
Run the pytest suite to verify all business rules and security bounds pass:
```bash
uv run pytest tests/test_agent.py tests/unit/test_discount_codes.py
```

### Run Project Lints
Run Ruff formatters, codespell, and the `ty` static type checker:
```bash
agents-cli lint
```

---

## 💻 Running the Playground

1.  Create a `.env` file at the root of `shopping-assistant/` and define your key:
    ```env
    GEMINI_API_KEY=your-google-ai-studio-api-key
    ```
2.  Launch the playground:
    ```bash
    agents-cli playground
    ```
3.  Access the local Web UI at `http://127.0.0.1:8000/dev-ui/` and test your agent!
