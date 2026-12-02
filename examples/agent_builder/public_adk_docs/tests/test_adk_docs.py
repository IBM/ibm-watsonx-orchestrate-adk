import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ibm_watsonx_orchestrate.agent_builder.tools.utils import extract_python_tools
from web_router import ConfigurationError, WebRouter

ROOT = Path(__file__).resolve().parents[1]
DOCS = "https://developer.watson-orchestrate.ibm.com"
CURRENT = DOCS + "/tools/create_tool"
VERSIONED = DOCS + "/_releases/1.15.0/tools/create_tool"
TEXT = "A Python function decorated with the tool decorator becomes an ADK tool."


def search_results(urls):
    return SimpleNamespace(
        results=[SimpleNamespace(title="Create a tool", url=url) for url in urls]
    )


class DocumentationToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        [cls.lookup] = extract_python_tools(
            str(ROOT / "tools/adk_docs.py"),
            requirements_file=str(ROOT / "requirements.txt"),
        )

    def test_citation_and_isolated_router(self):
        def search(router, query, **kwargs):
            with self.assertRaises(ConfigurationError):
                router.get_provider("brave")
            self.assertIn("site:developer.watson-orchestrate.ibm.com", query)
            return search_results([VERSIONED, CURRENT])

        contents = "# Menu\n\n[Navigation](https://example.org)\n\n" + TEXT * 20
        result = SimpleNamespace(
            documents=[SimpleNamespace(url=CURRENT, content=contents)]
        )
        with (
            tempfile.TemporaryDirectory() as home,
            patch.dict(
                os.environ,
                {"HOME": home, "BRAVE_SEARCH_API_KEY": "synthetic-example"},
                clear=True,
            ),
        ):
            with WebRouter(use_environment=True) as control:
                self.assertEqual(control.get_provider("brave").name, "brave")
            with (
                patch.object(WebRouter, "search", search),
                patch.object(WebRouter, "extract", return_value=result) as extract,
            ):
                answer = self.lookup(topic="Python tool decorator").content
        extract.assert_called_once_with(CURRENT, format="markdown", timeout=45)
        self.assertEqual(
            answer,
            {"title": "Create a tool", "url": CURRENT, "excerpt": (TEXT * 20)[:600]},
        )

    def test_off_host_and_non_https_search_results(self):
        urls = [
            "http://" + CURRENT[8:],
            DOCS + ".example.org/tools",
            DOCS + ":8080/tools",
            "https://example.org/",
        ]
        with (
            patch.object(WebRouter, "search", return_value=search_results(urls)),
            patch.object(WebRouter, "extract") as extract,
            self.assertRaisesRegex(ValueError, "no matching IBM documentation"),
        ):
            self.lookup(topic="Python decorator")
        extract.assert_not_called()

    def test_empty_topic_and_absent_matching_prose(self):
        with patch.object(WebRouter, "search") as search:
            with self.assertRaisesRegex(ValueError, "documentation topic"):
                self.lookup(topic=" ")
            search.assert_not_called()
        irrelevant = SimpleNamespace(
            documents=[SimpleNamespace(url=CURRENT, content=TEXT)]
        )
        with (
            patch.object(WebRouter, "search", return_value=search_results([CURRENT])),
            patch.object(WebRouter, "extract", return_value=irrelevant),
            self.assertRaisesRegex(ValueError, "no prose matching"),
        ):
            self.lookup(topic="observability")

    def test_versioned_source_and_mismatched_document(self):
        wrong = SimpleNamespace(documents=[SimpleNamespace(url=CURRENT, content=TEXT)])
        right = SimpleNamespace(
            documents=[SimpleNamespace(url=VERSIONED, content=TEXT)]
        )
        with (
            patch.object(WebRouter, "search", return_value=search_results([VERSIONED])),
            patch.object(WebRouter, "extract", side_effect=[wrong, right]),
        ):
            with self.assertRaisesRegex(ValueError, "could not be read"):
                self.lookup(topic="Python tool decorator")
            self.assertEqual(
                self.lookup(topic="Python tool decorator").content["url"], VERSIONED
            )
