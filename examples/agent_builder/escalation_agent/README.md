# Agent with escalation to a live agent

This example configures a native agent to hand the conversation to a live agent
by calling an escalation workflow when one of its escalation conditions is met.
It uses the workflow from
[`examples/flow_builder/customer_care_escalation`](../../flow_builder/customer_care_escalation).

## Import

```bash
./import-all.sh
```

The workflow should be imported before the agent, because the agent references it by name.

## The `escalation` block

```yaml
escalation:
  enabled: true
  escalation_tool: customer_care_escalation_flow
  conditions:
    - name: Human requested
      escalation_condition: The customer explicitly asks to talk to a human or a live agent.
      condition_id: human_request
  #   ...
```

| Field | Description |
|-------|-------------|
| `enabled` | Turns escalation on or off. Defaults to `false`. |
| `escalation_tool` | Name of the escalation workflow (a flow marked `is_customercare_escalation=True`). Added to the agent's `tools` if missing. |
| `conditions` | When to escalate. Each `condition_id` must be unique and use only letters, digits, `_` and `-`; it is passed to the workflow as input. |

Notes:

- Escalation only runs for `default`, `react`, `react_intrinsic` and `react_core` style agents. Other styles are rejected on import.
- Enabling escalation turns on `context_access_enabled` and adds `channel` to `context_variables`. Instructions can use `{channel.channel_type}`.
- The agent YAML is the source of truth: re-importing a YAML without an `escalation` block removes escalation from the agent, including escalation configured in the UI.
- Escalation workflows are hidden from `orchestrate tools list`. Use `orchestrate tools list --include-escalation` to see them.
