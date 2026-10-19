import pytest
from pydantic import ValidationError

# FlowFactory must be imported before flow_builder.types to break a circular
# import: types.py → flows/constants.py → flows/__init__.py → types.py.
# Without this, pytest collection raises ImportError on this module.
from ibm_watsonx_orchestrate.flow_builder.flows import FlowFactory  # noqa: F401
from ibm_watsonx_orchestrate.flow_builder.types import (
    DocProcInput,
    DocumentProcessingCommonInput,
    PageRange,
)


class TestPageRangeValidation:
    """PageRange is used at invocation time to restrict which pages DPS processes.
    Invalid ranges should be rejected immediately on construction."""

    def test_start_zero_raises(self):
        with pytest.raises(ValidationError, match="Page range start must be >= 1"):
            PageRange(start=0, end=5)

    def test_start_negative_raises(self):
        with pytest.raises(ValidationError, match="Page range start must be >= 1"):
            PageRange(start=-3, end=5)

    def test_end_before_start_raises(self):
        with pytest.raises(ValidationError, match="Page range end .* must be >= start"):
            PageRange(start=5, end=3)

    def test_end_equals_start_is_valid(self):
        pr = PageRange(start=3, end=3)
        assert pr.start == 3
        assert pr.end == 3

    def test_valid_range(self):
        pr = PageRange(start=1, end=10)
        assert pr.start == 1
        assert pr.end == 10


class TestDocProcInputPageCountLimit:
    """page_range on DocProcInput / DocumentProcessingCommonInput restricts the
    page count sent to DPS. Tests verify that invalid ranges are rejected."""

    def test_input_with_invalid_page_range_start_zero_raises(self):
        with pytest.raises(ValidationError, match="Page range start must be >= 1"):
            DocProcInput(page_range=PageRange(start=0, end=10))

    def test_input_with_invalid_page_range_end_before_start_raises(self):
        with pytest.raises(ValidationError, match="Page range end .* must be >= start"):
            DocProcInput(page_range=PageRange(start=10, end=5))

    def test_input_with_valid_page_range_accepted(self):
        inp = DocProcInput(page_range=PageRange(start=1, end=5))
        assert inp.page_range.start == 1
        assert inp.page_range.end == 5

    def test_input_page_range_none_accepted(self):
        inp = DocProcInput(page_range=None)
        assert inp.page_range is None

    def test_common_input_with_invalid_page_range_raises(self):
        with pytest.raises(ValidationError, match="Page range start must be >= 1"):
            DocumentProcessingCommonInput(page_range=PageRange(start=0, end=3))


class TestDocProcInputDocumentRef:
    """document_ref is declared as bytes|WXOFile|None. Tests verify the field
    accepts valid binary content and rejects non-bytes values."""

    def test_document_ref_bytes_accepted(self):
        inp = DocProcInput(document_ref=b"some-binary-document-ref")
        assert inp.document_ref == b"some-binary-document-ref"

    def test_document_ref_none_accepted(self):
        inp = DocProcInput(document_ref=None)
        assert inp.document_ref is None

    def test_document_ref_integer_raises(self):
        with pytest.raises(TypeError):
            DocProcInput(document_ref=12345)


class TestDocProcInputDocumentRefSchema:
    """MIME type enforcement is downstream (DPS). Tests verify the schema
    exposes the correct format annotation so file pickers treat it as a
    binary/file input rather than a plain string."""

    def test_document_ref_field_has_binary_format(self):
        schema = DocProcInput.model_json_schema()
        doc_ref_schema = schema.get("properties", {}).get("document_ref", {})
        # "binary" format signals that this field accepts a file upload, not a plain string
        assert doc_ref_schema.get("format") == "binary"

    def test_document_ref_accepts_pdf_bytes(self):
        pdf_bytes = b"%PDF-1.4 fake pdf content"
        inp = DocProcInput(document_ref=pdf_bytes)
        assert inp.document_ref == pdf_bytes

    def test_document_ref_accepts_png_bytes(self):
        png_bytes = b"\x89PNG\r\n\x1a\n fake png header"
        inp = DocProcInput(document_ref=png_bytes)
        assert inp.document_ref == png_bytes


