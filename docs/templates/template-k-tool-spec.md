# Template K: Tool or Agent Specification

```markdown
### Tool `<tool_name>`

| Field | Value |
|---|---|
| Purpose | <one sentence> |
| Implementation | `<path>` (`<symbol>`) |
| Input schema | <link or inline JSON schema> |
| Output schema | <link or inline JSON schema> |
| Side effects | none / read / write / external call: <describe> |
| Permissions required | <role or scope> |
| Human approval required | yes / no, and when |
| Timeout and retries | <values from code> |
| Idempotent | yes / no (how) |
| Failure behavior | <what the agent sees and does> |
| Risk (OWASP LLM06) | <blast radius and controls> |
```
