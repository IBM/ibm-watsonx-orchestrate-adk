# Customer Care Escalation Flow

In customer care scenarios, users often ask to be transferred to a human agent during support conversations. watsonx Orchestrate addresses this using a pattern with two parts:

- A customer care agent that the user interacts with, configured with escalation conditions that identify the need for a transfer. Example conditions include: the user explicitly requesting a transfer, or the agent detecting that the user is frustrated and so initiates a transfer automatically.
- An escalation workflow that supports the transfer. This workflow identifies the transfer destination (a channel), it provides the transfer context, with messages to be displayed to the user while the transfer is in progress.
This example demonstrates how to build such an escalation workflow.

---

## What the flow does

![Customer Care Escalation Flow](images/customer_escalation_flow_flowbuilder.png)

1. **Check channel** — verifies the current channel
   (`genesys_bot_connector`, `genesys_audio_connector`, or `sip`) supports live-agent
   transfer.  Unsupported channels receive an explanatory message and the flow ends
   gracefully.  Note: only `genesys_bot_connector` is enabled in the active Transfer End
   node configuration by default; `sip` and `genesys_audio_connector` are provided as
   opt-in samples (commented out) that you uncomment and customise for your deployment.

2. **Handle escalation conditions** — routes to a channel-specific user message based on
   the `condition_id` input:
   | Condition | Message shown to customer |
   |-----------|---------------------------|
   | `human_request` | "You asked to speak to a live agent. I will connect you shortly." |
   | `frustration` | "We are here to help. Please stay on this channel…" |
   | *(anything else)* | Generic condition message |

3. **Transfer End node** — triggers the live-agent handoff.  By default only
   **Genesys Bot Connector** is active.  SIP and Genesys Audio Connector are included as
   commented-out samples; uncomment the relevant section in
   `tools/customer_care_escalation_flow.py` to enable them.  SIP requires a built-in
   `service_desk_info` object carrying the SIP URI and transfer method, populated with
   `map_output_variable()`.

---

## Flow Builder UI equivalent

This flow corresponds to the **"Customer Care Escalation"** template in the Flow Builder
UI (`New flow → Templates → Customer Care Escalation`).  The node layout, branch
conditions, and channel configuration match the template output.

---

## Input schema

The flow accepts `CustomerCareEscalationInput` as its input schema, which provides:

| Field | Type | Description |
|-------|------|-------------|
| `channel_type` | `string` | The current channel (e.g. `genesys_bot_connector`, `sip`) |
| `condition_id` | `string` | The reason for escalation (e.g. `human_request`, `frustration`) |

---

## Key APIs demonstrated

### Marking a flow as a customer care escalation workflow

To mark a flow as a customer care escalation workflow, pass
`is_customercare_escalation=True` in the `@flow` decorator:

```python
@flow(
    name="customer_care_escalation_flow",
    display_name="Customer Care Escalation Flow",
    description="...",
    input_schema=CustomerCareEscalationInput,
    is_customercare_escalation=True,
)
def build_customer_care_escalation_flow(aflow: Flow = None) -> Flow:
    ...
```

Alternatively, call the fluent method on the flow object inside the builder function:

```python
aflow.is_customercare_escalation()
```

### Configuring a Transfer End node

A Transfer End node lists the channels it can hand off to, with the messages shown to the
customer while an agent is or isn't available.  Each channel carries properties in its
`transfer_metadata`, which come in two kinds.

#### Built-in channel properties: `map_output_variable()`

Some properties are defined by the platform.  SIP's `service_desk_info` (the SIP URI and
transfer method) is one of them and is required.  You don't declare it: configuring the
channel adds its schema automatically, the same way the Flow Builder UI does.  Set its
values with `map_output_variable()`, mapping each field separately:

```python
transfer_end_node.configure_channel(
    name=TransferChannelType.SIP,
    agent_available="Agent available",
    agent_unavailable="Agent unavailable",
)
transfer_end_node.map_output_variable(
    channel=TransferChannelType.SIP,
    property_path="service_desk_info.uri",
    expression='"tel:+1xxx"',  # replace with your actual transfer number
    assignment_type="literal",
).map_output_variable(
    channel=TransferChannelType.SIP,
    property_path="service_desk_info.transfer_method",
    expression='"refer"',
    assignment_type="literal",
)
```

`assignment_type` sets how `expression` is read:

| `assignment_type` | `expression` is | Example |
|-------------------|-----------------|---------|
| `"literal"` | a fixed value | `"tel:+18005551234"` |
| `"variable"` | a flow variable | `"flow.private.sip_uri"` |
| `"pyExpression"` (default) | a Python expression | `"'tel:+18005550001' if flow.input.condition_id == 'frustration' else 'tel:+18005550000'"` |

`channel` takes a `TransferChannelType` (e.g. `TransferChannelType.SIP`) or its string value (`"sip"`).

#### Your own properties: `add_custom_property()`

For fields you define yourself, `configure_channel(...).add_custom_property(...)` adds the
property to the channel's schema and populates it: `value=` for a fixed value,
`expression=` for a flow expression.

The Genesys Bot Connector channel requires no extra properties by default:

```python
transfer_end_node.configure_channel(
    name=TransferChannelType.GENESYS_BOT_CONNECTOR,
    agent_available="Agent available",
    agent_unavailable="Agent unavailable",
)
```

If your Genesys setup needs additional routing data, chain `add_custom_property()` calls:

```python
transfer_end_node.configure_channel(
    name=TransferChannelType.GENESYS_BOT_CONNECTOR,
    agent_available="Agent available",
    agent_unavailable="Agent unavailable",
).add_custom_property(
    "customer_tier",
    value='"Gold++"',
).add_custom_property(
    "priority",
    expression="'high' if flow.input.condition_id == 'frustration' else 'normal'",
)
```

`summary` and `condition_id` are added to `transfer_metadata` by the runtime, so neither
needs to be declared or mapped.

---

## File structure

```
customer_care_escalation/
├── README.md                          # this file
├── main.py                            # compiles the flow to JSON
├── generated/
│   └── customer_care_escalation_flow.json   # compiled output
└── tools/
    ├── __init__.py
    └── customer_care_escalation_flow.py     # flow definition
```

---

## Compiling the example

Running `main.py` compiles the flow definition to JSON so it can be imported into
watsonx Orchestrate.  It does **not** deploy or execute the flow end-to-end.

From the `wxo-clients/` directory:

```bash
python -m examples.flow_builder.customer_care_escalation.main
```

The compiled JSON is written to `generated/customer_care_escalation_flow.json` and can
then be imported via the watsonx Orchestrate UI or CLI.

---


## Related resources

- [Flow Builder SDK documentation](https://www.ibm.com/docs/en/watsonx/watson-orchestrate)
- [`CustomerCareEscalationInput`](../../../src/ibm_watsonx_orchestrate/flow_builder/types.py) — standardised input schema
- [`TransferEndNode`](../../../src/ibm_watsonx_orchestrate/flow_builder/node.py) — transfer end node class
- [`TransferEndNode.map_output_variable()`](../../../src/ibm_watsonx_orchestrate/flow_builder/node.py) — sets values for channel properties, including built-in ones such as `service_desk_info`
- [`ChannelConfig.add_custom_property()`](../../../src/ibm_watsonx_orchestrate/flow_builder/types.py) — declares and populates your own channel properties