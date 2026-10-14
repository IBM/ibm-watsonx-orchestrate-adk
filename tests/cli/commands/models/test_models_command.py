from ibm_watsonx_orchestrate_core.types.models.types import CapabilityType
import pytest
from typer.testing import CliRunner
from unittest.mock import patch

from ibm_watsonx_orchestrate.cli.commands.models import models_command
from ibm_watsonx_orchestrate.cli.commands.models.models_command import models_app
from ibm_watsonx_orchestrate.agent_builder.models.types import ModelType

class TestModelList:
    def test_model_list(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.list_models") as list_models_mock:
            models_command.model_list()
            list_models_mock.assert_called_once_with(
                print_raw=False, show_all_models=False
            )

    def test_model_list_show_all(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.list_models") as list_models_mock:
            models_command.model_list(show_all_models=True)
            list_models_mock.assert_called_once_with(
                print_raw=False, show_all_models=True
            )
    
    def test_model_list_print_raw(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.list_models") as list_models_mock:
            models_command.model_list(print_raw=True)
            list_models_mock.assert_called_once_with(
                print_raw=True, show_all_models=False
            )

class TestModelsImport:
    def test_models_import(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.import_model") as import_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models") as publish_mock:
            import_model_mock.return_value = ["Model"]

            models_command.models_import(
                file="test.yaml",
                app_id="test_app_id"
            )
            import_model_mock.assert_called_once_with(
                file="test.yaml",
                app_id="test_app_id"
            )
            publish_mock.assert_called_once_with(
                model="Model",
                skip_validation=False
            )
    
    def test_models_import_skip_validation(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.import_model") as import_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models") as publish_mock:
            import_model_mock.return_value = ["Model"]

            models_command.models_import(
                file="test.yaml",
                app_id="test_app_id",
                skip_validation=True
            )
            import_model_mock.assert_called_once_with(
                file="test.yaml",
                app_id="test_app_id"
            )
            publish_mock.assert_called_once_with(
                model="Model",
                skip_validation=True
            )

class TestModelsExport:
    def test_models_export(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.export_model") as export_model_mock:
            models_command.models_export(
                name="virtual-model/test",
                output_path="test_output.zip"
            )

            export_model_mock.assert_called_once_with(
                name="virtual-model/test",
                output_path="test_output.zip"
            )

class TestModelsAdd:
    def test_models_add(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.create_model") as create_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models") as publish_mock:
            create_model_mock.return_value = "Model"

            models_command.models_add(
                name="test_name",
                description="test_description",
                display_name="test_display_name",
                provider_config="{}",
                app_id="test_app_id",
                type=ModelType.CHAT,
                capabilities=["json_output", "image_input"]
            )
            create_model_mock.assert_called_once_with(
                name="test_name",
                description="test_description",
                display_name="test_display_name",
                provider_config_dict={},
                app_id="test_app_id",
                model_type=ModelType.CHAT,
                capabilities=["json_output", "image_input"]
            )
            publish_mock.assert_called_once_with(
                model="Model",
                skip_validation=False
            )
    
    def test_models_add_skip_validation(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.create_model") as create_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models") as publish_mock:
            create_model_mock.return_value = "Model"

            models_command.models_add(
                name="test_name",
                description="test_description",
                display_name="test_display_name",
                provider_config="{}",
                app_id="test_app_id",
                type=ModelType.CHAT,
                skip_validation=True
            )
            create_model_mock.assert_called_once_with(
                name="test_name",
                description="test_description",
                display_name="test_display_name",
                provider_config_dict={},
                app_id="test_app_id",
                model_type=ModelType.CHAT,
                capabilities=None
            )
            publish_mock.assert_called_once_with(
                model="Model",
                skip_validation=True
            )
    
    def test_models_add_invalid_provider_config(self, caplog):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.create_model") as create_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models") as publish_mock:
            create_model_mock.return_value = "Model"

            with pytest.raises(SystemExit):
                models_command.models_add(
                    name="test_name",
                    description="test_description",
                    display_name="test_display_name",
                    provider_config="test",
                    app_id="test_app_id",
                    type=ModelType.CHAT
                )

            captured = caplog.text

            assert f"Failed to parse provider config. 'test' is not valid json" in captured

            create_model_mock.assert_not_called()
            publish_mock.assert_not_called()

class TestModelsAddCliRunner:
    """CliRunner tests that exercise Typer's enum validation for --capabilities / -c."""

    runner = CliRunner()

    def test_models_add_invalid_capability_rejected(self):
        """Passing an unknown capability value must produce a non-zero exit code."""
        result = self.runner.invoke(
            models_app,
            [
                "add",
                "--name", "openai/gpt-4o",
                "-c", "bogus",
            ],
        )
        assert result.exit_code != 0

    def test_models_add_valid_capabilities_accepted(self):
        """Passing two valid capability values via -c must succeed (exit 0)."""
        with patch(
            "ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.create_model"
        ) as create_mock, patch(
            "ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_models"
        ) as publish_mock:
            create_mock.return_value = "Model"

            result = self.runner.invoke(
                models_app,
                [
                    "add",
                    "--name", "openai/gpt-4o",
                    "-c", "json_output",
                    "-c", "image_input",
                ],
            )

        assert result.exit_code == 0, result.output
        create_mock.assert_called_once_with(
            name="openai/gpt-4o",
            description=None,
            display_name=None,
            provider_config_dict={},
            model_type=ModelType.CHAT,
            app_id=None,
            capabilities=[CapabilityType.json_output, CapabilityType.image_input],
        )
        publish_mock.assert_called_once_with(model="Model", skip_validation=False)


class TestModelsRemove:
    def test_models_remove(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.remove_model") as remove_model_mock:

            models_command.models_remove(
                name="test_name",
            )
            remove_model_mock.assert_called_once_with(
                name="test_name",
            )

class TestModelsValidate:
    def test_models_validate(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.validate_model") as validate_model_mock:

            models_command.models_validate(
                name="test_name",
            )
            validate_model_mock.assert_called_once_with(
                name="test_name",
                verbose=False
            )
    
    def test_models_validate_verbose(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.validate_model") as validate_model_mock:

            models_command.models_validate(
                name="test_name",
                verbose=True
            )
            validate_model_mock.assert_called_once_with(
                name="test_name",
                verbose=True
            )

class TestModelsPolicyImport:
    def test_models_policy_import(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.import_model_policy") as import_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_model_policies") as publish_mock:
            import_model_mock.return_value = ["Policy"]

            models_command.models_policy_import(
                file="test.yaml",
            )
            import_model_mock.assert_called_once_with(
                file="test.yaml",
            )
            publish_mock.assert_called_once_with(
                policy="Policy"
            )

class TestModelsPolicyExport:
    def test_models_policy_export(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.export_model_policy") as export_model_policy_mock:

            models_command.models_policy_export(
                name="test_name",
                output_path="test_output.zip"
            )

            export_model_policy_mock.assert_called_once_with(
                name="test_name",
                output_path="test_output.zip"
            )

class TestModelsPolicyAdd:
    def test_models_policy_add(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.create_model_policy") as create_model_mock, \
            patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.publish_or_update_model_policies") as publish_mock:
            create_model_mock.return_value = "Policy"

            models_command.models_policy_add(
                name="test_name",
                models="test_models",
                strategy="test_strategy",
                strategy_on_code="test_strategy_on_code",
                retry_on_code="test_retry_on_code",
                retry_attempts="test_retry_attempts",
                display_name="test_display_name",
                description="test_description"
            )
            create_model_mock.assert_called_once_with(
                name="test_name",
                models="test_models",
                strategy="test_strategy",
                strategy_on_code="test_strategy_on_code",
                retry_on_code="test_retry_on_code",
                retry_attempts="test_retry_attempts",
                display_name="test_display_name",
                description="test_description"
            )
            publish_mock.assert_called_once_with(
                policy="Policy"
            )

class TestModelsPolicyRemove:
    def test_models_policy_remove(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.remove_policy") as remove_policy_mock:

            models_command.models_policy_remove(
                name="test_name",
            )
            remove_policy_mock.assert_called_once_with(
                name="test_name",
            )


class TestPremierModelEnabling:
    def test_check_if_premier_models_enabled(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.get_model_selection_client") as get_client_mock:

            models_command.check_if_premier_models_enabled()
            get_client_mock.assert_called_once_with()

    def test_enable_premier_models(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.patch_model_selection_config") as patch_model_selection_config_mock:

            models_command.enable_premier_models()
            patch_model_selection_config_mock.assert_called_once_with(premier_models_enabled=True)


    def test_disable_premier_models(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.models.models_controller.ModelsController.patch_model_selection_config") as patch_model_selection_config_mock:

            models_command.disable_premier_models()
            patch_model_selection_config_mock.assert_called_once_with(premier_models_enabled=False)