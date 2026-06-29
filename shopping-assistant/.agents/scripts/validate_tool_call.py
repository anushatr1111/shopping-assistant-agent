import json
import re
import sys

# Blocklist patterns for destructive commands
BLOCKED_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"rm\s+-rf\s+\*",
    r"rd\s+/s\s+/q\s+c:\\",
    r"rd\s+/s\s+/q\s+\*",
]


def main():
    try:
        input_data = sys.stdin.read().strip()
        if not input_data:
            print("No input provided via stdin.", file=sys.stderr)
            sys.exit(0)

        command_line = ""
        # Try to parse as JSON first (as typical hook payloads are JSON objects)
        try:
            payload = json.loads(input_data)
            if isinstance(payload, dict):
                arguments = payload.get("arguments", {})
                if isinstance(arguments, dict):
                    command_line = arguments.get("CommandLine", "") or arguments.get(
                        "command", ""
                    )
                if not command_line:
                    command_line = payload.get("CommandLine", "") or payload.get(
                        "command", ""
                    )
            else:
                command_line = str(payload)
        except json.JSONDecodeError:
            # Fallback to checking the raw string
            command_line = input_data

        if not command_line:
            command_line = input_data

        print(f"Inspecting command: {command_line}")

        # Check against blocklist
        for pattern in BLOCKED_PATTERNS:
            if re.search(pattern, command_line, re.IGNORECASE):
                print(
                    f"Validation FAILED: Blocked destructive pattern matching '{pattern}' in command.",
                    file=sys.stderr,
                )
                sys.exit(1)

        print("Validation PASSED.")
        sys.exit(0)

    except Exception as e:
        print(f"Error during validation: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
