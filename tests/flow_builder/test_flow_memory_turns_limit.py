"""
Unit tests for the agent_conversation_memory_turns_limit handling in Flow.__init__.
"""

from unittest.mock import patch

import pytest

from ibm_watsonx_orchestrate.flow_builder.flows import FlowFactory


@pytest.fixture(autouse=True)
def _no_tool_client():
    """Disable the tool client so no HTTP calls are made."""
    with patch(
        "ibm_watsonx_orchestrate.flow_builder.flows.flow.instantiate_client",
        return_value=None,
    ):
        yield


@pytest.mark.parametrize("limit", [0, 1, 10])
def test_int_memory_turns_limit_is_set_in_metadata(limit):
    a_flow = FlowFactory.create_flow(name="test_flow", agent_conversation_memory_turns_limit=limit)

    assert a_flow.metadata["agent_conversation_memory_turns_limit"] == limit
    assert a_flow.to_json()["metadata"]["agent_conversation_memory_turns_limit"] == limit


def test_memory_turns_limit_not_set_by_default():
    a_flow = FlowFactory.create_flow(name="test_flow")

    assert "agent_conversation_memory_turns_limit" not in a_flow.metadata


def test_non_int_memory_turns_limit_is_ignored():
    a_flow = FlowFactory.create_flow(name="test_flow", agent_conversation_memory_turns_limit="5")

    assert "agent_conversation_memory_turns_limit" not in a_flow.metadata
