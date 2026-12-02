# Look up a public ADK guide

Use this Python tool to find a watsonx Orchestrate ADK guide by topic and return its title, URL and a Markdown excerpt of up to 600 characters. It sends the topic to public search providers and the selected URL to a public extraction provider. Use public topics only.

The tool uses WebRouter's keyless routes. It accepts HTTPS URLs on the ADK documentation host and prefers an unversioned result. When a source URL contains `/_releases/`, the excerpt describes that release.

## Run it locally

From this directory, start a fresh Python 3.12 virtual environment and install the ADK and example dependency.

```sh
python -m pip install ibm-watsonx-orchestrate==2.20.0 -r requirements.txt
```

Discover the decorated tool with the ADK's Python loader and call it.

```python
from ibm_watsonx_orchestrate.agent_builder.tools.utils import extract_python_tools

[lookup] = extract_python_tools(
    "tools/adk_docs.py", requirements_file="requirements.txt"
)
print(lookup(topic="Python tool decorator").content)
```

The local call needs internet access for search and extraction. The offline tests exercise tool discovery, source selection and the returned excerpt.

```sh
python -m unittest discover -s tests
```
