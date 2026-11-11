from ibm_watsonx_orchestrate.cli.commands.agents import agents_command
from ibm_watsonx_orchestrate.agent_builder.agents import AgentKind, AgentStyle, CoordinationMode, ExternalAgentAuthScheme, AgentProvider
from unittest.mock import patch

class TestAgentImport:
    def test_agent_import(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.import_agent") as import_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock, \
             patch("os.path.exists", return_value=True):
            agents_command.agent_import(file="test.yaml")
            import_mock.assert_called_once_with(
                file="test.yaml",
                app_id=None,
                custom_agent_file_path=None,
                custom_agent_config_file=None
            )
            publish_mock.assert_called_once()
    
    def test_agent_import_no_file(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.import_agent") as import_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock:
            try:
                agents_command.agent_import(file=None)
                assert False, "Expected ValueError to be raised"
            except ValueError as e:
                assert "Either --file or --package-root is required" in str(e)

class TestAgentCreate:
    def test_create_native_agent(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.generate_agent_spec") as generate_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock:
            agents_command.agent_create(
                name="test",
                kind=AgentKind.NATIVE,
                description="test_agent",
                instructions="test_agent",
                title="test",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config='{}',
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.REACT_CORE,
                custom_join_tool=None,
                structured_output=None,
                collaborators=[],
                tools=[],
                knowledge_base=[],
                tags=None, 
                chat_params='{}', 
                config='{}', 
                nickname=None, 
                app_id=None,
                output_file="test.yaml",
                context_access_enabled=True,
                context_variables=None,
                )
            generate_mock.assert_called_once_with(
                name="test",
                kind=AgentKind.NATIVE,
                description="test_agent",
                instructions="test_agent",
                title="test",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config={},
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.REACT_CORE,
                coordination=None,
                custom_join_tool=None,
                structured_output=None,
                collaborators=[],
                tools=[],
                knowledge_base=[],
                tags=None,
                chat_params={},
                config={},
                nickname=None,
                app_id=None,
                output_file="test.yaml",
                context_access_enabled=True,
                context_variables=None,
                custom_agent_file_path=None,
                custom_agent_config_file=None,
                custom_agents_metadata=None,
            )
            publish_mock.assert_called_once()

    def test_create_external_agent_control_plane_only(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.generate_agent_spec") as generate_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock:
            agents_command.agent_create(
                name="test_ext",
                kind=AgentKind.EXTERNAL,
                description="test_ext_agent",
                api_url="https://api.example.com",
                llm="test_llm",
                control_plane_only=True,
            )
            generate_mock.assert_called_once()
            call_kwargs = generate_mock.call_args[1]
            assert call_kwargs["config"] == {"control_plane_only": True}
            publish_mock.assert_called_once()

    def test_create_native_agent_planner(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.generate_agent_spec") as generate_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock:
            agents_command.agent_create(
                name="test",
                kind=AgentKind.NATIVE,
                description="test_agent",
                instructions="test_agent",
                title="test",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config='{}',
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.PLANNER,
                custom_join_tool='test_join_tool',
                structured_output='{"type": "object", "additionalProperties": false, "properties": {}}',
                collaborators=[],
                tools=[],
                knowledge_base=[],
                tags=None, 
                chat_params='{}', 
                config='{}', 
                nickname=None, 
                app_id=None,
                output_file="test.yaml",
                context_access_enabled=True,
                context_variables=None,
                )
            generate_mock.assert_called_once_with(
                name="test",
                kind=AgentKind.NATIVE,
                description="test_agent",
                instructions="test_agent",
                title="test",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config={},
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.PLANNER,
                coordination=None,
                custom_join_tool='test_join_tool',
                structured_output={"type": "object", "additionalProperties": False, "properties": {}},
                collaborators=[],
                tools=[],
                knowledge_base=[],
                tags=None,
                chat_params={},
                config={},
                nickname=None,
                app_id=None,
                output_file="test.yaml",
                context_access_enabled=True,
                context_variables=None,
                custom_agent_file_path=None,
                custom_agent_config_file=None,
                custom_agents_metadata=None,
            )
            publish_mock.assert_called_once()

    def test_create_native_agent_with_coordination(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.generate_agent_spec") as generate_mock, \
             patch("ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.publish_or_update_agents") as publish_mock:
            agents_command.agent_create(
                name="coordinator_agent",
                kind=AgentKind.NATIVE,
                description="test coordinator agent",
                instructions="delegate tasks",
                title="coordinator",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config='{}',
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.REACT_CORE,
                coordination=CoordinationMode.PARALLEL,
                custom_join_tool=None,
                structured_output=None,
                collaborators=["worker_1", "worker_2"],
                tools=[],
                knowledge_base=[],
                tags=None,
                chat_params='{}',
                config='{}',
                nickname=None,
                app_id=None,
                output_file="coordinator.yaml",
                context_access_enabled=True,
                context_variables=None,
            )
            generate_mock.assert_called_once_with(
                name="coordinator_agent",
                kind=AgentKind.NATIVE,
                description="test coordinator agent",
                instructions="delegate tasks",
                title="coordinator",
                api_url=None,
                auth_scheme=ExternalAgentAuthScheme.API_KEY,
                auth_config={},
                provider=AgentProvider.EXT_CHAT,
                llm="test_llm",
                style=AgentStyle.REACT_CORE,
                coordination=CoordinationMode.PARALLEL,
                custom_join_tool=None,
                structured_output=None,
                collaborators=["worker_1", "worker_2"],
                tools=[],
                knowledge_base=[],
                tags=None,
                chat_params={},
                config={},
                nickname=None,
                app_id=None,
                output_file="coordinator.yaml",
                context_access_enabled=True,
                context_variables=None,
                custom_agent_file_path=None,
                custom_agent_config_file=None,
                custom_agents_metadata=None,
            )
            publish_mock.assert_called_once()


class TestAgentList:
    def test_agent_list_agents_non_verbose(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.list_agents"
        ) as mock:
            agents_command.list_agents()

            mock.assert_called_once_with(
                kind=None,
                verbose=False
            )

    def test_agent_list_agents_verbose(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.list_agents"
        ) as mock:
            agents_command.list_agents(verbose=True)

            mock.assert_called_once_with(
                kind=None,
                verbose=True
            )

class TestAgentDelete:
    def test_agent_remove_native_agent(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.remove_agent"
        ) as mock:
            agents_command.remove_agent(
                name="test_native_agent",
                kind=AgentKind.NATIVE,
            )

            mock.assert_called_once_with(
                name="test_native_agent",
                kind=AgentKind.NATIVE,
            )

class TestAgentExport:
    def test_agent_export(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.export_agent"
        ) as mock:
            agents_command.export_agent(
                name="test_native_agent",
                kind=AgentKind.NATIVE,
                output_file="test_output.zip"
            )

            mock.assert_called_once_with(
                name="test_native_agent",
                kind=AgentKind.NATIVE,
                output_path="test_output.zip",
                agent_only_flag=False
            )

class TestAgentDeploy:
    def test_agent_deploy(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.deploy_agent"
        ) as mock:
            agents_command.deploy_agent(name="test_native_agent")

            mock.assert_called_once_with(name="test_native_agent")

class TestAgentEscalationPrompt:
    def test_escalation_prompt(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.show_escalation_prompt"
        ) as mock:
            agents_command.escalation_prompt(name="test_native_agent")

            mock.assert_called_once_with(name="test_native_agent", show_default=False)

    def test_escalation_prompt_default(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.show_escalation_prompt"
        ) as mock:
            agents_command.escalation_prompt(name="test_native_agent", default=True)

            mock.assert_called_once_with(name="test_native_agent", show_default=True)

class TestAgentUndeploy:
    def test_agent_deploy(self):
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.agents.agents_controller.AgentsController.undeploy_agent"
        ) as mock:
            agents_command.undeploy_agent(name="test_native_agent")

            mock.assert_called_once_with(name="test_native_agent")
