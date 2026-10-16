import json
import pytest
from ibm_watsonx_orchestrate.flow_builder.flows import flow, Flow, FlowFactory, START, END, TransferEndNode
from ibm_watsonx_orchestrate.flow_builder.types import (
    TransferEndNodeSpec, UserFieldKind, TransferChannelType, ChannelConfig,
    CustomerCareEscalationInput, ConversationSummarySpec
)
from ibm_watsonx_orchestrate.agent_builder.tools.flow_tool import create_flow_json_tool
from ibm_watsonx_orchestrate.agent_builder.tools.types import ToolPermission


def test_customer_care_escalation_flow_decorator_and_metadata():
    @flow(
        name="test_escalation_flow",
        is_customercare_escalation=True,
        input_schema=CustomerCareEscalationInput,
    )
    def my_flow(aflow: Flow = None) -> Flow:
        aflow.edge(START, END)
        return aflow

    flow_obj = my_flow()
    flow_json = flow_obj.to_json()

    assert flow_json["metadata"].get("is_customercare_escalation") is True
    assert flow_json["spec"]["input_schema"]["$ref"] == "#/schemas/test_escalation_flow_input"
    assert "channel_type" in flow_json["schemas"]["test_escalation_flow_input"]["properties"]
    assert "condition_id" in flow_json["schemas"]["test_escalation_flow_input"]["properties"]

    # Flow tool category should be escalation
    tool = create_flow_json_tool(
        flow_model=flow_json,
        name="test-escalation-flow-tool",
        description="Escalation flow tool",
        permission=ToolPermission.READ_ONLY,
    )
    spec = json.loads(tool.dumps_spec())
    assert spec.get("category") == "escalation"


def test_transfer_end_node_output_schema_contract():
    """channels list is serialized with name/agent_available/agent_unavailable.
    output_schema is a JSON Schema object (type/additionalProperties/properties)
    where each channel is an object schema (type/properties[/required]) containing
    only custom properties — summary and condition_id are
    runtime-injected and must NOT appear here.
    output_map assignments carry assignmentType metadata and no default_value.
    """
    a_flow = FlowFactory.create_flow(name="test_transfer_flow")
    transfer_node = a_flow.transfer_end(
        name="transfer_end_1",
        display_name="Transfer to Live Agent",
        conversation_summary=ConversationSummarySpec(
            enabled=True,
            prompt_override="Summarize conversation for agent",
        ),
    )

    transfer_node.configure_channel(
        name=TransferChannelType.GENESYS_BOT_CONNECTOR,
        agent_available="Agent is available.",
        agent_unavailable="Agent is not available.",
    )

    transfer_node.configure_channel(
        name=TransferChannelType.GENESYS_AUDIO_CONNECTOR,
        agent_available="Agent is available.",
        agent_unavailable="Agent is not available.",
    )

    transfer_node.configure_channel(
        name=TransferChannelType.SIP,
        agent_available="Agent is available.",
        agent_unavailable="Agent is not available.",
    )
    transfer_node.map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info",
        expression="flow.private.sip_info",
    )

    a_flow.edge(START, transfer_node)
    flow_json = a_flow.to_json()
    node_json = flow_json["nodes"]["transfer_end_1"]
    node_spec = node_json["spec"]

    assert node_spec["kind"] == "transfer_end"

    # conversation_summary serialized
    assert node_spec["conversation_summary"]["enabled"] is True
    assert node_spec["conversation_summary"]["prompt_override"] == "Summarize conversation for agent"

    # channels list present with name + agent_available + agent_unavailable
    channels = node_spec["channels"]
    channel_names = [c["name"] for c in channels]
    assert channel_names == ["genesys_bot_connector", "genesys_audio_connector", "sip"]
    for ch in channels:
        assert "agent_available" in ch
        assert "agent_unavailable" in ch

    # output_schema is a JSON Schema with type/additionalProperties/properties
    output_schema = node_spec["output_schema"]
    assert output_schema["type"] == "object"
    assert output_schema["additionalProperties"] is False
    props = output_schema["properties"]
    assert set(props.keys()) == {"genesys_bot_connector", "genesys_audio_connector", "sip"}

    # each channel is itself an object schema wrapping its custom properties
    for ch_name, ch_schema in props.items():
        assert ch_schema["type"] == "object"
        assert "properties" in ch_schema

    # runtime-injected fields must NOT be present
    for ch_name, ch_schema in props.items():
        ch_props = ch_schema["properties"]
        assert "summary" not in ch_props
        assert "condition_id" not in ch_props
        assert "transfer_metadata" not in ch_props
        assert "agent_available" not in ch_props
        assert "agent_unavailable" not in ch_props

    # Genesys channels have no custom properties; SIP has service_desk_info only
    assert props["genesys_bot_connector"]["properties"] == {}
    assert props["genesys_audio_connector"]["properties"] == {}
    assert set(props["sip"]["properties"].keys()) == {"service_desk_info"}
    # SIP's built-in service_desk_info is required; Genesys channels have no required list
    assert props["sip"]["required"] == ["service_desk_info"]
    assert "required" not in props["genesys_bot_connector"]
    assert "required" not in props["genesys_audio_connector"]

    # output_map sits beside spec (not inside it); assignments carry assignmentType
    # metadata and no default_value
    assert "output_map" not in node_spec
    maps = node_json["output_map"]["spec"]["maps"]
    for m in maps:
        assert "default_value" not in m
        assert m["metadata"] == {"assignmentType": "pyExpression"}
    targets = {m["target_variable"]: m["value_expression"] for m in maps}
    assert targets == {"self.output.sip.service_desk_info": "flow.private.sip_info"}


def test_transfer_end_node_output_schema_matches_ui_shape():
    """SIP's built-in service_desk_info is populated with map_output_variable(); with Genesys
    channels that have no custom properties, the node compiles to the same output_schema and
    output_map the Flow Builder UI emits."""
    a_flow = FlowFactory.create_flow(name="test_transfer_ui_shape_flow")
    transfer_node = a_flow.transfer_end(name="transfer_end_ui", display_name="Transfer")

    transfer_node.configure_channel(name=TransferChannelType.SIP)
    transfer_node.map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.uri",
        expression="tel:+15550100",
        assignment_type="literal",
    ).map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.transfer_method",
        expression="referer",
        assignment_type="literal",
    )
    transfer_node.configure_channel(name=TransferChannelType.GENESYS_AUDIO_CONNECTOR)
    transfer_node.configure_channel(name=TransferChannelType.GENESYS_BOT_CONNECTOR)

    a_flow.edge(START, transfer_node)
    node_json = a_flow.to_json()["nodes"]["transfer_end_ui"]
    node_spec = node_json["spec"]

    assert node_spec["output_schema"] == {
        "type": "object",
        "properties": {
            "sip": {
                "type": "object",
                "required": ["service_desk_info"],
                "properties": {
                    "service_desk_info": {
                        "type": "object",
                        "required": ["uri", "transfer_method"],
                        "properties": {
                            "uri": {"type": "string"},
                            "transfer_method": {"type": "string"},
                        },
                        "additionalProperties": False,
                    }
                },
            },
            "genesys_audio_connector": {"type": "object", "properties": {}},
            "genesys_bot_connector": {"type": "object", "properties": {}},
        },
        "additionalProperties": False,
    }

    assert node_json["output_map"]["spec"]["maps"] == [
        {
            "target_variable": "self.output.sip.service_desk_info.uri",
            "value_expression": "tel:+15550100",
            "has_no_value": False,
            "metadata": {"assignmentType": "literal"},
        },
        {
            "target_variable": "self.output.sip.service_desk_info.transfer_method",
            "value_expression": "referer",
            "has_no_value": False,
            "metadata": {"assignmentType": "literal"},
        },
    ]


def test_add_custom_property_rejects_builtin_property():
    """Built-in channel properties are populated with map_output_variable(), not added."""
    channel = ChannelConfig(name="sip")
    with pytest.raises(ValueError, match="map_output_variable"):
        channel.add_custom_property(
            "service_desk_info",
            value={"uri": "tel:+15550100", "transfer_method": "referer"},
        )
    # The same name is not reserved on channels that do not define it.
    ChannelConfig(name="genesys_bot_connector").add_custom_property("service_desk_info", value="x")


def test_sip_channel_has_builtin_service_desk_info():
    """Configuring SIP adds service_desk_info automatically, even before it is populated."""
    channel = ChannelConfig(name="sip")
    assert "service_desk_info" in channel.custom_properties
    assert "service_desk_info" not in ChannelConfig(name="genesys_bot_connector").custom_properties


def test_map_output_variable_accepts_channel_enum():
    """Passing TransferChannelType targets the channel's value, not the enum's repr."""
    a_flow = FlowFactory.create_flow(name="test_transfer_enum_flow")
    node = a_flow.transfer_end(name="transfer_end_enum", display_name="Transfer")
    node.configure_channel(name=TransferChannelType.SIP)
    node.map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.uri",
        expression="tel:+15550100",
        assignment_type="literal",
    ).map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.transfer_method",
        expression="referer",
        assignment_type="literal",
    )
    a_flow.edge(START, node)
    maps = a_flow.to_json()["nodes"]["transfer_end_enum"]["output_map"]["spec"]["maps"]
    assert maps[0]["target_variable"] == "self.output.sip.service_desk_info.uri"
    assert f"{TransferChannelType.SIP}" == "sip"


def test_unpopulated_required_channel_property_raises():
    """SIP's required service_desk_info must be mapped before the flow serializes."""
    a_flow = FlowFactory.create_flow(name="test_transfer_unpopulated_flow")
    node = a_flow.transfer_end(name="transfer_end_unpopulated", display_name="Transfer")
    node.configure_channel(name=TransferChannelType.SIP)
    a_flow.edge(START, node)
    with pytest.raises(ValueError, match="service_desk_info.uri"):
        a_flow.to_json()


def test_partially_populated_required_channel_property_raises():
    """Every required nested field must be mapped; mapping only uri is not enough."""
    a_flow = FlowFactory.create_flow(name="test_transfer_partial_flow")
    node = a_flow.transfer_end(name="transfer_end_partial", display_name="Transfer")
    node.configure_channel(name=TransferChannelType.SIP)
    node.map_output_variable(
        channel=TransferChannelType.SIP,
        property_path="service_desk_info.uri",
        expression="tel:+15550100",
        assignment_type="literal",
    )
    a_flow.edge(START, node)
    with pytest.raises(ValueError, match="service_desk_info.transfer_method"):
        a_flow.to_json()


def test_channel_without_required_properties_needs_no_mapping():
    """Genesys channels have no required properties, so they serialize unpopulated, with an
    empty output_map beside spec."""
    a_flow = FlowFactory.create_flow(name="test_transfer_genesys_only_flow")
    node = a_flow.transfer_end(name="transfer_end_genesys", display_name="Transfer")
    node.configure_channel(name=TransferChannelType.GENESYS_BOT_CONNECTOR)
    a_flow.edge(START, node)
    node_json = a_flow.to_json()["nodes"]["transfer_end_genesys"]
    assert node_json["output_map"] == {"spec": {"maps": []}}
    assert "output_map" not in node_json["spec"]


def test_escalation_flow_tool_lists_supported_channels():
    """The escalation tool spec lists the channels configured on its Transfer End nodes,
    including nodes nested inside a user flow."""
    @flow(
        name="test_escalation_channels_flow",
        is_customercare_escalation=True,
        input_schema=CustomerCareEscalationInput,
    )
    def my_flow(aflow: Flow = None) -> Flow:
        user_flow = aflow.userflow(name="user_flow_1")
        transfer_node = user_flow.transfer_end(name="transfer_end_1")
        transfer_node.configure_channel(name=TransferChannelType.GENESYS_BOT_CONNECTOR)
        transfer_node.configure_channel(name=TransferChannelType.SIP)
        transfer_node.map_output_variable(
            channel=TransferChannelType.SIP,
            property_path="service_desk_info.uri",
            expression="tel:+15550100",
            assignment_type="literal",
        ).map_output_variable(
            channel=TransferChannelType.SIP,
            property_path="service_desk_info.transfer_method",
            expression="referer",
            assignment_type="literal",
        )
        user_flow.edge(START, transfer_node)
        aflow.edge(START, user_flow)
        aflow.edge(user_flow, END)
        return aflow

    tool = create_flow_json_tool(
        flow_model=my_flow().to_json(),
        name="test-escalation-channels-tool",
        description="Escalation flow tool",
        permission=ToolPermission.READ_ONLY,
    )
    spec = json.loads(tool.dumps_spec())
    assert spec["category"] == "escalation"
    assert spec["supported_channels"] == ["genesys_bot_connector", "sip"]


def test_non_escalation_flow_tool_has_no_supported_channels():
    """Ordinary flows do not get a category or supported_channels."""
    a_flow = FlowFactory.create_flow(name="test_plain_flow")
    a_flow.edge(START, END)
    tool = create_flow_json_tool(
        flow_model=a_flow.to_json(),
        name="test-plain-tool",
        description="Plain flow tool",
        permission=ToolPermission.READ_ONLY,
    )
    spec = json.loads(tool.dumps_spec())
    assert "category" not in spec
    assert "supported_channels" not in spec


def test_redeploying_an_escalation_flow_updates_the_existing_tool():
    """
    The server hides escalation tools from name lookups unless asked, so
    without include_escalation a redeploy would try to create a duplicate.
    """
    import asyncio
    from unittest.mock import MagicMock, patch
    from ibm_watsonx_orchestrate.flow_builder.utils import import_flow_model

    client = MagicMock()
    client.get_draft_by_name.return_value = [{"id": "existing-id"}]
    with patch("ibm_watsonx_orchestrate.flow_builder.flows.flow.instantiate_client", return_value=MagicMock()), \
         patch("ibm_watsonx_orchestrate.flow_builder.utils.is_local_dev", return_value=True), \
         patch("ibm_watsonx_orchestrate.flow_builder.utils.instantiate_client", return_value=client):

        @flow(name="test_escalation_flow", is_customercare_escalation=True, input_schema=CustomerCareEscalationInput)
        def my_flow(aflow: Flow = None) -> Flow:
            """Hands the conversation off to a live agent."""
            aflow.edge(START, END)
            return aflow

        tool_id = asyncio.run(import_flow_model(my_flow().to_json()))

    client.get_draft_by_name.assert_called_once_with("test_escalation_flow", include_escalation=True)
    client.update.assert_called_once()
    client.create.assert_not_called()
    assert tool_id == "existing-id"
