import pytest
from unittest.mock import Mock, patch

from ibm_watsonx_orchestrate_clients.tools.tool_client import ToolClient


@pytest.fixture
def client():
    c = ToolClient(base_url="https://test.example.com")
    c._get = Mock(return_value=[])
    return c


@pytest.fixture(autouse=True)
def no_active_workspace():
    with patch(
        "ibm_watsonx_orchestrate_clients.tools.tool_client.add_workspace_query_param",
        side_effect=lambda params: params,
    ):
        yield


class TestIncludeEscalation:
    def test_get_omits_include_escalation_by_default(self, client):
        client.get()
        client._get.assert_called_once_with("/tools?include=global")

    def test_get_with_include_escalation(self, client):
        client.get(include_escalation=True)
        client._get.assert_called_once_with("/tools?include=global&include_escalation=true")

    def test_get_drafts_by_names_omits_include_escalation_by_default(self, client):
        client.get_drafts_by_names(["a", "b"])
        client._get.assert_called_once_with("/tools?names=a&names=b&include=global")

    def test_get_drafts_by_names_with_include_escalation(self, client):
        client.get_drafts_by_names(["a"], include_escalation=True)
        client._get.assert_called_once_with("/tools?names=a&include=global&include_escalation=true")

    def test_get_draft_by_name_forwards_include_escalation(self, client):
        client.get_draft_by_name("a", include_escalation=True)
        client._get.assert_called_once_with("/tools?names=a&include=global&include_escalation=true")

    def test_get_drafts_by_ids_omits_include_escalation_by_default(self, client):
        client.get_drafts_by_ids(["1"])
        client._get.assert_called_once_with("/tools?ids=1&include=global")

    def test_get_drafts_by_ids_with_include_escalation(self, client):
        client.get_drafts_by_ids(["1", "2"], include_escalation=True)
        client._get.assert_called_once_with("/tools?ids=1&ids=2&include=global&include_escalation=true")
