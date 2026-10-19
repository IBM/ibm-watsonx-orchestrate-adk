from ibm_watsonx_orchestrate.cli.commands.tools import tools_command
from unittest.mock import patch

from ibm_watsonx_orchestrate.cli.commands.tools.tools_controller import ToolKind


def test_tool_import_call_no_params():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind=None)
        mock.assert_called_once_with(
            kind=None,
            file=None,
            app_id=None,
            requirements_file=None,
            package_root=None,
            name=None,
            save_flow_json=None,
        )


def test_tool_import_call_python():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind="python", file="test_file", requirements_file="tests/cli/resources/python_samples/requirements.txt")
        mock.assert_called_once_with(
            kind="python",
            file="test_file",
            app_id=None,
            requirements_file="tests/cli/resources/python_samples/requirements.txt",
            package_root=None,
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_openapi():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind="openapi", file="test_file")
        mock.assert_called_once_with(
            kind="openapi",
            file="test_file",
            app_id=None,
            requirements_file=None,
            package_root=None,
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_flow():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind="flow", file="test_file")
        mock.assert_called_once_with(
            kind="flow",
            file="test_file",
            app_id=None,
            requirements_file=None,
            package_root=None,
            name=None,
            save_flow_json=None,
        )

# def test_tool_import_call_skill():
#     with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.tools_controller.import_tool") as mock:
#         tools_command.tool_import(
#             kind="skill",
#             skillset_id="fake_skill_set_id",
#             skill_id="fake_skill_id",
#             skill_operation_path="fake_path",
#             app_id=None
#         )
#         mock.assert_called_once_with(
#             kind="skill",
#             file=None,
#             skillset_id="fake_skill_set_id",
#             skill_id="fake_skill_id",
#             skill_operation_path="fake_path",
#             app_id=None
#         )

def test_tool_import_call_langflow_with_file():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind="langflow", file="test_file.json", requirements_file="tests/cli/resources/langflow_samples/requirements.txt")
        mock.assert_called_once_with(
            kind="langflow",
            file="test_file.json",
            app_id=None,
            requirements_file="tests/cli/resources/langflow_samples/requirements.txt",
            package_root=None,
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_langflow_with_name():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock,\
        patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.resolve_file") as file_resolver:
        file_resolver.return_value = "test_file.json"
        tools_command.tool_import(kind="langflow",name="test_flow")
        mock.assert_called_once_with(
            kind="langflow",
            file="test_file.json",
            app_id=None,
            requirements_file=None,
            package_root=None,
            name="test_flow",
            save_flow_json=None,
        )

def test_tool_remove():
    with patch(
        "ibm_watsonx_orchestrate.cli.commands.tools.tools_controller.ToolsController.remove_tool"
    ) as mock:
        tools_command.remove_tool(
            name="test_tool",
        )

        mock.assert_called_once_with(
            name="test_tool",
        )

def test_list_tools_non_verbose():
    with patch(
        "ibm_watsonx_orchestrate.cli.commands.tools.tools_controller.ToolsController.list_tools"
    ) as mock:
        tools_command.list_tools()

        mock.assert_called_once_with(
            verbose=False,
            include_escalation=False
        )

def testlist_tools_verbose():
    with patch(
        "ibm_watsonx_orchestrate.cli.commands.tools.tools_controller.ToolsController.list_tools"
    ) as mock:
        tools_command.list_tools(verbose=True)

        mock.assert_called_once_with(
            verbose=True,
            include_escalation=False
        )

def test_list_tools_include_escalation():
    with patch(
        "ibm_watsonx_orchestrate.cli.commands.tools.tools_controller.ToolsController.list_tools"
    ) as mock:
        tools_command.list_tools(include_escalation=True)

        mock.assert_called_once_with(
            verbose=False,
            include_escalation=True
        )

def test_tool_import_call_python_with_package_root():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind=ToolKind.python, file="test_file",
                                  requirements_file="tests/cli/resources/python_samples/requirements.txt",
                                  package_root="tests/cli/resources/python_samples")

        mock.assert_called_once_with(
            kind="python",
            file="test_file",
            app_id=None,
            requirements_file="tests/cli/resources/python_samples/requirements.txt",
            package_root="tests/cli/resources/python_samples",
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_python_with_package_root_as_empty_string():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind=ToolKind.python, file="test_file",
                                  requirements_file="tests/cli/resources/python_samples/requirements.txt",
                                  package_root="")

        mock.assert_called_once_with(
            kind="python",
            file="test_file",
            app_id=None,
            requirements_file="tests/cli/resources/python_samples/requirements.txt",
            package_root="",
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_python_with_package_root_as_whitespace():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind=ToolKind.python, file="test_file",
                                  requirements_file="tests/cli/resources/python_samples/requirements.txt",
                                  package_root="    ")

        mock.assert_called_once_with(
            kind="python",
            file="test_file",
            app_id=None,
            requirements_file="tests/cli/resources/python_samples/requirements.txt",
            package_root="    ",
            name=None,
            save_flow_json=None,
        )

def test_tool_import_call_python_with_package_root_includes_whitespace_at_start_and_end():
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.import_tool") as mock:
        tools_command.tool_import(kind=ToolKind.python, file="test_file",
                                  requirements_file="tests/cli/resources/python_samples/requirements.txt",
                                  package_root="  tests/cli/resources/python_samples  ")

        mock.assert_called_once_with(
            kind="python",
            file="test_file",
            app_id=None,
            requirements_file="tests/cli/resources/python_samples/requirements.txt",
            package_root="  tests/cli/resources/python_samples  ",
            name=None,
            save_flow_json=None,
        )

def test_tool_export_call():
    mock_tool_name = "test_tool"
    mock_output_file = "test_output_file"
    with patch("ibm_watsonx_orchestrate.cli.commands.tools.tools_command.ToolsController.export_tool") as mock:
        tools_command.tool_export(
            name=mock_tool_name,
            output_file=mock_output_file
        )

        mock.assert_called_once_with(
            name=mock_tool_name,
            output_path=mock_output_file
        )