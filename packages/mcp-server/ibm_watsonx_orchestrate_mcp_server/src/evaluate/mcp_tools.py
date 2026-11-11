from pathlib import Path

from ibm_watsonx_orchestrate_clients.common.base_client import BaseWXOClient
from ibm_watsonx_orchestrate_clients.common.utils import instantiate_client
from ibm_watsonx_orchestrate_mcp_server.utils.common import silent_call
from ibm_watsonx_orchestrate_mcp_server.utils.files.files import get_working_directory_path


def upload_test_case(agent_id: str, file_path: str) -> dict:
    """
    Upload a test case to the evaluation service for the specified agent.

    The test case is read from a JSON file and sent as a multipart/form-data
    file to POST /v1/orchestrate/agent/{agent_id}/test_case/v2.

    Args:
        agent_id (str): UUID of the agent the test case belongs to.
        file_path (str): Path to the JSON file containing the test case definition.

    Returns:
        dict: The response body returned by the evaluation service.
    """
    resolved_path = Path(file_path).resolve()
    get_working_directory_path(str(resolved_path))  # raises if outside sandbox

    with resolved_path.open("rb") as f:
        json_bytes = f.read()

    files = {"file": (resolved_path.name, json_bytes, "application/json")}

    client = instantiate_client(BaseWXOClient)

    return silent_call(
        fn=client._post_form_data,
        path=f"/agent/{agent_id}/test_case/v2",
        files=files,
    )


__tools__ = [upload_test_case]
