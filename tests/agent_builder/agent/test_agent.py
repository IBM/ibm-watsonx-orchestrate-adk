import pytest
from pydantic_core import ValidationError
from unittest.mock import patch, mock_open, MagicMock
from ibm_watsonx_orchestrate.agent_builder.tools import tool
from ibm_watsonx_orchestrate.agent_builder.agents import Agent, SpecVersion, AgentKind, AgentStyle, AgentGuideline, CoordinationMode
from ibm_watsonx_orchestrate.agent_builder.agents.types import validation_context
from ibm_watsonx_orchestrate.utils.exceptions import BadRequest
from ibm_watsonx_orchestrate_clients.model_policies.model_policies_client import ModelPoliciesClient
from ibm_watsonx_orchestrate_clients.model_selection.model_selection_client import ModelSelectionClient
from ibm_watsonx_orchestrate_clients.models.models_client import ModelsClient
from ibm_watsonx_orchestrate_core.types.models.types import ModelListEntry
from cli.commands.models.test_models_controller import MockModelPoliciesClient, MockModelSelectionClient


class MockModelsClient():

    def __init__(self, list_response=None, get_draft_by_name_response=None, list_all_response=None):
        self.list_response = list_response or []
        self.get_draft_by_name_response = get_draft_by_name_response or []
        self.list_all_response = list_all_response or []
        self.base_url = 'http://localhost:4321'

    def list(self):
        return self.list_response

    def list_all(self):
        return self.list_all_response


MOCK_MODEL_LIST_RESPONSE = [
    ModelListEntry(
        name='watsonx/default/llm',
        description="123",
        is_default=True,
        recommended=True
    ),
    ModelListEntry(
        name='virtual/watsonx/xxx/yyy',
        description="456",
        is_custom=True,
    ),
    ModelListEntry(
        name='openai/gpt6',
        description="789",
        recommended=True,
        is_denied=True,
    )
]


def mock_instantiate_client(client: ModelsClient | ModelPoliciesClient | ModelSelectionClient, mock_models_client: MockModelsClient=None, mock_policies_client: MockModelPoliciesClient=None, mock_model_selection_client: MockModelSelectionClient=None) -> MockModelsClient | MockModelPoliciesClient | MockModelSelectionClient:
    if client == ModelsClient:
        if mock_models_client:
             return mock_models_client
        return MockModelsClient()
    if client == ModelPoliciesClient:
        if mock_policies_client:
            return mock_policies_client
        return MockModelPoliciesClient()
    if client == ModelSelectionClient:
        return mock_model_selection_client or MockModelSelectionClient()


@pytest.fixture()
def valid_native_agent_sample():
    return {
        "spec_version": SpecVersion.V1,
        "kind": AgentKind.NATIVE,
        "name": "test_native_agent",
        "description": "Test Object for native agent",
        "memory_enabled": True,
        "llm": "test_llm",
        "style": AgentStyle.REACT_CORE,
        "collaborators": [
            "test_agent_1",
            "test_agent_2"
        ],
        "tools": [
            "test_tool_1",
            "test_tool_2"
        ],
        "knowledge_base": [
            "test_base_1",
            "test_base_2"
        ],
        "guidelines": [
            {
                "display_name": "test_guideline_1",
                "condition": "test_condition_1",
                "action": "test_action_1",
                "tool": "test_tool_1"
            }
        ]
    }

@pytest.fixture()
def default_values():
    return {
        "kind": AgentKind.NATIVE,
        "memory_enabled": None,
        "llm": "groq/openai/gpt-oss-120b",
        "collaborators": [],
        "tools": [],
        "knowledge_base": [],
        "guidelines": []
    }

@pytest.fixture(params=['kind', 'spec_version', 'llm', 'style', 'collaborators', 'tools', 'knowledge_base', 'guidelines', 'memory_enabled'])
def native_agent_missing_optional_values(request, valid_native_agent_sample):
    native_spec_definition = valid_native_agent_sample
    native_spec_definition.pop(request.param, None)

    return {
        "missing" : request.param,
        "spec" : native_spec_definition
    }

@pytest.fixture(params=['name', 'description'])
def native_agent_missing_required_values(request, valid_native_agent_sample):
    native_spec_definition = valid_native_agent_sample
    native_spec_definition.pop(request.param, None)

    return {
        "missing" : request.param,
        "spec" : native_spec_definition
    }

@pytest.fixture()
def valid_agent_guideline():
    return {
        "display_name": "test_guideline_1",
        "condition": "test_condition_1",
        "action": "test_action_1",
        "tool": "test_tool_1"
    }

@pytest.fixture(params=['display_name', 'tool'])
def agent_guideline_missing_optional_values(request, valid_agent_guideline):
    guideline_spec_definition = valid_agent_guideline
    guideline_spec_definition.pop(request.param, None)

    return {
        "missing" : request.param,
        "spec" : guideline_spec_definition
    }

@pytest.fixture(params=['condition', 'action'])
def agent_guideline_missing_required_values(request, valid_agent_guideline):
    guideline_spec_definition = valid_agent_guideline
    guideline_spec_definition.pop(request.param, None)

    return {
        "missing" : request.param,
        "spec" : guideline_spec_definition
    }

class TestAgentInit:
    def test_valid_native_agent(self, valid_native_agent_sample):
        native_spec_definition = valid_native_agent_sample

        native_agent = Agent(
            spec_version = native_spec_definition["spec_version"],
            kind = native_spec_definition["kind"],
            name = native_spec_definition["name"],
            description = native_spec_definition["description"],
            memory_enabled = native_spec_definition["memory_enabled"],
            llm = native_spec_definition["llm"],
            style = native_spec_definition["style"],
            collaborators = native_spec_definition["collaborators"],
            tools = native_spec_definition["tools"],
            knowledge_base = native_spec_definition["knowledge_base"],
            guidelines=native_spec_definition["guidelines"]
            )
        
        assert native_agent.spec_version == native_spec_definition["spec_version"]
        assert native_agent.kind == native_spec_definition["kind"]
        assert native_agent.name == native_spec_definition["name"]
        assert native_agent.description == native_spec_definition["description"]
        assert native_agent.memory_enabled == native_spec_definition["memory_enabled"]
        assert native_agent.llm == native_spec_definition["llm"]
        assert native_agent.style == native_spec_definition["style"]
        assert native_agent.collaborators == native_spec_definition["collaborators"]
        assert native_agent.tools == native_spec_definition["tools"]
        assert native_agent.knowledge_base == native_spec_definition["knowledge_base"]
        assert native_agent.guidelines == [AgentGuideline.model_validate(native_spec_definition["guidelines"][0])]


    def test_native_agent_missing_optional_params(self, native_agent_missing_optional_values, default_values, monkeypatch):
        mock_models_client = MockModelsClient(
            list_all_response=MOCK_MODEL_LIST_RESPONSE
        )
        with patch("ibm_watsonx_orchestrate.agent_builder.agents.types.ModelsController") as mock_models_controller:
            mock_controller_instance = MagicMock()
            mock_controller_instance.formatted_list_all.return_value = MOCK_MODEL_LIST_RESPONSE
            mock_models_controller.return_value = mock_controller_instance
            agent_spec = native_agent_missing_optional_values["spec"]
            missing_value = native_agent_missing_optional_values["missing"]

            default_value = default_values.get(missing_value, None)

            native_agent = Agent(
                **agent_spec
                )

            for key in agent_spec:
                if key == missing_value:
                    assert getattr(native_agent, key) == default_value
                if key == "guidelines":
                    assert getattr(native_agent, key) == [AgentGuideline.model_validate(agent_spec.get(key)[0])]
                else:
                    assert getattr(native_agent, key) == agent_spec.get(key)

    def test_native_agent_missing_required_params(self, native_agent_missing_required_values):
        agent_spec = native_agent_missing_required_values["spec"]

        with pytest.raises(ValidationError) as e:
            _ = Agent(**agent_spec)

class TestAgentString:
    def test_native_agent_to_string(self, valid_native_agent_sample, capsys):
        native_spec_definition = valid_native_agent_sample

        native_agent = Agent(
            spec_version = native_spec_definition["spec_version"],
            kind = native_spec_definition["kind"],
            name = native_spec_definition["name"],
            description = native_spec_definition["description"],
            llm = native_spec_definition["llm"],
            style = native_spec_definition["style"],
            collaborators = native_spec_definition["collaborators"],
            tools = native_spec_definition["tools"],
            knowledge_base = native_spec_definition["knowledge_base"]
            )

        print(native_agent)

        captured = capsys.readouterr()

        assert f"Agent(name='{native_spec_definition['name']}', description='{native_spec_definition['description']}')" in captured.out

class TestAgentFromSpec:
    def test_native_agent_from_spec_yaml(self, valid_native_agent_sample):
        with patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.yaml_safe_load") as mock_loader, \
            patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.safe_open", mock_open()) as mock_file:
            native_spec_definition = valid_native_agent_sample
            mock_loader.return_value = native_spec_definition
            
            native_agent = Agent.from_spec("test_file.yml")

            mock_file.assert_called_with("test_file.yml", "r")
            mock_loader.assert_called_once()

            assert native_agent.spec_version == native_spec_definition["spec_version"]
            assert native_agent.kind == native_spec_definition["kind"]
            assert native_agent.name == native_spec_definition["name"]
            assert native_agent.description == native_spec_definition["description"]
            assert native_agent.memory_enabled == native_spec_definition["memory_enabled"]
            assert native_agent.llm == native_spec_definition["llm"]
            assert native_agent.style == native_spec_definition["style"]
            assert native_agent.collaborators == native_spec_definition["collaborators"]
            assert native_agent.tools == native_spec_definition["tools"]
            assert native_agent.knowledge_base == native_spec_definition["knowledge_base"]

    def test_native_agent_from_spec_json(self, valid_native_agent_sample):
        with patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.json.load") as mock_loader, \
            patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.safe_open", mock_open()) as mock_file:
            native_spec_definition = valid_native_agent_sample
            mock_loader.return_value = native_spec_definition
            
            native_agent = Agent.from_spec("test_file.json")

            mock_file.assert_called_with("test_file.json", "r")
            mock_loader.assert_called_once()

            assert native_agent.spec_version == native_spec_definition["spec_version"]
            assert native_agent.kind == native_spec_definition["kind"]
            assert native_agent.name == native_spec_definition["name"]
            assert native_agent.description == native_spec_definition["description"]
            assert native_agent.memory_enabled == native_spec_definition["memory_enabled"]
            assert native_agent.llm == native_spec_definition["llm"]
            assert native_agent.style == native_spec_definition["style"]
            assert native_agent.collaborators == native_spec_definition["collaborators"]
            assert native_agent.tools == native_spec_definition["tools"]
            assert native_agent.knowledge_base == native_spec_definition["knowledge_base"]

    def test_native_agent_from_spec_invalid_file_extention(self):
       with patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.safe_open", mock_open()) as mock_file:
           with pytest.raises(BadRequest) as e:
                Agent.from_spec("test_file.test")

                assert "file must end in .json, .yaml, or .yml" in str(e)

    def test_native_agent_from_spec_no_spec_version(self, valid_native_agent_sample):
        with patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.yaml_safe_load") as mock_loader, \
            patch("ibm_watsonx_orchestrate.agent_builder.agents.agent.safe_open", mock_open()) as mock_file:
            native_spec_definition = valid_native_agent_sample
            native_spec_definition.pop("spec_version", None)
            mock_loader.return_value = native_spec_definition
            
            with pytest.raises(BadRequest) as e:
                Agent.from_spec("test_file.yml")

                mock_file.assert_called_with("test_file.yml", "r")
                mock_loader.assert_called_once()

                assert "Field 'spec_version' not provided. Please ensure provided spec conforms to a valid spec format" in str(e)

class TestAgentGuidelineInit:
    def test_valid_guideline_init(self, valid_agent_guideline):
        guideline_spec_definition = valid_agent_guideline

        guideline = AgentGuideline(
            display_name=guideline_spec_definition.get("display_name"),
            condition=guideline_spec_definition.get("condition"),
            action=guideline_spec_definition.get("action"),
            tool=guideline_spec_definition.get("tool")
        )
        
        assert guideline.display_name == guideline_spec_definition["display_name"]
        assert guideline.condition == guideline_spec_definition["condition"]
        assert guideline.action == guideline_spec_definition["action"]
        assert guideline.tool == guideline_spec_definition["tool"]
    
    def test_valid_guideline_init_python_tool(self, valid_agent_guideline):
        guideline_spec_definition = valid_agent_guideline

        @tool(name=guideline_spec_definition.get("tool") ,description="test tool")
        def test_tool():
            return None

        guideline = AgentGuideline(
            display_name=guideline_spec_definition.get("display_name"),
            condition=guideline_spec_definition.get("condition"),
            action=guideline_spec_definition.get("action"),
            tool=test_tool
        )
        
        assert guideline.display_name == guideline_spec_definition["display_name"]
        assert guideline.condition == guideline_spec_definition["condition"]
        assert guideline.action == guideline_spec_definition["action"]
        assert guideline.tool == guideline_spec_definition["tool"]


    def test_guideline_missing_optional_params(self, agent_guideline_missing_optional_values):
        guideline_spec = agent_guideline_missing_optional_values["spec"]
        missing_value = agent_guideline_missing_optional_values["missing"]

        guideline = AgentGuideline(
            **guideline_spec
            )

        for key in guideline_spec:
            if key == missing_value:
                assert getattr(guideline, key) is None
            else:
                assert getattr(guideline, key) == guideline_spec.get(key)

    def test_guideline_missing_required_params(self, agent_guideline_missing_required_values):
        guideline_spec = agent_guideline_missing_required_values["spec"]

        with pytest.raises(ValidationError) as e:
            _ = AgentGuideline(**guideline_spec)


class TestCoordinationMode:
    """Tests for the coordination field on AgentSpec and its validation rules.

    'parallel' is the only valid value. Omitting the field means sequential
    (the default) — there is no 'sequential' enum member to set explicitly.
    """

    BASE_SPEC = {
        "spec_version": SpecVersion.V1,
        "kind": AgentKind.NATIVE,
        "name": "coord_test_agent",
        "description": "Agent used for coordination tests",
        "llm": "test_llm",
    }

    def test_coordination_parallel_with_collaborators_passes(self):
        agent = Agent(
            **self.BASE_SPEC,
            coordination=CoordinationMode.PARALLEL,
            collaborators=["agent_a", "agent_b"],
        )
        assert agent.coordination == CoordinationMode.PARALLEL
        assert agent.collaborators == ["agent_a", "agent_b"]

    def test_coordination_parallel_string_value_with_collaborators_passes(self):
        """Raw string 'parallel' (as loaded from YAML) must be accepted."""
        agent = Agent(
            **self.BASE_SPEC,
            coordination="parallel",
            collaborators=["agent_a"],
        )
        assert agent.coordination == CoordinationMode.PARALLEL

    def test_coordination_parallel_without_collaborators_raises(self):
        with pytest.raises(BadRequest, match="at least one collaborator"):
            Agent(
                **self.BASE_SPEC,
                coordination=CoordinationMode.PARALLEL,
                collaborators=[],
            )

    def test_coordination_parallel_none_collaborators_raises(self):
        """collaborators=None must also be treated as empty for parallel coordination."""
        with pytest.raises(BadRequest, match="at least one collaborator"):
            Agent(
                **self.BASE_SPEC,
                coordination="parallel",
                collaborators=None,
            )

    def test_coordination_omitted_is_valid(self):
        """Omitting coordination entirely is always valid (defaults to sequential)."""
        agent = Agent(**self.BASE_SPEC)
        assert agent.coordination is None

    def test_coordination_omitted_with_no_collaborators_is_valid(self):
        """Sequential (default) imposes no constraint on collaborators."""
        agent = Agent(**self.BASE_SPEC, collaborators=[])
        assert agent.coordination is None

    def test_coordination_serialised_in_spec(self):
        agent = Agent(
            **self.BASE_SPEC,
            coordination=CoordinationMode.PARALLEL,
            collaborators=["agent_x"],
        )
        dumped = agent.model_dump(mode="json", exclude_none=True)
        assert dumped["coordination"] == "parallel"

    def test_coordination_invalid_value_raises(self):
        """Any value other than 'parallel' must be rejected."""
        with pytest.raises(BadRequest, match="only supported value is 'parallel'"):
            Agent(
                **self.BASE_SPEC,
                coordination="sequential",
                collaborators=["agent_a"],
            )

    def test_coordination_unknown_value_raises(self):
        with pytest.raises(BadRequest, match="only supported value is 'parallel'"):
            Agent(
                **self.BASE_SPEC,
                coordination="round_robin",
                collaborators=["agent_a"],
            )

    def test_max_collaborators_exceeded_raises(self):
        """More than 10 collaborators should raise a BadRequest."""
        collaborators = [f"agent_{i}" for i in range(11)]
        with pytest.raises(BadRequest, match="maximum of 10 direct collaborators"):
            Agent(
                **self.BASE_SPEC,
                collaborators=collaborators,
            )

    def test_max_collaborators_up_to_10_passes(self):
        """Up to 10 collaborators should pass validation."""
        collaborators = [f"agent_{i}" for i in range(10)]
        agent = Agent(
            **self.BASE_SPEC,
            collaborators=collaborators,
        )
        assert len(agent.collaborators) == 10

    def test_max_collaborators_exceeded_warns_in_list_context(self, caplog):
        """More than 10 collaborators should not raise during list/get — only warn."""
        import logging
        collaborators = [f"agent_{i}" for i in range(13)]
        token = validation_context.set("list")
        try:
            with caplog.at_level(logging.WARNING):
                agent = Agent(
                    **self.BASE_SPEC,
                    collaborators=collaborators,
                )
        finally:
            validation_context.reset(token)

        assert len(agent.collaborators) == 13
        assert any("13 collaborators" in r.message for r in caplog.records)

    def test_max_collaborators_exceeded_warns_in_import_context(self, caplog):
        """More than 10 collaborators should not raise during import — only warn."""
        import logging
        collaborators = [f"agent_{i}" for i in range(11)]
        token = validation_context.set("import")
        try:
            with caplog.at_level(logging.WARNING):
                agent = Agent(
                    **self.BASE_SPEC,
                    collaborators=collaborators,
                )
        finally:
            validation_context.reset(token)

        assert len(agent.collaborators) == 11
        assert any("11 collaborators" in r.message for r in caplog.records)
        assert any("exceeds the maximum of 10" in r.message for r in caplog.records)

    def test_max_collaborators_env_var_override(self, monkeypatch):
        """Setting WO_MAX_COLLABORATORS overrides the threshold."""
        monkeypatch.setenv("WO_MAX_COLLABORATORS", "15")
        collaborators = [f"agent_{i}" for i in range(15)]
        agent = Agent(
            **self.BASE_SPEC,
            collaborators=collaborators,
        )
        assert len(agent.collaborators) == 15

        # 16 should raise BadRequest outside lenient context
        with pytest.raises(BadRequest, match="maximum of 15 direct collaborators"):
            Agent(
                **self.BASE_SPEC,
                collaborators=[f"agent_{i}" for i in range(16)],
            )

    def test_max_collaborators_env_var_disabled(self, monkeypatch):
        """Setting WO_MAX_COLLABORATORS to 0, 'none', or 'unlimited' disables enforcement."""
        monkeypatch.setenv("WO_MAX_COLLABORATORS", "0")
        collaborators = [f"agent_{i}" for i in range(25)]
        agent = Agent(
            **self.BASE_SPEC,
            collaborators=collaborators,
        )
        assert len(agent.collaborators) == 25

        monkeypatch.setenv("WO_MAX_COLLABORATORS", "unlimited")
        agent2 = Agent(
            **self.BASE_SPEC,
            collaborators=collaborators,
        )
        assert len(agent2.collaborators) == 25

    def test_max_collaborators_invalid_env_var_fallback(self, monkeypatch, caplog):
        """Invalid non-integer WO_MAX_COLLABORATORS falls back to default 10 and warns."""
        import logging
        monkeypatch.setenv("WO_MAX_COLLABORATORS", "invalid_number")
        with caplog.at_level(logging.WARNING):
            with pytest.raises(BadRequest, match="maximum of 10 direct collaborators"):
                Agent(
                    **self.BASE_SPEC,
                    collaborators=[f"agent_{i}" for i in range(11)],
                )
        assert any("Invalid value 'invalid_number'" in r.message for r in caplog.records)
