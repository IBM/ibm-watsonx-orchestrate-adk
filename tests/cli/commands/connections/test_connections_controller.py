import pytest
from typer import BadParameter
import requests
from unittest.mock import patch, mock_open
from ibm_watsonx_orchestrate.cli.commands.connections.connections_controller import (
    _validate_connections_spec_content,
    _create_connection_from_spec,
    _parse_file,
    _format_token_headers,
    _validate_connection_params,
    _get_credentials,
    _get_oauth_custom_fields,
    add_configuration,
    add_credentials,
    add_identity_provider,
    add_connection,
    remove_connection,
    list_connections,
    import_connection,
    configure_connection,
    set_credentials_connection,
    set_identity_provider_connection,
    key_value_parse
)
from ibm_watsonx_orchestrate.agent_builder.connections.types import (
    ConnectionType,
    ConnectionKind,
    ConnectionEnvironment,
    ConnectionPreference,
    ConnectionSecurityScheme,
    ConnectionAuthType,
    BasicAuthCredentials,
    BearerTokenAuthCredentials,
    APIKeyAuthCredentials,
    OAuth2AuthCodeCredentials,
    # OAuth2ImplicitCredentials,
    OAuth2PasswordCredentials,
    OAuth2ClientCredentials,
    OAuthOnBehalfOfCredentials,
    OAuth2TokenExchangeCredentials,
    OAuth2JwtBearerCredentials,
    KeyValueConnectionCredentials,
    ConnectionConfiguration,
    IdentityProviderCredentials,
    ConnectionCredentialsEntry,
    KeyValueEntry
)
from ibm_watsonx_orchestrate.client.connections.connections_client import ListConfigsResponse, GetConfigResponse
from ibm_watsonx_orchestrate.utils.exceptions import BadRequest

@pytest.fixture
def connections_spec_content() -> dict:
    return {
        "spec_version": "v1",
        "kind": "connection",
        "app_id": "test_app_id",
        "environments": {
            "draft": {
                "preference": ConnectionPreference.MEMBER,
                "security_scheme": ConnectionType.BASIC_AUTH
            },
            "live": {
                "preference": "member",
                "security_scheme": ConnectionType.BEARER_TOKEN
            }
        }
    }

class MockConnectionClient:
    def __init__(self, get_response=None, get_config_response=None, get_credentials_response=None, expected_application_write=None, expected_config_write=None, expected_credentials_write=None, list_response=None):
        self.get_response = get_response
        self.get_config_response = get_config_response
        self.get_credentials_response = get_credentials_response
        self.expected_application_write = expected_application_write
        self.expected_config_write = expected_config_write
        self.expected_credentials_write = expected_credentials_write
        self.list_response = list_response
    
    def get(self, app_id):
        return self.get_response
    
    def get_config(self, app_id, env):
        return self.get_config_response
    
    def get_credentials(self, app_id, env, use_app_credentials):
        return self.get_credentials_response

    def create(self, payload):
        if self.expected_application_write:
            for key in self.expected_application_write:
                assert payload.get(key) == self.expected_application_write.get(key)
        
    def create_config(self, app_id, payload):
        if self.expected_config_write:
            for key in self.expected_config_write:
                assert payload.get(key) == self.expected_config_write.get(key)
    
    def create_credentials(self, app_id, env, use_app_credentials, payload):
        if self.expected_credentials_write:
            for key in self.expected_credentials_write:
                assert payload.get(key) == self.expected_credentials_write.get(key)
    
    def update_config(self, app_id, payload, env):
        if self.expected_config_write:
            for key in self.expected_config_write:
                assert payload.get(key) == self.expected_config_write.get(key)
    
    def update_credentials(self, app_id, env, use_app_credentials, payload):
        if self.expected_credentials_write:
            for key in self.expected_credentials_write:
                assert payload.get(key) == self.expected_credentials_write.get(key)
    
    def delete(self, app_id):
        pass

    def delete_credentials(self, app_id, env, use_app_credentials):
        pass

    def list(self):
        return self.list_response

def _throw_mock_reponse(error):
    raise error        

class TestValidateConnectionsSpecContent:
    def test_validate_connections_spec_content(self, connections_spec_content):
        _validate_connections_spec_content(connections_spec_content)
    
    @pytest.mark.parametrize(
        "missing_req",
        [
            "spec_version",
            "kind",
            "app_id",
            "environments"
        ]
    )
    def test_validate_connections_spec_content_missing_requirement(self, missing_req, caplog, connections_spec_content):
        content = connections_spec_content.copy()
        content.pop(missing_req, None)

        with pytest.raises(SystemExit) as e:
            _validate_connections_spec_content(content)
        
        message = f"No '{missing_req}' found in provided spec file. Please ensure the spec file is in the correct format"

        captured = caplog.text
        assert message in captured
        

    @pytest.mark.parametrize(
        "invalid_kind",
        [
            "testing",
            "agent",
            "tool"
        ]
    )
    def test_validate_connections_spec_content_invalid_kind(self, invalid_kind, caplog, connections_spec_content):
        content = connections_spec_content.copy()
        content["kind"] = invalid_kind

        with pytest.raises(SystemExit) as e:
            _validate_connections_spec_content(content)
        
        message = "Field 'kind' must have a value of 'connection'. Please ensure the spec file is a valid connection spec."

        captured = caplog.text
        assert message in captured
    
    def test_validate_connections_spec_content_no_environments(self, caplog, connections_spec_content):
        content = connections_spec_content.copy()
        content["environments"] = []

        with pytest.raises(SystemExit) as e:
            _validate_connections_spec_content(content)
        
        message = f"No 'environments' found in provided spec file. Please ensure the spec file is in the correct format"

        captured = caplog.text
        assert message in captured

class TestCreateConnectionFromSpec:
    def test_create_connection_from_spec(self, connections_spec_content):
        mock_connection_client = MockConnectionClient(
            expected_application_write={
                "app_id": connections_spec_content.get("app_id")
            }
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client, \
            patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev') as mock_is_local_dev:
            mock_client.return_value = mock_connection_client
            mock_is_local_dev.return_value = True

            _create_connection_from_spec(connections_spec_content)
    
    def test_create_connection_from_spec_missing_content(self, caplog):
        with pytest.raises(SystemExit) as e:
            _create_connection_from_spec(content={})
        
        message = "No spec content provided. Please verify the input file is not empty"

        captured = caplog.text
        assert message in captured

class TestParseFile:
    def test_parse_file_yaml(self, connections_spec_content):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.safe_open", mock_open()) as mock_file, \
            patch ("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller._create_connection_from_spec") as mock_from_spec, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.yaml.load") as mock_loader:
            
            mock_loader.return_value = connections_spec_content

            _parse_file("test.yaml")

            mock_from_spec.assert_called_once_with(content=connections_spec_content)
            mock_file.assert_called_once_with("test.yaml", "r")
            mock_loader.assert_called_once()
    
    def test_parse_file_json(self, connections_spec_content):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.safe_open", mock_open()) as mock_file, \
            patch ("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller._create_connection_from_spec") as mock_from_spec, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.json.load") as mock_loader:
            
            mock_loader.return_value = connections_spec_content

            _parse_file("test.json")

            mock_from_spec.assert_called_once_with(content=connections_spec_content)
            mock_file.assert_called_once_with("test.json", "r")
            mock_loader.assert_called_once()
    
    def test_parse_file_invalid(self):
        with pytest.raises(ValueError) as e:
            _parse_file("test")

        message = "file must end in .json, .yaml or .yml"
        assert message in str(e)

class TestFormatTokenHeader:
    def test_format_token_headers(self):
        header_list = [
            "content-type: testing",
            "   Authorization     :  testing    "
        ]

        result = _format_token_headers(header_list=header_list)

        assert "content-type" in result
        assert "Authorization" in result
        assert result["content-type"] == "testing"
        assert result["Authorization"] == "testing"
    
    def test_format_token_headers_no_headers(self):
        header_list = []

        result = _format_token_headers(header_list=header_list)

        assert result is None
    
    def test_format_token_headers_invalid_headers(self, caplog):
        header_list = [
            "invalid"
        ]

        with pytest.raises(SystemExit) as e:
            result = _format_token_headers(header_list=header_list)

        message = f"Provided header '{header_list[0]}' is not in the correct format. Please format headers as 'key: value'"

        captured = caplog.text
        assert message in captured

class TestValidateConnectionParams:
    @pytest.mark.parametrize(
        ("conn_type", "required_args"),
        [
            (ConnectionType.BASIC_AUTH, ["username", "password"]),
            (ConnectionType.BEARER_TOKEN, ["token"]),
            (ConnectionType.API_KEY_AUTH, ["api_key"]),
            (ConnectionType.OAUTH2_AUTH_CODE, ["client_id", "client_secret", "token_url", "auth_url"]),
            # (ConnectionType.OAUTH2_IMPLICIT, ["client_id", "auth_url"]),
            (ConnectionType.OAUTH2_PASSWORD, ["client_id", "client_secret", "token_url", "username", "password"]),
            (ConnectionType.OAUTH2_CLIENT_CREDS, ["client_id", "client_secret", "token_url"]),
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type"]),
            (ConnectionType.OAUTH2_TOKEN_EXCHANGE, ["client_id", "token_url", "grant_type"]),
            (ConnectionType.OAUTH2_JWT_BEARER, ["token_url", "private_key", "alg"]),
            (ConnectionType.KEY_VALUE, []),
        ]
    )
    def test_validate_connection_params(self, conn_type, required_args):
        args = {}
        for arg in required_args:
            args[arg] = "test"
        _validate_connection_params(conn_type, **args)
    
    @pytest.mark.parametrize(
        ("conn_type", "required_args"),
        [
            (ConnectionType.BASIC_AUTH, ["username", "password"]),
            (ConnectionType.BEARER_TOKEN, ["token"]),
            (ConnectionType.API_KEY_AUTH, ["api_key"]),
            (ConnectionType.OAUTH2_AUTH_CODE, ["client_id", "client_secret", "token_url", "auth_url"]),
            # (ConnectionType.OAUTH2_IMPLICIT, ["client_id", "auth_url"]),
            (ConnectionType.OAUTH2_PASSWORD, ["client_id", "client_secret", "token_url", "username", "password"]),
            (ConnectionType.OAUTH2_CLIENT_CREDS, ["client_id", "client_secret", "token_url"]),
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type"]),
            (ConnectionType.OAUTH2_TOKEN_EXCHANGE, ["client_id", "token_url", "grant_type"]),
            (ConnectionType.OAUTH2_JWT_BEARER, ["token_url", "private_key", "alg"]),
            (ConnectionType.KEY_VALUE, []),
        ]
    )
    def test_validate_connection_params_missing_params(self, conn_type, required_args):
        args = {}
        for arg in required_args:
            args[arg] = "test"
        
        for arg in required_args: 
            args_copy = args.copy()
            args_copy.pop(arg)

            with pytest.raises(BadParameter) as e:
                _validate_connection_params(conn_type, **args_copy)
            
            if arg == "username" or arg == "password":
                message = f"Missing flags --username (-u) and --password (-p) are both required for type {conn_type}"
            else:
                message = f"Missing flags --{arg.replace('_', '-')} is required for type {conn_type}"

            assert message in str(e)
    
    @pytest.mark.parametrize(
        ("conn_type", "arg_keys", "expected_pass"),
        [
            (ConnectionType.BASIC_AUTH, ["username", "password", "auth_entries"], False),
            (ConnectionType.BEARER_TOKEN, ["token", "auth_entries"], False),
            (ConnectionType.API_KEY_AUTH, ["api_key", "auth_entries"], False),
            (ConnectionType.OAUTH2_AUTH_CODE, ["client_id", "client_secret", "token_url", "auth_url", "auth_entries"], True),
            # (ConnectionType.OAUTH2_IMPLICIT, ["client_id", "auth_url"]),
            (ConnectionType.OAUTH2_PASSWORD, ["client_id", "client_secret", "token_url", "username", "password", "auth_entries"], False),
            (ConnectionType.OAUTH2_CLIENT_CREDS, ["client_id", "client_secret", "token_url", "auth_entries"], False),
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type", "auth_entries"], False),
            (ConnectionType.KEY_VALUE, ["auth_entries"], False),
        ]
    )
    def test_validate_connection_params_auth_entries(self, conn_type, arg_keys, expected_pass):
        args = {}
        for arg in arg_keys:
            args[arg] = "test"
        
        if not expected_pass:
            with pytest.raises(BadParameter) as e:
                _validate_connection_params(conn_type, **args)
                assert f"The flag --auth-entries is only supported by type {conn_type}" in str(e)
        else:
            _validate_connection_params(conn_type, **args)

    def test_validate_connection_params_pkce_allowed_for_auth_code(self):
        """pkce=True is accepted for oauth2_auth_code."""
        args = {
            "client_id": "test",
            "client_secret": "test",
            "token_url": "test",
            "auth_url": "test",
            "pkce": True,
        }
        _validate_connection_params(ConnectionType.OAUTH2_AUTH_CODE, **args)

    @pytest.mark.parametrize(
        ("conn_type", "required_args"),
        [
            (ConnectionType.BASIC_AUTH, {"username": "u", "password": "p"}),
            (ConnectionType.BEARER_TOKEN, {"token": "t"}),
            (ConnectionType.API_KEY_AUTH, {"api_key": "k"}),
            (ConnectionType.OAUTH2_CLIENT_CREDS, {"client_id": "id", "client_secret": "s", "token_url": "url"}),
            (ConnectionType.OAUTH2_PASSWORD, {"username": "u", "password": "p", "client_id": "id", "client_secret": "s", "token_url": "url"}),
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, {"client_id": "id", "token_url": "url", "grant_type": "gt"}),
            (ConnectionType.KEY_VALUE, {}),
        ]
    )
    def test_validate_connection_params_pkce_rejected_for_non_auth_code(self, conn_type, required_args):
        """pkce is not supported for any type other than oauth2_auth_code."""
        with pytest.raises(BadParameter) as exc_info:
            _validate_connection_params(conn_type, pkce=True, **required_args)
        assert "--pkce is only supported by type" in str(exc_info.value)

    def test_validate_connection_params_pkce_none_accepted_for_any_type(self):
        """pkce=None (omitted) never triggers the guard regardless of connection type."""
        _validate_connection_params(ConnectionType.BEARER_TOKEN, token="test", pkce=None)

class TestKeyValueParse:
    @pytest.mark.parametrize(
        ("entry_string", "expected"),
        [
            ("test=test", {"test": "test"}),
            ("test=", {"test": ""}),
            ("test=test=", {"test": "test="}),
            ("test====", {"test": "==="}),
            ("test=test=test", {"test": "test=test"}),
        ]
    )
    def test_key_value_parse(self, entry_string, expected):
        result = key_value_parse(entry_string)
        assert {result.key: result.value} == expected
    
    @pytest.mark.parametrize(
        "entry_string",
        [
            "test",
            "",
        ]
    )
    def test_key_value_parse_invalid_entries(self, entry_string, caplog):
        with pytest.raises(BadParameter) as e:
            key_value_parse(entry_string)
        
            message = f"The entry '{entry_string}' is not in the expected form '<key>=<value>'"

            assert message in str(e)

class TestGetCredentials:
    @pytest.mark.parametrize(
        ("conn_type", "required_args", "expected_cred_type"),
        [
            (ConnectionType.BASIC_AUTH, ["username", "password"], BasicAuthCredentials),
            (ConnectionType.BEARER_TOKEN, ["token"], BearerTokenAuthCredentials),
            (ConnectionType.API_KEY_AUTH, ["api_key"], APIKeyAuthCredentials),
            (ConnectionType.OAUTH2_AUTH_CODE, ["client_id", "client_secret", "token_url", "auth_url"], OAuth2AuthCodeCredentials),
            # (ConnectionType.OAUTH2_IMPLICIT, ["client_id", "auth_url"], OAuth2ImplicitCredentials),
            (ConnectionType.OAUTH2_PASSWORD, ["client_id", "client_secret", "token_url", "username", "password"], OAuth2PasswordCredentials),
            (ConnectionType.OAUTH2_CLIENT_CREDS, ["client_id", "client_secret", "token_url"], OAuth2ClientCredentials),
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type"], OAuthOnBehalfOfCredentials),
            (ConnectionType.OAUTH2_TOKEN_EXCHANGE, ["client_id", "token_url", "grant_type"], OAuth2TokenExchangeCredentials),
            (ConnectionType.OAUTH2_JWT_BEARER, ["token_url", "alg", "private_key"], OAuth2JwtBearerCredentials),
        ]
    )
    def test_get_credentials(self, conn_type, required_args, expected_cred_type):
        args = {}
        for arg in required_args:
            args[arg] = "test"
        
        if args.get("auth_url"):
            args["authorization_url"] = args.get("auth_url")

        credentials = _get_credentials(conn_type, **args)

        args["access_token_url"] = args.get("token_url")
        expected_creds = expected_cred_type(**args)

        assert type(credentials) == expected_cred_type
        assert credentials == expected_creds
    
    @pytest.mark.parametrize(
        ("conn_type", "base_args", "expected_cred_type"),
        [
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type"], OAuthOnBehalfOfCredentials),
            (ConnectionType.OAUTH2_TOKEN_EXCHANGE, ["client_id", "token_url", "grant_type"], OAuth2TokenExchangeCredentials),
        ]
    )
    def test_get_credentials_with_client_secret_and_app_token_key(self, conn_type, base_args, expected_cred_type):
        args = {arg: "test" for arg in base_args}
        args["client_secret"] = "test-secret"
        args["app_token_key"] = "subject_token"

        credentials = _get_credentials(conn_type, **args)

        assert type(credentials) == expected_cred_type
        assert credentials.client_secret == "test-secret"
        assert credentials.app_token_key == "subject_token"

        dumped = credentials.model_dump(exclude_none=True)
        assert dumped["client_secret"] == "test-secret"
        assert dumped["app_token_key"] == "subject_token"

    @pytest.mark.parametrize(
        ("conn_type", "base_args", "expected_cred_type"),
        [
            (ConnectionType.OAUTH_ON_BEHALF_OF_FLOW, ["client_id", "token_url", "grant_type"], OAuthOnBehalfOfCredentials),
            (ConnectionType.OAUTH2_TOKEN_EXCHANGE, ["client_id", "token_url", "grant_type"], OAuth2TokenExchangeCredentials),
        ]
    )
    def test_get_credentials_without_client_secret_and_app_token_key(self, conn_type, base_args, expected_cred_type):
        """Optional fields must be absent from model_dump when not supplied."""
        args = {arg: "test" for arg in base_args}

        credentials = _get_credentials(conn_type, **args)

        assert type(credentials) == expected_cred_type
        dumped = credentials.model_dump(exclude_none=True)
        assert "client_secret" not in dumped
        assert "app_token_key" not in dumped

    @pytest.mark.parametrize(
        ("entries", "expected"),
        [
            ([KeyValueEntry(key="foo", value="bar"), KeyValueEntry(key="test1", value="test2")], {"foo": "bar", "test1": "test2"}),
            (["foo=bar", "test1=test2"], {"foo": "bar", "test1": "test2"}),
            ([], {})
        ]
    )
    def test_get_credentials_key_value(self, entries, expected):
        args = {
            "entries": entries
        }


        expected_creds = KeyValueConnectionCredentials(**expected)

        credentials = _get_credentials(ConnectionType.KEY_VALUE, **args)

        assert type(credentials) == KeyValueConnectionCredentials
        assert credentials == expected_creds
    
    @pytest.mark.parametrize(
        "entries",
        [
            [123],
            [{}],
            [[]]
        ]
    )
    def test_get_credentials_key_value_invalid_type(self, entries):
        args = {
            "entries": entries
        }

        with pytest.raises(BadRequest) as e:
            _get_credentials(ConnectionType.KEY_VALUE, **args)
    
    @pytest.mark.parametrize(
        "conn_type",
        [
            "fake",
            "basic",
            ""
        ]
    )
    def test_get_credentials_invalid_type(self, conn_type):
        with pytest.raises(ValueError) as e:
            _get_credentials(conn_type)
        
        message = f"Invalid type '{conn_type}' selected"
        assert message in str(e)

    def test_get_credentials_jwt_bearer_required_only(self):
        args = {
            "token_url": "https://auth.example.com/token",
            "alg": "RS256",
            "private_key": "-----BEGIN RSA PRIVATE KEY-----\nfake\n-----END RSA PRIVATE KEY-----",
        }
        credentials = _get_credentials(ConnectionType.OAUTH2_JWT_BEARER, **args)
        assert isinstance(credentials, OAuth2JwtBearerCredentials)
        assert credentials.token_url == args["token_url"]
        assert credentials.alg == "RS256"
        assert credentials.grant_type == "urn:ietf:params:oauth:grant-type:jwt-bearer"
        assert credentials.client_id is None

        dumped = credentials.model_dump(exclude_none=True)
        assert dumped["token_url"] == args["token_url"]
        assert dumped["grant_type"] == "urn:ietf:params:oauth:grant-type:jwt-bearer"
        assert dumped["jwt_signature"]["alg"] == "RS256"
        assert dumped["jwt_signature"]["private_key"] == args["private_key"]
        assert "jwt_payload" not in dumped
        for key in ("iss", "aud", "exp", "include_jti"):
            assert key not in dumped

    def test_get_credentials_jwt_bearer_optional_fields(self):
        args = {
            "token_url": "https://auth.example.com/token",
            "alg": "RS512",
            "private_key": "fake-key",
            "client_id": "my-client",
            "iss": "my-issuer",
            "aud": "https://auth.example.com/token",
            "exp": "7200",
            "include_jti": True,
            "kid": "key-1",
            "claims": ["fake_claim_1=claim1", "fake_claim_2=claim2"],
        }
        credentials = _get_credentials(ConnectionType.OAUTH2_JWT_BEARER, **args)
        assert credentials.iss == "my-issuer"
        assert credentials.aud == "https://auth.example.com/token"
        assert credentials.exp == "7200"
        assert credentials.include_jti is True
        assert credentials.kid == "key-1"
        assert credentials.custom_claims == {"fake_claim_1": "claim1", "fake_claim_2": "claim2"}

        dumped = credentials.model_dump(exclude_none=True)
        assert dumped["jwt_payload"]["iss"] == "my-issuer"
        assert dumped["jwt_payload"]["aud"] == "https://auth.example.com/token"
        assert dumped["jwt_payload"]["exp"] == "7200"
        assert dumped["jwt_payload"]["include_jti"] is True
        # custom_claims must remain nested under jwt_payload (not flattened).
        # The connections manager service spreads them into the signed JWT assertion at runtime.
        assert dumped["jwt_payload"]["custom_claims"] == {"fake_claim_1": "claim1", "fake_claim_2": "claim2"}
        assert dumped["jwt_signature"]["alg"] == "RS512"
        assert dumped["jwt_signature"]["kid"] == "key-1"
        assert dumped["jwt_signature"]["private_key"] == "fake-key"
        for key in ("iss", "aud", "exp", "include_jti", "custom_claims", "alg", "kid", "private_key"):
            assert key not in dumped

    def test_get_credentials_auth_code_pkce_true(self):
        """pkce=True is included in the serialized payload."""
        args = {
            "client_id": "my-client",
            "client_secret": "my-secret",
            "token_url": "https://auth.example.com/token",
            "auth_url": "https://auth.example.com/authorize",
            "pkce": True,
        }
        credentials = _get_credentials(ConnectionType.OAUTH2_AUTH_CODE, **args)
        assert isinstance(credentials, OAuth2AuthCodeCredentials)
        assert credentials.pkce is True

        dumped = credentials.model_dump(exclude_none=True)
        assert dumped["pkce"] is True

    def test_get_credentials_auth_code_pkce_omitted_when_none(self):
        """pkce=None is excluded from the serialized payload (exclude_none=True)."""
        args = {
            "client_id": "my-client",
            "client_secret": "my-secret",
            "token_url": "https://auth.example.com/token",
            "auth_url": "https://auth.example.com/authorize",
        }
        credentials = _get_credentials(ConnectionType.OAUTH2_AUTH_CODE, **args)
        assert credentials.pkce is None

        dumped = credentials.model_dump(exclude_none=True)
        assert "pkce" not in dumped

    def test_get_credentials_auth_code_pkce_false_is_preserved(self):
        """pkce=False is an explicit opt-out and must survive exclude_none=True."""
        args = {
            "client_id": "my-client",
            "client_secret": "my-secret",
            "token_url": "https://auth.example.com/token",
            "auth_url": "https://auth.example.com/authorize",
            "pkce": False,
        }
        credentials = _get_credentials(ConnectionType.OAUTH2_AUTH_CODE, **args)
        assert credentials.pkce is False

        dumped = credentials.model_dump(exclude_none=True)
        assert dumped["pkce"] is False


class TestAddConfiguration:
    def test_add_configuration_create_config(self, connections_spec_content, caplog):
        expected_config = connections_spec_content.get("environments", {}).get("draft", {})
        mock_connection_client = MockConnectionClient(
            expected_config_write=expected_config
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            config = ConnectionConfiguration(app_id=app_id, environment=environment, **expected_config)
            add_configuration(config)

            captured = caplog.text

            assert f"Creating configuration for connection '{app_id}' in the '{environment}' environment" in captured
            assert f"Configuration successfully created for '{environment}' environment of connection '{app_id}'." in captured

    def test_add_configuration_create_http_error(self, connections_spec_content, caplog):
        expected_config = connections_spec_content.get("environments", {}).get("draft", {})
        mock_connection_client = MockConnectionClient()

        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)

            mock_connection_client.create_config = lambda app_id,payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client


            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            config = ConnectionConfiguration(app_id=app_id, environment=environment, **expected_config)
            with pytest.raises(SystemExit) as e:
                add_configuration(config)

            captured = caplog.text

            assert f"Creating configuration for connection '{app_id}' in the '{environment}' environment" in captured
            assert f"Expected Message" in captured
            assert f"Configuration successfully created for '{environment}' environment of connection '{app_id}'." not in captured

    def test_add_configuration_update_config(self, connections_spec_content, caplog):
        expected_config = connections_spec_content.get("environments", {}).get("draft", {})
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        config = ConnectionConfiguration(app_id=app_id, environment=environment, **expected_config)
        mock_connection_client = MockConnectionClient(
            expected_config_write=expected_config,
            get_config_response=config
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            add_configuration(config)

            captured = caplog.text

            assert f"Existing connection '{app_id}' with environment '{environment}' found. Updating configuration" in captured
            assert f"Configuration successfully updated for '{environment}' environment of connection '{app_id}'." in captured
            assert "Detected a change in" not in captured
    
    @pytest.mark.parametrize(
        ("updated_field", "message"),
        [
            ("preference", "Detected a change in preference/type from 'member' to 'team'. The associated credentials will be removed."),
            ("security_scheme", "Detected a change in auth type from 'basic_auth' to 'bearer_token'. The associated credentials will be removed."),
            ("auth_type", "Detected a change in oauth flow from 'oauth2_client_creds' to 'oauth2_password'. The associated credentials will be removed."),
        ]
    )
    def test_add_configuration_update_config_delete_credentials(self, connections_spec_content, updated_field, message, caplog):
        config_spec = connections_spec_content.get("environments", {}).get("draft", {})
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_idp_data = {
            "body": {
                "requested_token_use": "",
                "requested_token_type": "",
            }
        }

        new_config_spec = config_spec.copy()
        match updated_field:
            case "preference":
                new_config_spec[updated_field] = ConnectionPreference.TEAM
            case "security_scheme":
                new_config_spec[updated_field] = ConnectionSecurityScheme.BEARER_TOKEN
            case "auth_type":
                config_spec["security_scheme"] = ConnectionSecurityScheme.OAUTH2
                new_config_spec["security_scheme"] = ConnectionSecurityScheme.OAUTH2
                config_spec["sso"] = False
                new_config_spec["sso"] = False
                config_spec["idp_config_data"] = mock_idp_data
                new_config_spec["idp_config_data"] = mock_idp_data
                config_spec[updated_field] = ConnectionAuthType.OAUTH2_CLIENT_CREDS
                new_config_spec[updated_field] = ConnectionAuthType.OAUTH2_PASSWORD

        config = ConnectionConfiguration(app_id=app_id, environment=environment, **config_spec)
        new_config = ConnectionConfiguration(app_id=app_id, environment=environment, **new_config_spec)

        mock_connection_client = MockConnectionClient(
            get_config_response=config,
            get_credentials_response=True
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            add_configuration(new_config)

            captured = caplog.text

            assert f"Existing connection '{app_id}' with environment '{environment}' found. Updating configuration" in captured
            assert message in captured
            assert f"Configuration successfully updated for '{environment}' environment of connection '{app_id}'." in captured
    
    def test_add_configuration_update_http_error(self, connections_spec_content, caplog):
        expected_config = connections_spec_content.get("environments", {}).get("draft", {})
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        config = ConnectionConfiguration(app_id=app_id, environment=environment, **expected_config)
        mock_connection_client = MockConnectionClient(
            expected_config_write=expected_config,
            get_config_response=config
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)

            mock_connection_client.update_config = lambda app_id,env,payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                add_configuration(config)

            captured = caplog.text

            assert f"Existing connection '{app_id}' with environment '{environment}' found. Updating configuration" in captured
            assert f"Expected Message" in captured
            assert f"Configuration successfully updated for '{environment}' environment of connection '{app_id}'." not in captured
            assert "Detected a change in" not in captured
    
    def test_add_configuration_delete_http_error(self, connections_spec_content, caplog):
        config_spec = connections_spec_content.get("environments", {}).get("draft", {})
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        config = ConnectionConfiguration(app_id=app_id, environment=environment, **config_spec)
        new_config_spec = config_spec.copy()
        new_config_spec["preference"] = ConnectionPreference.TEAM
        new_config = ConnectionConfiguration(app_id=app_id, environment=environment, **new_config_spec)

        mock_connection_client = MockConnectionClient(
            get_config_response=config,
            get_credentials_response=True
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_error = requests.HTTPError()

            mock_connection_client.delete_credentials = lambda app_id,env,use_app_credentials : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                add_configuration(new_config)

            captured = caplog.text

            assert f"Existing connection '{app_id}' with environment '{environment}' found. Updating configuration" in captured
            assert f"Detected a change in preference/type from '{config.preference}' to '{new_config.preference}'. The associated credentials will be removed." in captured
            assert f"Configuration successfully updated for '{environment}' environment of connection '{app_id}'." not in captured

class TestAddCredentials:
    mock_oauth_credentials = OAuthOnBehalfOfCredentials(
        client_id="Test Client ID",
        access_token_url="Test Token URL",
        grant_type="Test Grant Type"
    )

    mock_bearer_credentials = BearerTokenAuthCredentials(
        token="Test Token"
    )

    def test_add_credentials_create_app_credentials(self, connections_spec_content):
        mock_connection_client = MockConnectionClient(
            expected_credentials_write = {"app_credentials": self.mock_oauth_credentials.model_dump(exclude_none=True)}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_credentials(app_id=app_id, environment=environment, use_app_credentials=True, credentials=self.mock_oauth_credentials)
    
    def test_add_credentials_update_app_credentials(self, connections_spec_content):
        mock_connection_client = MockConnectionClient(
            get_credentials_response=True,
            expected_credentials_write = {"app_credentials": self.mock_oauth_credentials.model_dump(exclude_none=True)}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_credentials(app_id=app_id, environment=environment, use_app_credentials=True, credentials=self.mock_oauth_credentials)

    def test_add_credentials_create_runtime_credentials(self, connections_spec_content):
        mock_connection_client = MockConnectionClient(
            expected_credentials_write = {"runtime_credentials": self.mock_bearer_credentials.model_dump(exclude_none=True)}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_credentials(app_id=app_id, environment=environment, use_app_credentials=False, credentials=self.mock_bearer_credentials)
    
    def test_add_credentials_update_runtime_credentials(self, connections_spec_content):
        mock_connection_client = MockConnectionClient(
            get_credentials_response=True,
            expected_credentials_write = {"runtime_credentials": self.mock_bearer_credentials.model_dump(exclude_none=True)}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_credentials(app_id=app_id, environment=environment, use_app_credentials=False, credentials=self.mock_bearer_credentials)

    def test_add_credentials_http_error(self, connections_spec_content, caplog):
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)

            mock_connection_client.create_credentials = lambda app_id,env,use_app_credentials,payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                app_id = connections_spec_content.get("app_id")
                environment = ConnectionEnvironment.DRAFT
                add_credentials(app_id=app_id, environment=environment, use_app_credentials=False, credentials=self.mock_bearer_credentials)

            captured = caplog.text
            assert "Expected Message" in captured
    
    def test_add_credentials_create_jwt_bearer_app_credentials(self, connections_spec_content):
        credentials = OAuth2JwtBearerCredentials(
            token_url="https://auth.example.com/token",
            client_id="my-client",
            client_secret="my-secret",
            iss="my-issuer",
            aud="https://auth.example.com/token",
            exp="3600",
            include_jti=True,
            alg="RS256",
            private_key="fake-key",
            kid="key-1",
            custom_claims={"fake_claim_1": "claim1", "fake_claim_2": "claim2"},
        )
        expected_credentials_write = {
            "app_credentials": {
                "token_url": "https://auth.example.com/token",
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "client_id": "my-client",
                "client_secret": "my-secret",
                "jwt_payload": {
                    "iss": "my-issuer",
                    "aud": "https://auth.example.com/token",
                    "exp": "3600",
                    "include_jti": True,
                    "custom_claims": {"fake_claim_1": "claim1", "fake_claim_2": "claim2"},
                },
                "jwt_signature": {
                    "alg": "RS256",
                    "kid": "key-1",
                    "private_key": "fake-key",
                },
            }
        }
        mock_connection_client = MockConnectionClient(
            expected_credentials_write=expected_credentials_write
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_credentials(app_id=app_id, environment=environment, use_app_credentials=True, credentials=credentials)

class TestAddIdentityProvider:
    mock_idp_credentials = IdentityProviderCredentials(
        idp_url="Test IDP URL",
        client_id="Test Client ID",
        client_secret="Test Client Secret",
        scope="Test Scope",
        grant_type="Test Grant Type"
    )
    def test_add_identity_provider_create(self, connections_spec_content, caplog):
        mock_connection_client = MockConnectionClient(
            expected_credentials_write= {"idp_credentials": self.mock_idp_credentials.model_dump()}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_identity_provider(app_id=app_id, environment=environment, idp=self.mock_idp_credentials)

            captured = caplog.text
            
            assert f"Setting identity provider for environment '{environment}' on connection '{app_id}'" in captured
            assert f"Identity provider successfully set for '{environment}' environment of connection '{app_id}'" in captured
    
    def test_add_identity_provider_update(self, connections_spec_content, caplog):
        mock_connection_client = MockConnectionClient(
            get_credentials_response=True,
            expected_credentials_write= {"idp_credentials": self.mock_idp_credentials.model_dump()}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            app_id = connections_spec_content.get("app_id")
            environment = ConnectionEnvironment.DRAFT
            add_identity_provider(app_id=app_id, environment=environment, idp=self.mock_idp_credentials)

            captured = caplog.text
            
            assert f"Setting identity provider for environment '{environment}' on connection '{app_id}'" in captured
            assert f"Identity provider successfully set for '{environment}' environment of connection '{app_id}'" in captured
    
    def test_add_identity_provider_http_error(self, connections_spec_content, caplog):
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)

            mock_connection_client.create_credentials = lambda app_id,env,use_app_credentials,payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                app_id = connections_spec_content.get("app_id")
                environment = ConnectionEnvironment.DRAFT
                add_identity_provider(app_id=app_id, environment=environment, idp=self.mock_idp_credentials)

            captured = caplog.text
            assert "Expected Message" in captured
            assert f"Setting identity provider for environment '{environment}' on connection '{app_id}'" in captured
            assert f"Identity provider successfully set for '{environment}' environment of connectio {app_id}'" not in captured

class TestAddConnection:
    def test_add_connetion(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient(
            expected_application_write={"app_id": app_id}
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            add_connection(app_id=app_id)

            captured = caplog.text

            assert f"Creating connection '{app_id}'" in captured
            assert f"Successfully created connection '{app_id}'" in captured
    
    def test_add_connetion_http_error(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("{\"detail\": \"Expected Message\"}")
            mock_error = requests.HTTPError(response=mock_repsonse)
            mock_connection_client.create = lambda payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                add_connection(app_id=app_id)

            captured = caplog.text

            assert f"Creating connection '{app_id}'" in captured
            assert "Expected Message" in captured
            assert f"Successfully created connection '{app_id}'" not in captured
    
    def test_add_connetion_http_error_non_json(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)
            mock_connection_client.create = lambda payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                add_connection(app_id=app_id)

            captured = caplog.text

            assert f"Creating connection '{app_id}'" in captured
            assert "Expected Message" in captured
            assert f"Successfully created connection '{app_id}'" not in captured
    
    def test_add_connetion_http_error_409(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse.status_code = 409
            mock_repsonse._content = str.encode("{\"detail\": \"Expected Message\"}")
            mock_error = requests.HTTPError(response=mock_repsonse)
            mock_connection_client.create = lambda payload : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                add_connection(app_id=app_id)

            captured = caplog.text

            assert f"Creating connection '{app_id}'" in captured
            assert f"Failed to create connection. A connection with the App ID '{app_id}' already exists. Please select a different App ID or delete the existing resource." in captured
            assert f"Successfully created connection '{app_id}'" not in captured

class TestRemoveConnection:
    def test_remove_connetion(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_client.return_value = mock_connection_client

            remove_connection(app_id=app_id)

            captured = caplog.text

            assert f"Removing connection '{app_id}'" in captured
            assert f"Connection '{app_id}' successfully removed" in captured
    
    def test_remove_connetion_http_error(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        mock_connection_client = MockConnectionClient()
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client:
            mock_repsonse = requests.models.Response()
            mock_repsonse._content = str.encode("Expected Message")
            mock_error = requests.HTTPError(response=mock_repsonse)
            mock_connection_client.delete = lambda app_id : _throw_mock_reponse(mock_error)
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                remove_connection(app_id=app_id)

            captured = caplog.text

            assert f"Removing connection '{app_id}'" in captured
            assert "Expected Message" in captured
            assert f"Connection '{app_id}' successfully removed" not in captured

class TestListConnections:
    mock_list_response = [
        ListConfigsResponse(
            connection_id="UUID_1",
            app_id="test_app_id_1",
            name="test_app_id_1",
            security_scheme=ConnectionSecurityScheme.BASIC_AUTH,
            auth_type=None,
            environment=ConnectionEnvironment.DRAFT,
            preference=ConnectionPreference.MEMBER,
            credentials_entered=False
        ),
        ListConfigsResponse(
            connection_id="UUID_1",
            app_id="test_app_id_1",
            name="test_app_id_1",
            security_scheme=ConnectionSecurityScheme.OAUTH2,
            auth_type=ConnectionAuthType.OAUTH_ON_BEHALF_OF_FLOW,
            environment=ConnectionEnvironment.LIVE,
            preference=ConnectionPreference.TEAM,
            credentials_entered=True
        ),
        ListConfigsResponse(
            connection_id="UUID_2",
            app_id="test_app_id_2",
            name="test_app_id_2",
            security_scheme=ConnectionSecurityScheme.KEY_VALUE,
            auth_type=None,
            environment=ConnectionEnvironment.LIVE,
            preference=ConnectionPreference.TEAM,
            credentials_entered=True
        )
    ]

    def test_list_connections(self):
        mock_connection_client = MockConnectionClient(
            list_response=self.mock_list_response
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:
            mock_is_local_dev.return_value = False
            mock_client.return_value = mock_connection_client

            list_connections(environment=None)
    
    def test_list_connections_verbose(self):
        mock_connection_client = MockConnectionClient(
            list_response=self.mock_list_response
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:
            mock_is_local_dev.return_value = False
            mock_client.return_value = mock_connection_client

            list_connections(environment=None, verbose=True)
    
    def test_list_connections_no_connections(self, caplog):
        mock_connection_client = MockConnectionClient(
            list_response=[]
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:
            mock_is_local_dev.return_value = False
            mock_client.return_value = mock_connection_client

            list_connections(environment=None)

            captured = caplog.text

            assert "No connections found. You can create connections using `orchestrate connections add`" in captured
    
    def test_list_connections_no_connections_verbose(self, capsys):
        mock_connection_client = MockConnectionClient(
            list_response=[]
        )
        with patch('ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client') as mock_client, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:
            mock_is_local_dev.return_value = False
            mock_client.return_value = mock_connection_client

            list_connections(environment=None, verbose=True)

            captured = capsys.readouterr()

            assert "[]" in captured.out

class TestImportConnection:
    def test_import_connection_yaml(self, connections_spec_content):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.safe_open", mock_open()) as mock_file, \
            patch ("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller._create_connection_from_spec") as mock_from_spec, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.yaml.load") as mock_loader:
            
            mock_loader.return_value = connections_spec_content

            import_connection("test.yaml")

            mock_from_spec.assert_called_once_with(content=connections_spec_content)
            mock_file.assert_called_once_with("test.yaml", "r")
            mock_loader.assert_called_once()
    
    def test_import_connection_json(self, connections_spec_content):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.safe_open", mock_open()) as mock_file, \
            patch ("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller._create_connection_from_spec") as mock_from_spec, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.json.load") as mock_loader:
            
            mock_loader.return_value = connections_spec_content

            import_connection("test.json")

            mock_from_spec.assert_called_once_with(content=connections_spec_content)
            mock_file.assert_called_once_with("test.json", "r")
            mock_loader.assert_called_once()

class TestConfigureConnection:
    mock_configure_args = {
        "app_id": "Test App ID",
        "environment": ConnectionEnvironment.DRAFT,
        "type": ConnectionPreference.MEMBER,
        "kind": ConnectionKind.oauth_auth_on_behalf_of_flow,
        "server_url": "Test Server URL",
        "sso": True,
        "idp_token_use": "Test Token Use",
        "idp_token_type": "Test Token Type",
        "idp_token_header": ["content-type: testing"],
        "app_token_header": ["content-type: testing"]
    }

    def test_configure_connection(self):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_configuration") as mock_add_configuration, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:
            mock_is_local_dev.return_value = False
            configure_connection(**self.mock_configure_args)

            mock_add_configuration.assert_called_once()
    
    def test_configure_connection_live_local_error(self, caplog):
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_configuration") as mock_add_configuration, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.is_local_dev") as mock_is_local_dev:

            mock_is_local_dev.return_value = True
            args = self.mock_configure_args.copy()
            args["environment"] = ConnectionEnvironment.LIVE

            with pytest.raises(SystemExit) as e:
                configure_connection(**args)

            mock_add_configuration.assert_not_called()

            captured = caplog.text
            assert f"Cannot create configuration for environment '{args.get('environment')}'. Local development does not support any environments other than 'draft'." in captured

class TestSetCredentialsConnection:
    @pytest.mark.parametrize(
        ("config", "func_args"),
        [
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.BASIC_AUTH, auth_type=None), ["username", "password"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.BEARER_TOKEN, auth_type=None), ["token"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.API_KEY_AUTH, auth_type=None), ["api_key"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_AUTH_CODE), ["client_id", "client_secret", "token_url", "auth_url"]),
            # (GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_IMPLICIT), ["client_id", "auth_url"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_PASSWORD), ["client_id", "client_secret", "token_url", "username", "password"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_CLIENT_CREDS), ["client_id", "client_secret", "token_url"]),
            (GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH_ON_BEHALF_OF_FLOW), ["client_id", "token_url", "grant_type"]),
            (GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_TOKEN_EXCHANGE), ["client_id", "token_url", "grant_type"]),
            (GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.KEY_VALUE, auth_type=None), ["foo", "bar"]),
        ]
    )
    def test_set_credentials_connection(self, connections_spec_content, config, func_args):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=config
        )

        args = {}
        for arg in func_args:
            args[arg] = "testing"
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_credentials") as mock_add_credentials, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            set_credentials_connection(app_id=app_id, environment=environment, **args)

            if config.auth_type == ConnectionAuthType.OAUTH2_PASSWORD:
                assert mock_add_credentials.call_count == 2
            else:
                mock_add_credentials.assert_called()
    
    def test_set_credentials_connection_no_config(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient()
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_credentials") as mock_add_credentials, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_credentials_connection(app_id=app_id, environment=environment)

            mock_add_credentials.assert_not_called()

            captured = caplog.text

            assert f"No configuration '{environment}' found for connection '{app_id}'. Please create the connection using `orchestrate connections add --app-id {app_id}` then add a configuration `orchestrate connections configure --app-id {app_id} --environment {environment} ...`" in captured

    def test_set_credentials_connection_custom_schema_exits_cleanly(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.CUSTOM, auth_type=None)
        )

        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_credentials") as mock_add_credentials, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:

            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_credentials_connection(app_id=app_id, environment=environment, username="u", password="p")

            assert e.value.code == 1
            mock_add_credentials.assert_not_called()
            assert f"Cannot set credentials for connection '{app_id}' with security scheme 'custom_schema'" in caplog.text



class TestSetIdentityProviderConnection:
    mock_idp_args = {
        "url": "Test URL",
        "client_id": "Test Client ID",
        "client_secret": "Test Client Secret",
        "scope": "Test Scope",
        "grant_type": "Test Grant Type"
    }

    @pytest.mark.parametrize(
        "config",
        [
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH_ON_BEHALF_OF_FLOW)
        ]
    )
    def test_set_identity_provider_connection(self, connections_spec_content, config):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=config
        )
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_identity_provider") as mock_add_identity_provider, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client
            set_identity_provider_connection(app_id=app_id, environment=environment, **self.mock_idp_args)

        mock_add_identity_provider.assert_called_once()

    @pytest.mark.parametrize(
        "config",
        [
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.BASIC_AUTH, auth_type=None),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.BEARER_TOKEN, auth_type=None),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.API_KEY_AUTH, auth_type=None),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.KEY_VALUE, auth_type=None),
        ]
    )
    def test_set_identity_provider_connection_non_oauth(self, connections_spec_content, config, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=config
        )
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_identity_provider") as mock_add_identity_provider, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_identity_provider_connection(app_id=app_id, environment=environment, **self.mock_idp_args)

            mock_add_identity_provider.assert_not_called()

            captured = caplog.text
            
            assert f"Identity providers cannot be set for non-OAuth connection types. The connections specified is of type '{config.security_scheme}'" in captured
    
    @pytest.mark.parametrize(
        "config",
        [
            GetConfigResponse(sso=False, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH_ON_BEHALF_OF_FLOW)
        ]
    )
    def test_set_identity_provider_connection_non_sso(self, connections_spec_content, config, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=config
        )
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_identity_provider") as mock_add_identity_provider, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_identity_provider_connection(app_id=app_id, environment=environment, **self.mock_idp_args)

            mock_add_identity_provider.assert_not_called()

            captured = caplog.text
            
            assert f"Cannot set Identity Provider when 'sso' is false in configuration. Please enable sso for connection '{app_id}' in environment '{environment}' and try again." in captured
    
    @pytest.mark.parametrize(
        "config",
        [
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_AUTH_CODE),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_CLIENT_CREDS),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_PASSWORD),
            GetConfigResponse(sso=True, security_scheme=ConnectionSecurityScheme.OAUTH2, auth_type=ConnectionAuthType.OAUTH2_TOKEN_EXCHANGE),
        ]
    )
    def test_set_identity_provider_connection_non_obof(self, connections_spec_content, config, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient(
            get_config_response=config
        )
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_identity_provider") as mock_add_identity_provider, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_identity_provider_connection(app_id=app_id, environment=environment, **self.mock_idp_args)

            mock_add_identity_provider.assert_not_called()

            captured = caplog.text
            
            assert f"Identity Provider is only supported by '{ConnectionType.OAUTH_ON_BEHALF_OF_FLOW}'" in captured

    def test_set_identity_provider_connection_no_config(self, connections_spec_content, caplog):
        app_id = connections_spec_content.get("app_id")
        environment = ConnectionEnvironment.DRAFT

        mock_connection_client = MockConnectionClient()
         
        with patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.add_identity_provider") as mock_add_identity_provider, \
            patch("ibm_watsonx_orchestrate.cli.commands.connections.connections_controller.get_connections_client") as mock_client:
                
            mock_client.return_value = mock_connection_client

            with pytest.raises(SystemExit) as e:
                set_identity_provider_connection(app_id=app_id, environment=environment, **self.mock_idp_args)

            mock_add_identity_provider.assert_not_called()

            captured = caplog.text
            
            assert f"No configuration '{environment}' found for connection '{app_id}'. Please create the connection using `orchestrate connections add --app-id {app_id}` then add a configuration `orchestrate connections configure --app-id {app_id} --environment {environment} ...`" in captured

class TestGetOAuthCustonFields:

    @pytest.mark.parametrize(
        ("location", "is_token"),
        [
            ("header", True),
            ("header", False),
            ("body", True),
            ("body", False),
            ("query", True),
            ("query", False),
        ]
    )
    def test_get_oauth_custom_fields(self, location, is_token):
        mock_key = "key"
        mock_value = "value"
        mock_entries = [ConnectionCredentialsEntry(key=mock_key, value=mock_value, location=location)]
        args = {"token_entries": None, "auth_entries": None}
        if is_token:
            args["token_entries"] = mock_entries
        else:
            args["auth_entries"] = mock_entries

        result = _get_oauth_custom_fields(**args)

        match location:
            case "header":
                if is_token:
                    assert "custom_token_header" in result
                    assert mock_key in result["custom_token_header"]
                    assert result["custom_token_header"][mock_key] == mock_value
                else:
                    assert len(result) == 0
            case "body":
                if is_token:
                    assert "custom_token_body" in result
                    assert mock_key in result["custom_token_body"]
                    assert result["custom_token_body"][mock_key] == mock_value
                else:
                    assert len(result) == 0
            case "query":
                if is_token:
                    assert "custom_token_query" in result
                    assert mock_key in result["custom_token_query"]
                    assert result["custom_token_query"][mock_key] == mock_value
                else:
                    assert "custom_auth_query" in result
                    assert mock_key in result["custom_auth_query"]
                    assert result["custom_auth_query"][mock_key] == mock_value


