# STRIDE Threat Modeling Assessment: shopping-assistant

This document outlines the systematic threat modeling assessment performed on the `shopping-assistant` codebase and architecture using the STRIDE methodology.

---

## 1. System Boundaries & Data Flow Map

```mermaid
graph TD
    User([Customer / User]) -->|1. Prompts / Inputs| Agent[root_agent: AI Shopping Assistant]
    Agent -->|2. Invoke Tool| Tool[redeem_discount_code]
    Tool -->|3. Read/Write State| MemStore[(In-Memory Store: DISCOUNT_CODES / REGISTERED_USER_IDS)]
    Agent -->|4. Initialize Client| GeminiAPI[Gemini API Endpoint]
```

### Entry Points
- **User input channel**: Customer prompt interfaces to the ADK `root_agent`.
- **Tool definitions**: Python functions exposed to the LLM (e.g., `redeem_discount_code`).
- **Orchestration / Run hooks**: `.agents/hooks.json` intercepting shell tool invocations and running `validate_tool_call.py`.

### Trust Boundaries & Storage
- **In-memory memory store**: Volatile Python dict and set containing active coupon states and user registration records.
- **API Boundary**: Calls to the Gemini endpoint using either ADC credentials or a developer API key.

---

## 2. STRIDE Assessment

### 👤 Spoofing (Identity Spoofing)
- **Threat**: A customer can invoke the discount redemption tool and specify any registered user's ID as the `user_id` parameter to redeem a code on their behalf.
- **Analysis**: The code checks `user_id in REGISTERED_USER_IDS` to ensure the user is registered, but it has no authentication validation or session verification to prove that the caller actually owns or has authorized the provided `user_id`.
- **Mitigation**: Implement authentication token validation (e.g., JWT validation or OAuth checking) within the runtime or tool context before executing the redemption logic.

---

### 📝 Tampering (Data Modification)
- **Threat**: A customer could manipulate the arguments passed to the tool or try to tamper with the in-memory state.
- **Analysis**:
  - Arguments are checked using standard Python checks. The input codes are sanitized (`strip().upper()`) preventing minor formatting bypasses.
  - The state resides in global variables (`DISCOUNT_CODES`) within the Python process. In a multi-threaded or multi-process environment, concurrent writes without thread-safety locks could cause race conditions.
- **Mitigation**: Use thread-safe locking (e.g., `threading.Lock`) when modifying the in-memory dictionary, or transition the state storage to a database with transaction isolation (e.g., Firestore or Cloud SQL).

---

### 🔍 Repudiation (Denying Actions)
- **Threat**: A user claims they never redeemed a specific discount code, and the store cannot prove otherwise.
- **Analysis**:
  - The `redeem_discount_code` tool successfully updates the in-memory store, but does not create an audit trail or write events to an external secure logging system.
  - While the runtime application (`AgentEngineApp`) sets up structured logging, no distinct logging is called inside the tool implementation.
- **Mitigation**: Add a secure, structured logging call inside the tool logic (e.g. using `google-cloud-logging` or Python's standard logging module to log successful redemptions along with timestamps and user details).

---

### 🔓 Information Disclosure (Data Leakage)
- **Threat**:
  1. Attackers extract the hardcoded simulated API key from the source files.
  2. The agent leaks internal system structures or raw error logs.
- **Analysis**:
  - The simulated key `api_key="AIzaSy[REDACTED]"` is explicitly present in the source files. However, this is caught by local and pre-commit security gating via `semgrep`.
  - The tool uses clean `try/except` returns to avoid throwing raw system stack traces back to the user interface.
- **Mitigation**: Move actual API credentials to environment variables or Secret Manager, and ensure the pre-commit gates remain active for all developers.

---

### 🛑 Denial of Service (System Interruption)
- **Threat**: Attackers exhaust LLM limits or system memory by sending massive inputs or repeating requests.
- **Analysis**:
  - No rate limits or token usage quotas are enforced at the tool or routing layers.
  - There are no checks on input text sizes (e.g. `discount_code` lengths).
- **Mitigation**: Implement middleware rate limiting on the API server (`api_server`), specify maximum character limits on tool parameters, and apply budget quotas for LLM requests.

---

### 🔑 Elevation of Privilege (Unauthorized Access)
- **Threat**: An unauthorized user executes privileged actions, or the LLM executes malicious OS-level shell commands.
- **Analysis**:
  - The tool checks if the user is registered but does not verify user roles.
  - To mitigate system elevation threat, the `.agents/hooks.json` configuration blocks destructive commands (like `rm -rf /`) by piping them through `validate_tool_call.py` before execution.
- **Mitigation**: Apply role-based access control (RBAC) to the tool inputs, and restrict the shell execution tool entirely in production environments.
