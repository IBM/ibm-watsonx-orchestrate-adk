# Baseline testitall tests
# testitall is the assistant builder extension testing framework found here:
# https://github.com/watson-developer-cloud/assistant-toolkit/tree/master/integrations/extensions/starter-kits/testitall
import json
import jsonref
from os import path
import pytest
from pydantic import BaseModel, Field
from ibm_watsonx_orchestrate.utils.exceptions import BadRequest

# TO-DO: resolve path issue
try:
    from mocks.mock_httpx import get_mock_async_client, MockResponse
except:
    from tests.mocks.mock_httpx import get_mock_async_client, MockResponse
from ibm_watsonx_orchestrate.agent_builder.tools import create_openapi_json_tool


@pytest.fixture(scope='module')
def testitall():
    with open(path.join(path.dirname(path.realpath(__file__)), '../fixtures/testitall.openapi.json'), 'r') as fp:
        return json.load(fp)


@pytest.fixture(params=['GET', 'PUT', 'POST', 'DELETE'])  # we don't support HEAD
def openapispec_for_all_http_methods(request):
    return request.param, {
        'openapi': '3.0.3',
        'info': {},
         "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test': {
                request.param: {
                    "summary": f"Test {request.param} with query parameters",
                    "description": "Test {request.param} with query parameters",
                    "operationId": "testParams",
                    "display_name": "Test {request.param} with query parameters",
                    "parameters": [
                        {
                            "in": "query",
                            "name": "query_param",
                            "required": False,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "echoes back the params values",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object", "properties": {"query_param": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }


@pytest.fixture(params=['header', 'query', 'cookie', 'path'])
def openapispec_for_in_parameter_locations(request):
    return request.param, {
        'openapi': '3.0.3',
        'info': {},
         "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test/{param}' if request.param == 'path' else '/test': {
                'POST': {
                    "summary": f"Test {request.param} with query parameters",
                    "description": f"Test {request.param} with query parameters",
                    "operationId": "testParams",
                    "parameters": [
                        {
                            "in": request.param,
                            "name": "param",
                            "required": False,
                            "schema": {"type": "string"}
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "echoes back the params values",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object", "properties": {"param": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }


class AuthStrategyFixture(BaseModel):
    strategy: str
    in_field: str = Field(None, alias='in')
    config: dict = None
    matcher: dict = None

    def __repr__(self):
        return self.strategy

    def __str__(self):
        return self.strategy


auth_strategy_params = [
    AuthStrategyFixture(strategy='none'),
    AuthStrategyFixture(
        strategy='basic',
        in_field='header',
        config={
            "type": "http",
            "scheme": "basic"
        },
        matcher={
            'Authorization': 'Basic '
        }
    ),
    AuthStrategyFixture(
        strategy='apiKey',
        in_field='header',
        config={
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key"
        },
        matcher={
            'X-API-Key': 'apikey'
        }
    ),
    AuthStrategyFixture(
        strategy='apiKey',
        in_field='query',
        config={
            "type": "apiKey",
            "in": "query",
            "name": "X-API-Key"
        },
        matcher={
            'X-API-Key': 'apikey'
        }
    ),
    AuthStrategyFixture(
        strategy='apiKey',
        in_field='cookie',
        config={
            "type": "apiKey",
            "in": "cookie",
            "name": "X-API-Key"
        },
        matcher={
            'X-API-Key': 'apikey'
        }
    )
]


@pytest.fixture(params=auth_strategy_params)
def openapi_global_authentication(request):
    return request.param, {
        'openapi': '3.0.3',
        'info': {},
        "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test': {
                'POST': {
                    "summary": f"Test {request.param} with query parameters",
                    "description": f"Test {request.param} with query parameters",
                    "operationId": "testParams",
                    "responses": {
                        "200": {
                            "description": "echoes back the params values",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object", "properties": {"param": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "securitySchemes": {
                'auth': request.param.config
            }
        } if request.param.strategy != 'none' else {},
        "security": [
            {'auth': []}
        ] if request.param.strategy != 'none' else [],
    }


@pytest.fixture(params=auth_strategy_params)
def openapi_route_authentication(request):
    return request.param, {
        'openapi': '3.0.3',
        'info': {},
        "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test': {
                'POST': {
                    "summary": f"Test {request.param} with query parameters",
                    "description": f"Test {request.param} with query parameters",
                    "operationId": "testParams",
                    "security": [
                        {'auth': []}
                    ] if request.param.strategy != 'none' else [],
                    "responses": {
                        "200": {
                            "description": "echoes back the params values",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object", "properties": {"param": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "securitySchemes": {
                'auth': request.param.config
            }
        } if request.param.strategy != 'none' else {}
    }


illegal_character_names = [
    ('api/test', 'api_test'),
    ('$api_test', '_api_test'),
    ('-test', '_test'),
    ('+test', '_test'),
    ('+_/test', '_test')
]


@pytest.fixture(params=illegal_character_names)
def openapi_illegal_operationid_characters(request):
    return request.param[0], request.param[1], {
        'openapi': '3.0.3',
        'info': {},
        "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test': {
                'POST': {
                    "summary": f"Test {request.param[0]} with query parameters",
                    "description": f"Test {request.param[0]} with query parameters",
                    "operationId": f"{request.param[0]}",
                    "responses": {
                        "200": {
                            "description": "echoes back the params values",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object", "properties": {"param": {"type": "string"}}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }


############################################################
## Basic functional tests
############################################################
@pytest.mark.asyncio
async def test_all_supported_http_methods(mocker, snapshot, openapispec_for_all_http_methods):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    method, openapispec = openapispec_for_all_http_methods

    tool = create_openapi_json_tool(
        openapispec,
        http_path='/test',
        http_method=method
    )
    snapshot.assert_match(json.loads(tool.dumps_spec()))
    try:
        await tool(query_param='potato')
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_all_supported_parameter_in_methods_except_body(mocker, snapshot, openapispec_for_in_parameter_locations):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    in_location, openapispec = openapispec_for_in_parameter_locations

    tool = create_openapi_json_tool(
        openapispec,
        http_path='/test' if in_location != 'path' else '/test/{param}',
        http_method='POST'
    )
    snapshot.assert_match(json.loads(tool.dumps_spec()))
    try:
        await tool(param='potato')
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_body_parameters(mocker, snapshot):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        {
            'openapi': '3.0.3',
            'info': {},
            "servers": [
                {
                "url": "https://{host}:{port}",
                "description": "Your API server (with https enabled)",
                "variables": {
                    "host": {
                    "default": "",
                    "description": "Hostname of the API server"
                    },
                    "port": {
                    "default": "443",
                    "description": "Port of the API server"
                    }
                }
                }
            ],
            'paths': {
                '/test': {
                    'POST': {
                        "summary": f"Test requestBody parameters",
                        "description": f"Test requestBody parameters",
                        "operationId": "testParams",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "param": {
                                                "type": "number",
                                                "example": 25
                                            }
                                        },
                                        "required": [
                                            "param"
                                        ]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "echoes back the params values",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object", "properties": {"param": {"type": "string"}}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        http_path='/test',
        http_method='POST'
    )
    snapshot.assert_match(json.loads(tool.dumps_spec()))
    try:
        await tool(requestBody={'param': 'potato'})
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_global_authentication(mocker, snapshot, openapi_global_authentication):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    auth, openapispec = openapi_global_authentication

    if auth.strategy != 'none':
        tool = create_openapi_json_tool(
            openapispec,
            http_path='/test',
            http_method='POST'
        )
    else:
        tool = create_openapi_json_tool(
            openapispec,
            http_path='/test',
            http_method='POST'
        )
    snapshot.assert_match(json.loads(tool.dumps_spec()))

    try:
        await tool()
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_route_authentication(mocker, snapshot, openapi_route_authentication):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    auth, openapispec = openapi_route_authentication

    if auth.strategy != 'none':
        tool = create_openapi_json_tool(
            openapispec,
            http_path='/test',
            http_method='POST'
        )
    else:
        tool = create_openapi_json_tool(
            openapispec,
            http_path='/test',
            http_method='POST',
        )

    try:
        await tool()
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_adds_app_id_to_binding(mocker):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        {
            'openapi': '3.0.3',
            'info': {},
            "servers": [
                {
                "url": "https://{host}:{port}",
                "description": "Your API server (with https enabled)",
                "variables": {
                    "host": {
                    "default": "",
                    "description": "Hostname of the API server"
                    },
                    "port": {
                    "default": "443",
                    "description": "Port of the API server"
                    }
                }
                }
            ],
            'paths': {
                '/test': {
                    'POST': {
                        "summary": f"Test requestBody parameters",
                        "description": f"Test requestBody parameters",
                        "operationId": "testParams",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "param": {
                                                "type": "number"
                                            }
                                        },
                                        "required": [
                                            "param"
                                        ]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "echoes back the params values",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object", "properties": {"param": {"type": "string"}}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        http_path='/test',
        http_method='POST',
        connection_id='connectionId'
    )
    assert tool.__tool_spec__.binding.openapi.connection_id == 'connectionId'


@pytest.mark.asyncio
async def test_should_escape_illegal_characters_in_operation_id(mocker, openapi_illegal_operationid_characters):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    _, expected, spec = openapi_illegal_operationid_characters

    tool = create_openapi_json_tool(spec, http_path='/test', http_method='POST')
    spec = json.loads(tool.dumps_spec())
    assert spec['name'] == expected


##################################################################
##  More comprehensive "real world" scenarios based on testitall
##################################################################
@pytest.mark.asyncio
async def test_http_get_with_basic_auth(mocker, snapshot, testitall):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        testitall,
        http_path='/test',
        http_method='GET'
    )
    assert tool.__doc__ == 'TEST GET'
    snapshot.assert_match(json.loads(tool.dumps_spec()))

    try:
        await tool()
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_http_get_with_api_key_auth(mocker, snapshot, testitall):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        testitall,
        http_path='/test',
        http_method='GET'
    )
    assert tool.__doc__ == 'TEST GET'
    snapshot.assert_match(json.loads(tool.dumps_spec()))

    try:
        await tool()
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_http_post_with_header_query_and_path_params(mocker, snapshot, testitall):
    expected_response = {
        'path_param': 'potato',
        'header_param': 'tomato',
        'query_param': 'bacon'
    }
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        testitall,
        http_path='/test/params/{path_param}',
        http_method='POST'
    )
    assert tool.__doc__ == 'Test we handle params  path, query, header'
    snapshot.assert_match(json.loads(tool.dumps_spec()))

    try:
        await tool(
            path_param='potato',
            header_param='tomato',
            query_param='bacon'
        )
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.mark.asyncio
async def test_http_put_with_json_request_body(mocker, snapshot, testitall):
    expected_response = {
        'status': 'put it'
    }
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        testitall,
        http_path='/test',
        http_method='PUT'
    )
    assert tool.__doc__ == 'TEST PUT'
    snapshot.assert_match(json.loads(tool.dumps_spec()))

    try:
        await tool(
            some_content='potato',
            requestBody={
                'some_content': 'potato'
            }
        )
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


@pytest.fixture
def openapi_wxo_file_spec():
    return {
        'openapi': '3.0.3',
        'info': {},
        "servers": [
            {
                "url": "https://{host}:{port}",
                "description": "Your API server (with https enabled)",
                "variables": {
                    "host": {
                        "default": "",
                        "description": "Hostname of the API server"
                    },
                    "port": {
                        "default": "443",
                        "description": "Port of the API server"
                    }
                }
            }
        ],
        'paths': {
            '/test/wxofile': {
                'POST': {
                    'tags': [
                        'API'
                    ],
                    'summary': 'Test HTTP POST WxO File',
                    'description': 'TEST POST WxO File',
                    'operationId': 'testPostWxoFile',
                    'requestBody': {
                        'content': {
                            'application/json': {
                                'schema': {
                                    "type": "object",
                                    "properties": {
                                        "file_url_input": {
                                            "type": "string",
                                            "format": "wxo-file"
                                        }
                                    }
                                }
                            }
                        }
                    },
                    'responses': {
                        '200': {
                            'description': 'POST response',
                            'content': {
                                'application/json': {
                                    'schema': {
                                        'type': 'string',
                                        'format': 'wxo-file'
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }


@pytest.mark.asyncio
async def test_wxo_file_format(mocker, snapshot, openapi_wxo_file_spec):
    expected_response = 'https://a-mock-s3-presigned-url'
    AsyncClient, requests = get_mock_async_client(
        respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)
    tool = create_openapi_json_tool(
        openapi_wxo_file_spec,
        http_path='/test/wxofile',
        http_method='POST'
    )
    spec = json.loads(tool.dumps_spec())
    assert spec['input_schema']['properties']['__requestBody__']['properties']['file_url_input']['type'] == 'string'
    assert spec['input_schema']['properties']['__requestBody__']['properties']['file_url_input']['format'] == 'wxo-file'
    assert spec['output_schema']['type'] == 'string'
    assert spec['output_schema']['format'] == 'wxo-file'
    snapshot.assert_match(spec)


@pytest.fixture
def openapi_async_callback_spec():
    return {
        'openapi': '3.0.3',
        'info': {},
        "servers": [
            {
            "url": "https://{host}:{port}",
            "description": "Your API server (with https enabled)",
            "variables": {
                "host": {
                "default": "",
                "description": "Hostname of the API server"
                },
                "port": {
                "default": "443",
                "description": "Port of the API server"
                }
            }
            }
        ],
        'paths': {
            '/test': {
                'POST': {
                    "summary": "Test async with callback",
                    "description": "Test async with callback",
                    "operationId": "testAsyncCallback",
                    "parameters": [
                        {
                            "in": "header",
                            "name": "callbackUrl",
                            "description": "The callback url for sending the response",
                            "required": True,
                            "schema": {
                                "type": "string"
                            }
                        }
                    ],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "param": {
                                            "type": "string"
                                        }
                                    },
                                    "required": [
                                        "param"
                                    ]
                                }
                            }
                        }
                    },
                    "callbacks": {
                        "callback": {
                            "{$request.header.callbackUrl}": {
                                "POST": {
                                    "requestBody": {
                                        "content": {
                                            "application/json": {
                                                "schema": {
                                                    "type": "object",
                                                    "properties": {
                                                        "result": {
                                                            "type": "string"
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    },
                                    "responses": {
                                        "200": {
                                            "description": "Callback response"
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Success response",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {
                                                "type": "string"
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }


@pytest.mark.asyncio
async def test_async_spec_with_callback(mocker, snapshot, openapi_async_callback_spec):
    expected_response = {'status': 'got it'}
    AsyncClient, requests = get_mock_async_client(respond_with=MockResponse(json=expected_response))
    mocker.patch('httpx.AsyncClient', AsyncClient)

    tool = create_openapi_json_tool(
        openapi_async_callback_spec,
        http_path='/test',
        http_method='POST'
    )

    spec = json.loads(tool.dumps_spec())
    snapshot.assert_match(spec)
    
    # Test 1: Verify callback exists and has correct structure
    assert spec['binding']['openapi']['callback'] is not None
    assert spec['binding']['openapi']['callback']['callback_url'] == '{$request.header.callbackUrl}'
    
    # Test 2: Verify acknowledgement field exists in OpenApiToolBinding
    assert 'acknowledgement' in spec['binding']['openapi']
    assert spec['binding']['openapi']['acknowledgement'] is not None
    assert 'output_schema' in spec['binding']['openapi']['acknowledgement']
    
    try:
        await tool()
        assert False, 'should have thrown'
    except RuntimeError as e:
        assert 'only available when deployed' in str(e), 'should show runtime message if called'


# ─────────────────────────────────────────────────────────────────────────────
# ADR rfc-0626 — x-ibm-orchestrate-inject-context parsing
# ─────────────────────────────────────────────────────────────────────────────

def _inject_context_spec(req_path: str = None, resp_path: str = None) -> dict:
    """Minimal OpenAPI spec with x-ibm-orchestrate-inject-context on POST /tool."""
    inject_ext = {}
    if req_path:
        inject_ext['request_body_path'] = req_path
    if resp_path:
        inject_ext['response_body_path'] = resp_path

    op = {
        'operationId': 'my_tool',
        'summary': 'Test context injection',
        'description': 'Verifies ADR rfc-0626 context path parsing',
        'requestBody': {
            'required': True,
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {'input_a': {'type': 'string'}},
                    }
                }
            },
        },
        'responses': {
            '200': {
                'description': 'OK',
                'content': {
                    'application/json': {
                        'schema': {
                            'type': 'object',
                            'properties': {'success': {'type': 'boolean'}},
                        }
                    }
                },
            }
        },
    }
    if inject_ext:
        op['x-ibm-orchestrate-inject-context'] = inject_ext

    return {
        'openapi': '3.0.3',
        'info': {'title': 'Test', 'version': '1.0.0'},
        'servers': [{'url': 'http://localhost:8901'}],
        'paths': {'/tool': {'post': op}},
    }


def test_inject_context_paths_parsed_into_binding():
    """Both context paths are read from x-ibm-orchestrate-inject-context and
    written into binding.openapi so TRM can inject/extract context at runtime."""
    tool = create_openapi_json_tool(
        _inject_context_spec(req_path='$.context', resp_path='$.context_update'),
        http_path='/tool',
        http_method='POST',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.context_request_body_path == '$.context', (
        f"Expected '$.context', got {binding.context_request_body_path!r}"
    )
    assert binding.context_response_body_path == '$.context_update', (
        f"Expected '$.context_update', got {binding.context_response_body_path!r}"
    )


def test_inject_context_only_request_path():
    """Only request_body_path set — response path stays None."""
    tool = create_openapi_json_tool(
        _inject_context_spec(req_path='$.ctx'),
        http_path='/tool',
        http_method='POST',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.context_request_body_path == '$.ctx'
    assert binding.context_response_body_path is None


def test_inject_context_extension_absent_leaves_paths_none():
    """No x-ibm-orchestrate-inject-context → both fields stay None (normal tools unaffected)."""
    tool = create_openapi_json_tool(
        _inject_context_spec(),  # no extension
        http_path='/tool',
        http_method='POST',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.context_request_body_path is None
    assert binding.context_response_body_path is None


def _meta_spec(meta_ext=None, audience_ext=None):
    op = {
        'operationId': 'get_balance',
        'description': 'Get the account balance.',
        'responses': {'200': {'description': 'ok', 'content': {'application/json': {'schema': {'type': 'object'}}}}},
    }
    if meta_ext is not None:
        op['x-ibm-orchestrate-meta'] = meta_ext
    if audience_ext is not None:
        op['x-ibm-orchestrate-audience'] = audience_ext
    return {
        'openapi': '3.0.3',
        'info': {'title': 'Test', 'version': '1.0.0'},
        'servers': [{'url': 'http://localhost:8901'}],
        'paths': {'/balance': {'get': op}},
    }


def test_meta_extension_parsed_into_binding():
    """x-ibm-orchestrate-meta and x-ibm-orchestrate-audience are written to
    binding.openapi so TRM can read _meta / audience from the response."""
    tool = create_openapi_json_tool(
        _meta_spec(
            {'response_header': True, 'response_body_path': '$._meta'},
            {'response_header': True, 'response_body_path': '$.audience'},
        ),
        http_path='/balance',
        http_method='GET',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.meta_response_header is True
    assert binding.meta_response_body_path == '$._meta'
    assert binding.audience_response_header is True
    assert binding.audience_response_body_path == '$.audience'


def test_audience_is_not_read_from_meta_extension():
    """Audience is its own extension: audience keys under x-ibm-orchestrate-meta are ignored."""
    tool = create_openapi_json_tool(
        _meta_spec({'audience_response_header': True, 'audience_response_body_path': '$.audience'}),
        http_path='/balance',
        http_method='GET',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.audience_response_header is None
    assert binding.audience_response_body_path is None


def test_meta_extension_partial():
    """Only the fields present are set; the rest stay None."""
    tool = create_openapi_json_tool(
        _meta_spec({'response_body_path': '$.orchestrate'}),
        http_path='/balance',
        http_method='GET',
    )
    binding = tool.__tool_spec__.binding.openapi
    assert binding.meta_response_body_path == '$.orchestrate'
    assert binding.meta_response_header is None
    assert binding.audience_response_header is None
    assert binding.audience_response_body_path is None


def test_meta_extension_absent_leaves_fields_none():
    """No x-ibm-orchestrate-meta → all four fields stay None and are not sent."""
    tool = create_openapi_json_tool(_meta_spec(), http_path='/balance', http_method='GET')
    binding = tool.__tool_spec__.binding.openapi
    assert binding.meta_response_header is None
    assert binding.meta_response_body_path is None
    assert binding.audience_response_header is None
    assert binding.audience_response_body_path is None
    dumped = binding.model_dump(exclude_none=True)
    assert not any(k.startswith(('meta_', 'audience_')) for k in dumped)



# ---------------------------------------------------------------------------
# SSRF prevention tests (CVE #100271 / PVR0899649)
# Verify that remote $ref values inside a locally-supplied OpenAPI spec are
# blocked by _ssrf_safe_loader before any outbound network request is made.
# ---------------------------------------------------------------------------


def _minimal_spec_with_ref(ref_value: str, extra_top_level: dict = None) -> dict:
    """Return a minimal valid OpenAPI 3.0 spec whose 200-response schema uses the given $ref."""
    spec = {
        "openapi": "3.0.0",
        "info": {"title": "ssrf-test", "version": "1.0.0"},
        "paths": {
            "/ping": {
                "get": {
                    "operationId": "ping",
                    "description": "probe",
                    "responses": {
                        "200": {
                            "description": "ok",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": ref_value}
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    if extra_top_level:
        spec.update(extra_top_level)
    return spec


class TestSSRFPrevention:
    """Regression suite for CWE-918 SSRF via remote $ref in OpenAPI specs."""

    def test_remote_http_ref_is_blocked(self, mocker):
        """A $ref pointing at an http:// URL must raise and never reach the
        network.  Confirms the direct-remote-ref attack variant is blocked
        (reproducer: spec3b.json from PVR0899649).

        jsonref wraps our BadRequest in JsonRefError; we assert on the cause
        to confirm the right code path was hit and that no network call was
        made.
        """
        requests_get = mocker.patch("requests.get")
        httpx_client = mocker.patch("httpx.AsyncClient")

        spec = _minimal_spec_with_ref("http://127.0.0.1:9999/internal/secret")

        with pytest.raises(jsonref.JsonRefError) as exc_info:
            create_openapi_json_tool(spec, http_path="/ping", http_method="GET")

        assert isinstance(exc_info.value.__cause__, BadRequest)
        assert "is not permitted" in str(exc_info.value.__cause__)
        requests_get.assert_not_called()
        httpx_client.assert_not_called()

    def test_remote_https_ref_is_blocked(self, mocker):
        """Same as the http variant but with https:// — both schemes must be blocked."""
        requests_get = mocker.patch("requests.get")

        spec = _minimal_spec_with_ref("https://attacker.example.com/schema.json")

        with pytest.raises(jsonref.JsonRefError) as exc_info:
            create_openapi_json_tool(spec, http_path="/ping", http_method="GET")

        assert isinstance(exc_info.value.__cause__, BadRequest)
        assert "is not permitted" in str(exc_info.value.__cause__)
        requests_get.assert_not_called()

    def test_remote_id_relative_ref_is_blocked(self, mocker):
        """A $id that sets a remote base URI combined with a relative $ref must
        also be blocked.  Confirms the $id-induced base-URI attack variant is
        blocked (spec.json reproducer from PVR0899649).

        jsonschema=True makes jsonref honour $id as the base URI, so the
        relative ref resolves to http://127.0.0.1:9999/subschema.json before
        the loader is ever called.
        """
        requests_get = mocker.patch("requests.get")

        spec = _minimal_spec_with_ref(
            "subschema.json",
            extra_top_level={"$id": "http://127.0.0.1:9999/"}
        )

        with pytest.raises(jsonref.JsonRefError) as exc_info:
            create_openapi_json_tool(spec, http_path="/ping", http_method="GET")

        assert isinstance(exc_info.value.__cause__, BadRequest)
        assert "is not permitted" in str(exc_info.value.__cause__)
        requests_get.assert_not_called()

    def test_fragment_ref_still_works(self):
        """An in-document fragment $ref (#/components/schemas/...) must continue
        to resolve correctly — the safe loader is never called for these."""
        spec = {
            "openapi": "3.0.0",
            "info": {"title": "fragment-test", "version": "1.0.0"},
            "components": {
                "schemas": {
                    "Pong": {
                        "type": "object",
                        "properties": {"message": {"type": "string"}}
                    }
                }
            },
            "paths": {
                "/ping": {
                    "get": {
                        "operationId": "ping",
                        "description": "probe",
                        "responses": {
                            "200": {
                                "description": "ok",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/Pong"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        # Must not raise — fragment refs are resolved in-document by jsonref
        tool = create_openapi_json_tool(spec, http_path="/ping", http_method="GET")
        assert tool is not None
