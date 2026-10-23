from ibm_watsonx_orchestrate.flow_builder.flows import flow, Flow, START, END
from ibm_watsonx_orchestrate.flow_builder.types import CustomerCareEscalationInput, TransferChannelType


@flow(
    name="customer_care_escalation_flow",
    display_name="Customer Care Escalation Flow",
    description=(
        "Transfers the conversation to a live agent when a customer care escalation condition "
        "is detected. Verifies channel support, delivers a contextual message to the customer, "
        "and initiates the handoff via Genesys Bot Connector, Genesys Audio Connector, or SIP."
    ),
    input_schema=CustomerCareEscalationInput,
    is_customercare_escalation=True,
)
def build_customer_care_escalation_flow(aflow: Flow = None) -> Flow:
    """Transfer the conversation to a live agent upon a customer care escalation trigger."""
    # Create user sub-flow
    user_flow = aflow.userflow(name="user_flow_0de2a5", display_name="Do transfer")

    # 1. Branch: Check channel support
    check_channel_branch = user_flow.branch(
        evaluator=None,
        name="branch_d8397c",
        display_name="Check channel",
    )

    # 2. Branch: Handle escalation conditions
    handle_escalation_branch = user_flow.branch(
        evaluator=None,
        name="branch_6458dc",
        display_name="Handle escalation conditions",
    )

    # 3. Message activities (Present-to-User messages)
    msg_unsupported = user_flow.activity(name="message_7ef0f7", display_name="Unsupported channel")
    msg_unsupported.message_output_field(
        name="text_output_7ef0f7",
        text="Attempted to transfer to a live agent but channel, {flow.input.channel_type}, does not support this action.\n\nCheck out our website for further assistance.",
    )

    msg_human = user_flow.activity(name="message_c873f9", display_name="Message - human_request")
    msg_human.message_output_field(
        name="text_output_c873f9",
        text="You asked to speak to a live agent.\n\nI will connect you shortly.",
    )

    msg_frustration = user_flow.activity(name="message_c54899", display_name="Message - frustration")
    msg_frustration.message_output_field(
        name="text_output_c54899",
        text="We are here to help.\n\nPlease stay on this channel and I will connect you to a live agent immediately.",
    )

    msg_others = user_flow.activity(name="message_231e34", display_name="Message - others")
    msg_others.message_output_field(
        name="text_output_231e34",
        text="Condition detected: {flow.input.condition_id}\n\nI will connect you to a live agent shortly.",
    )

    # 4. Transfer End Node
    # summary and condition_id are injected by the runtime into transfer_metadata.
    # Built-in channel properties (such as SIP's service_desk_info) are added when the
    # channel is configured; populate them with map_output_variable().
    # Use add_custom_property() only for your own channel-specific fields.
    transfer_end_node = user_flow.transfer_end(
        name="transfer_end_e104f2",
        display_name="Escalate to Live Agent",
    )

    transfer_end_node.configure_channel(
        name=TransferChannelType.SIP,
        agent_available="Let me connect you with a support specialist who can help further.",
        agent_unavailable="All our agents are currently unavailable. I'll continue assisting you.",
    )
    transfer_end_node.map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.uri",
        expression="tel:+1xxx",
        assignment_type="literal",
    ).map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.transfer_method",
        expression="referer",
        assignment_type="literal",
    )

    transfer_end_node.configure_channel(
        name=TransferChannelType.GENESYS_AUDIO_CONNECTOR,
        agent_available="Let me connect you with a support specialist who can help further.",
        agent_unavailable="All our agents are currently unavailable. I'll continue assisting you.",
    ).add_custom_property(
        "routing_skill",
        value="customer_care",
    ).add_custom_property(
        "priority",
        expression="'high' if flow.input.condition_id == 'frustration' else 'normal'",
    )

    transfer_end_node.configure_channel(
        name=TransferChannelType.GENESYS_BOT_CONNECTOR,
        agent_available="Let me connect you with a support specialist who can help further.",
        agent_unavailable="All our agents are currently unavailable. I'll continue assisting you.",
    ).add_custom_property(
        "routing_skill",
        value="customer_care",
    ).add_custom_property(
        "priority",
        expression="'high' if flow.input.condition_id == 'frustration' else 'normal'",
    )

    # UserFlow Edges
    user_flow.edge(START, check_channel_branch)

    # Channel routing
    check_channel_branch.condition(
        to_node=handle_escalation_branch,
        expression="flow.input.channel_type in ['genesys_bot_connector', 'genesys_audio_connector', 'sip']",
    )
    check_channel_branch.condition(
        to_node=msg_unsupported,
        default=True,
    )

    # Escalation condition routing
    handle_escalation_branch.condition(
        to_node=msg_human,
        expression='flow.input.condition_id == "human_request"',
    )
    handle_escalation_branch.condition(
        to_node=msg_frustration,
        expression='flow.input.condition_id == "frustration"',
    )
    handle_escalation_branch.condition(
        to_node=msg_others,
        default=True,
    )

    # Terminal edges
    user_flow.edge(msg_unsupported, END)
    user_flow.edge(msg_human, transfer_end_node)
    user_flow.edge(msg_frustration, transfer_end_node)
    user_flow.edge(msg_others, transfer_end_node)

    # Top-level flow edges
    aflow.edge(START, user_flow)
    aflow.edge(user_flow, END)

    return aflow
