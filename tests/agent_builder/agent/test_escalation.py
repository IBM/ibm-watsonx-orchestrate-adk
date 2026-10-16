"""
escalation is a root-level field on the native agent spec.

In YAML the author names the escalation workflow (`escalation_tool`); the ADK
resolves that name to the server's `escalation_tool_id` on import. The server
requires the workflow to be one of the agent's tools, so the ADK adds it to
`tools` when it is missing.
"""

import logging

import pytest
import yaml

from ibm_watsonx_orchestrate.agent_builder.agents import AgentStyle
from ibm_watsonx_orchestrate.agent_builder.agents.types import (
    AgentKind,
    AgentSpec,
    EscalationConfig,
    EscalationStatus,
    validation_context,
)
from ibm_watsonx_orchestrate.agent_builder.tools import tool
from ibm_watsonx_orchestrate.cli.commands.partners.offering.partners_offering_controller import (
    NATIVE_AGENT_CATALOG_FIELDS,
)
from ibm_watsonx_orchestrate.utils.exceptions import BadRequest


CONDITION = {
    "name": "Human requested",
    "escalation_condition": "The user asks to talk to a human",
    "condition_id": "human_request",
}


def _spec(style=AgentStyle.REACT_CORE, **kwargs):
    return {
        "spec_version": "v1",
        "kind": AgentKind.NATIVE,
        "name": "test_agent",
        "description": "An agent that can hand off to a live agent",
        "style": style,
        **kwargs,
    }


def _escalation(**kwargs):
    return {
        "enabled": True,
        "escalation_tool": "escalation_flow",
        "conditions": [CONDITION],
        **kwargs,
    }


class TestPlacement:
    def test_it_is_a_root_level_field(self):
        assert "escalation" in AgentSpec.model_fields

    def test_it_does_not_reach_the_catalog_schema(self):
        """
        Escalation is platform-only; the catalog rejects unknown properties.
        """
        assert "escalation" not in NATIVE_AGENT_CATALOG_FIELDS


class TestParsing:
    def test_a_full_block_parses(self):
        agent = AgentSpec(**_spec(escalation=_escalation(escalation_prompt_override="Escalate when asked")))
        assert agent.escalation.enabled is True
        assert agent.escalation.escalation_tool == "escalation_flow"
        assert agent.escalation.conditions[0].condition_id == "human_request"
        assert agent.escalation.escalation_prompt_override == "Escalate when asked"

    def test_omitting_the_block_leaves_it_unset(self):
        assert AgentSpec(**_spec()).escalation is None

    def test_disabled_by_default(self):
        assert EscalationConfig().enabled is False

    def test_server_status_is_accepted_on_read(self):
        agent = AgentSpec(**_spec(escalation=_escalation(status="ready")))
        assert agent.escalation.status == EscalationStatus.READY

    def test_a_tool_object_is_coerced_to_its_name(self):
        @tool
        def my_escalation_tool() -> str:
            """Escalates."""
            return ""

        config = EscalationConfig(enabled=True, escalation_tool=my_escalation_tool)
        assert config.escalation_tool == "my_escalation_tool"

    def test_it_survives_a_yaml_round_trip(self, tmp_path):
        spec_file = tmp_path / "agent.yaml"
        AgentSpec(**_spec(escalation=_escalation())).dump_spec(str(spec_file))
        reloaded = AgentSpec(**yaml.safe_load(spec_file.read_text()))
        assert reloaded.escalation == EscalationConfig(**_escalation())


class TestConditionValidation:
    @pytest.mark.parametrize("bad", ["human request", "human.request", "", "émoji"])
    def test_condition_id_charset(self, bad):
        with pytest.raises(Exception, match="condition_id"):
            AgentSpec(**_spec(escalation=_escalation(conditions=[{**CONDITION, "condition_id": bad}])))

    @pytest.mark.parametrize("good", ["human_request", "Human-Request-2"])
    def test_valid_condition_ids(self, good):
        agent = AgentSpec(**_spec(escalation=_escalation(conditions=[{**CONDITION, "condition_id": good}])))
        assert agent.escalation.conditions[0].condition_id == good

    def test_duplicate_condition_ids_are_rejected(self):
        with pytest.raises(Exception, match="duplicate condition_id"):
            AgentSpec(**_spec(escalation=_escalation(conditions=[CONDITION, CONDITION])))

    def test_conditions_are_optional_with_an_override(self):
        """
        An override alone is a complete, ready configuration on the server.
        """
        agent = AgentSpec(**_spec(escalation=_escalation(conditions=[], escalation_prompt_override="Escalate")))
        assert agent.escalation.conditions == []


class TestTool:
    def test_the_escalation_tool_is_added_to_tools(self):
        agent = AgentSpec(**_spec(tools=["other_tool"], escalation=_escalation()))
        assert agent.tools == ["other_tool", "escalation_flow"]

    def test_it_is_not_added_twice(self):
        agent = AgentSpec(**_spec(tools=["escalation_flow"], escalation=_escalation()))
        assert agent.tools == ["escalation_flow"]

    def test_a_disabled_block_does_not_add_the_tool(self):
        agent = AgentSpec(**_spec(escalation=_escalation(enabled=False)))
        assert agent.tools == []

    def test_enabled_requires_a_tool(self):
        with pytest.raises(BadRequest, match="escalation_tool"):
            AgentSpec(**_spec(escalation={"enabled": True, "conditions": [CONDITION]}))

    def test_a_tool_id_alone_is_enough(self):
        """
        Agents read back from the server carry only the id.
        """
        agent = AgentSpec(**_spec(tools=["tool-id"], escalation={"enabled": True, "escalation_tool_id": "tool-id"}))
        assert agent.tools == ["tool-id"]

    def test_a_missing_tool_only_warns_when_reading_from_the_server(self, caplog):
        token = validation_context.set("list")
        try:
            with caplog.at_level(logging.WARNING):
                AgentSpec(**_spec(escalation={"enabled": True}))
        finally:
            validation_context.reset(token)
        assert any("escalation_tool" in r.message for r in caplog.records)


class TestStyles:
    @pytest.mark.parametrize(
        "style", [AgentStyle.DEFAULT, AgentStyle.REACT, AgentStyle.REACT_INTRINSIC, AgentStyle.REACT_CORE]
    )
    def test_supported_styles(self, style):
        agent = AgentSpec(**_spec(style=style, escalation=_escalation()))
        assert agent.escalation.enabled is True

    @pytest.mark.parametrize(
        "style", [AgentStyle.PLANNER, AgentStyle.CODE_ACT, AgentStyle.CUSTOM, AgentStyle.CUSTOMER_CARE]
    )
    def test_unsupported_styles_are_rejected(self, style):
        with pytest.raises(BadRequest, match="escalation is only supported"):
            AgentSpec(**_spec(style=style, escalation=_escalation()))

    def test_a_disabled_block_is_allowed_on_any_style(self):
        agent = AgentSpec(**_spec(style=AgentStyle.PLANNER, escalation=_escalation(enabled=False)))
        assert agent.escalation.enabled is False

    def test_unsupported_styles_only_warn_when_reading_from_the_server(self, caplog):
        token = validation_context.set("get")
        try:
            with caplog.at_level(logging.WARNING):
                AgentSpec(**_spec(style=AgentStyle.PLANNER, escalation=_escalation()))
        finally:
            validation_context.reset(token)
        assert any("escalation is only supported" in r.message for r in caplog.records)
