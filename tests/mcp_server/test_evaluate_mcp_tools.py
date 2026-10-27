import json
import pytest
from unittest.mock import patch, MagicMock

from ibm_watsonx_orchestrate_mcp_server.src.evaluate.mcp_tools import (
    upload_test_case,
    __tools__,
)

MODULE = "ibm_watsonx_orchestrate_mcp_server.src.evaluate.mcp_tools"

TEST_CASE = {"name": "my test", "starting_sentence": "hello"}
AGENT_ID = "agent-123"


@pytest.fixture
def test_case_file(tmp_path):
    """A real JSON file on disk containing TEST_CASE."""
    f = tmp_path / "test_case.json"
    f.write_text(json.dumps(TEST_CASE))
    return f


@pytest.fixture
def mock_client():
    return MagicMock()


class TestUploadTestCase:
    def test_posts_to_correct_path(self, test_case_file, mock_client):
        with patch(f"{MODULE}.get_working_directory_path"), \
             patch(f"{MODULE}.instantiate_client", return_value=mock_client), \
             patch(f"{MODULE}.silent_call", side_effect=lambda fn, **kwargs: fn(**kwargs)):
            upload_test_case(agent_id=AGENT_ID, file_path=str(test_case_file))

        mock_client._post_form_data.assert_called_once()
        _, call_kwargs = mock_client._post_form_data.call_args
        assert call_kwargs["path"] == f"/agent/{AGENT_ID}/test_case/v2"

    def test_outside_working_directory_raises(self, test_case_file, mock_client):
        with patch(f"{MODULE}.get_working_directory_path", side_effect=Exception("outside working directory")):
            with pytest.raises(Exception, match="outside working directory"):
                upload_test_case(agent_id=AGENT_ID, file_path="/etc/passwd")


class TestToolsExport:
    def test_tools_export(self):
        assert __tools__ == [upload_test_case]
