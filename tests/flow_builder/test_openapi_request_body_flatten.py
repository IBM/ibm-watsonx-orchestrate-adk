"""
Tests for flattening the OpenAPI '__requestBody__' wrapper when a flow tool node
is created from a tool spec (ToolRequestBody).

Regression: the wrapper and the body shared the same title (e.g. '<flow>_input'),
so registering schemas overwrote the body with the wrapper and produced a circular
'$ref' in the generated flow JSON.
"""

from unittest.mock import MagicMock, patch

import pytest

from ibm_watsonx_orchestrate.agent_builder.tools.types import (
    JsonSchemaObject,
    ToolPermission,
    ToolRequestBody,
    ToolSpec,
)
from ibm_watsonx_orchestrate.flow_builder.flows import FlowFactory
from ibm_watsonx_orchestrate.flow_builder.utils import _get_json_schema_obj


def _body(required=None, properties=None, title="generate_rca_summary_input"):
    return JsonSchemaObject(
        type="object",
        title=title,
        in_field="body",
        properties=properties
        if properties is not None
        else {
            "invoice_id": JsonSchemaObject(type="string", title="Invoice Id"),
            "po_numbers": JsonSchemaObject(
                type="array", title="Po Numbers", items=JsonSchemaObject(type="string")
            ),
        },
        required=required if required is not None else ["invoice_id"],
    )


def _wrapped(body, extra_props=None, extra_required=None):
    props = dict(extra_props or {})
    props["__requestBody__"] = body
    return ToolRequestBody(
        type="object",
        properties=props,
        required=list(extra_required or []) + ["__requestBody__"],
    )


class TestGetJsonSchemaObjRequestBody:
    def test_type_object_is_preserved(self):
        """exclude_defaults must not drop the default type='object' of ToolRequestBody."""
        spec = ToolRequestBody(
            type="object",
            properties={"a": JsonSchemaObject(type="string")},
            required=["a"],
        )
        obj = _get_json_schema_obj("input", spec, True)
        assert obj.type == "object"

    def test_request_body_is_flattened(self):
        obj = _get_json_schema_obj("input", _wrapped(_body()), True)

        assert obj.type == "object"
        assert "__requestBody__" not in obj.properties
        assert set(obj.properties) == {"invoice_id", "po_numbers"}
        assert obj.required == ["invoice_id"]

    def test_request_body_flattened_alongside_parameters(self):
        spec = _wrapped(
            _body(),
            extra_props={"query_limit": JsonSchemaObject(type="integer", title="limit")},
            extra_required=["query_limit"],
        )
        obj = _get_json_schema_obj("input", spec, True)

        assert set(obj.properties) == {"limit", "invoice_id", "po_numbers"}
        assert obj.required == ["limit", "invoice_id"]

    def test_required_not_duplicated(self):
        spec = _wrapped(_body(required=["invoice_id"]), extra_props={
            "invoice_id": JsonSchemaObject(type="string")
        }, extra_required=["invoice_id"])
        obj = _get_json_schema_obj("input", spec, True)

        assert obj.required.count("invoice_id") == 1

    def test_source_spec_is_not_mutated(self):
        spec = _wrapped(_body())
        _get_json_schema_obj("input", spec, True)

        assert list(spec.properties) == ["__requestBody__"]
        assert spec.required == ["__requestBody__"]

    def test_not_flattened_without_openapi_decode(self):
        obj = _get_json_schema_obj("input", _wrapped(_body()), False)
        assert "__requestBody__" in obj.properties

    @pytest.mark.parametrize(
        "body",
        [
            JsonSchemaObject(type="string", title="payload", in_field="body"),
            JsonSchemaObject(type="object", title="empty", in_field="body"),
            JsonSchemaObject(type="object", title="empty", in_field="body", properties={}),
            JsonSchemaObject(type="array", title="list", in_field="body",
                             items=JsonSchemaObject(type="string")),
        ],
        ids=["string", "object-no-props", "object-empty-props", "array"],
    )
    def test_fallback_keeps_wrapper_for_non_flattenable_body(self, body):
        """Bodies that are not objects with properties are left untouched."""
        obj = _get_json_schema_obj("input", _wrapped(body), True)

        assert "__requestBody__" in obj.properties
        assert obj.required == ["__requestBody__"]

    def test_spec_without_request_body_is_unchanged(self):
        spec = ToolRequestBody(
            type="object",
            properties={"path_id": JsonSchemaObject(type="string")},
            required=["path_id"],
        )
        obj = _get_json_schema_obj("input", spec, True)

        assert list(obj.properties) == ["id"]
        assert obj.required == ["id"]

    def test_empty_request_body_spec(self):
        """Tool with no parameters at all (properties/required default to empty)."""
        obj = _get_json_schema_obj("input", ToolRequestBody(), True)

        assert obj.type == "object"
        assert not obj.properties
        assert not obj.required


class TestFlowToolNodeWithOpenApiRequestBody:
    def setup_method(self):
        self.tool_client = MagicMock()
        self._patch = patch(
            "ibm_watsonx_orchestrate.flow_builder.flows.flow.instantiate_client",
            return_value=self.tool_client,
        )
        self._patch.start()

    def teardown_method(self):
        self._patch.stop()

    def _register_tool(self, name, input_schema):
        spec = ToolSpec(name=name, description="d", permission=ToolPermission.READ_ONLY, input_schema=input_schema)
        self.tool_client.get_draft_by_name.return_value = [
            spec.model_dump(mode="json", exclude_none=True, by_alias=True)
        ]

    def test_no_circular_reference_in_generated_schemas(self):
        """The node title equals the body title ('<name>_input'): the original failure mode."""
        self._register_tool("generate_rca_summary", _wrapped(_body()))

        flow = FlowFactory.create_flow(name="test_flow")
        flow.tool("generate_rca_summary")
        schemas = flow.to_json()["schemas"]

        schema = schemas["generate_rca_summary_input"]
        assert schema["type"] == "object"
        assert set(schema["properties"]) == {"invoice_id", "po_numbers"}
        assert schema["required"] == ["invoice_id"]
        assert "__requestBody__" not in schema["properties"]

        # no property may reference the schema it lives in
        for prop in schema["properties"].values():
            assert prop.get("$ref") != "#/schemas/generate_rca_summary_input"

    def test_node_input_schema_refs_flattened_schema(self):
        self._register_tool("generate_rca_summary", _wrapped(_body()))

        flow = FlowFactory.create_flow(name="test_flow")
        flow.tool("generate_rca_summary")
        flow_json = flow.to_json()

        node_spec = flow_json["nodes"]["generate_rca_summary"]["spec"]
        assert node_spec["input_schema"] == {"$ref": "#/schemas/generate_rca_summary_input"}
