# watsonx Orchestrate Skills

This directory contains Skills for working with the IBM watsonx Orchestrate Agent Development Kit (ADK). These skills provide expert guidance and assistance for the **end-to-end lifecycle of enterprise automation and agent solutions**—from business requirements, solution architecture, and SOPs, to watsonx Orchestrate (wxO) implementation, post-build analysis and documentation, telemetry-based debugging, evaluation of agent instructions for production readiness, and customer care MCP server development.

---

## Important Notes on Using Skills

**Model Interpretation:** Skill outputs are subject to interpretation by different LLM models. For best results, use a **coding agent with access to a frontier model** (e.g., IBM Bob, Claude 4.5 Sonnet, GPT-5.5, or equivalent) when working with these skills, as coding agents have tool access and stronger reasoning capabilities for complex analysis and generation tasks.

**Using Skill Outputs:** All skill outputs (documentation, evaluations, implementations, analyses) are provided **as-is** and should be used as **guides and starting points** rather than treated as absolute or final deliverables. Different models may produce different results based on their interpretation. Review and validate all outputs in the context of your specific requirements and use cases.

---

## Overview

This skill set covers the complete journey of building enterprise AI agent solutions:

1. **solution-architect** - Transforms business problems into structured solution architectures with executive summaries, technical designs, and implementation roadmaps. Creates the foundation for SOP development.

2. **sop-builder** - Converts technical procedures and workflows (e.g., BPMN, Langflow, n8n) into business-readable Standard Operating Procedures with plain-language descriptions, Mermaid diagrams, and detailed process documentation.

3. **wxo-builder** - Implements production-ready watsonx Orchestrate solutions from SOPs or prompts, generating agents, tools, flows, and knowledge bases following ADK best practices and project structures.

4. **wxo-analyzer** - Reverse-engineers existing wxO projects to produce comprehensive documentation, relationship diagrams, and anti-pattern analysis across enterprise AI failure modes for auditing and onboarding.

5. **telemetry-analyzer** - Exports and analyzes agent telemetry traces from watsonx Orchestrate (OTel or Langfuse JSON) to produce structured bug reports with root-cause analysis, fix recommendations, and conversational flow reports.

6. **agent-instructions-evaluator** - Evaluates agent instructions for operational achievability in production settings, scoring across five dimensions and surfacing hidden state, conflicting rules, and brittle phrasing before deployment.

7. **customercare-mcp-builder** - Expert guide for building production-ready MCP servers for customer care agents, covering transaction patterns, widget types, context management, agent handoff, and complete reference implementations.

8. **agentic-workflow-advisor** - Performs static architecture analysis of watsonx Orchestrate agentic workflow JSON artefacts, running 6 detection checks and returning a prioritised report grouped by High, Medium, and Low impact.

9. **wxo-test-case-generation** - Guides the full test-case generation lifecycle: discovering scenario families, proposing concrete tests, clarifying intent, and producing validated unified test case JSON files with tool-call steps and LLM assertions.

10. **wxo-validate-test-case** - Validates unified test case JSON files against a live watsonx Orchestrate agent by directing the agent through the declared tool chain, classifying failures, and offering remediation for bad test cases.

Together, these skills create a **closed-loop system** for designing, building, documenting, debugging, evaluating, and maintaining enterprise-grade watsonx Orchestrate solutions — including a dedicated **architecture advisor** for pre-deployment workflow review and a complete **test case authoring and validation** pipeline for agent quality assurance.

---

## Available Skills

### 1. solution-architect
**Location:** `solution-architect/SKILL.md`

Focuses on turning business problems into **clear, structured solution architectures**. It bridges business and technical perspectives by producing:

- Executive-friendly solution overviews
- Technical architecture and design patterns
- Implementation roadmaps and SOP-ready documentation

**Best for:** Early-stage design and alignment

**Key Capabilities:**
- Analyzing business requirements and problem statements
- Generating three focused architecture documents (Solution Overview, Technical Architecture, Implementation Plan)
- Business-focused summaries and context
- Bridging business needs with technical implementation
- Preparing documentation for elaboration into detailed SOPs
- Modular, manageable documentation structure

---

### 2. sop-builder
**Location:** `sop-builder/SKILL.md`

Transforms **technical workflows into business-readable SOPs**. It:

- Converts BPMN, Langflow, and n8n workflows into plain-language procedures
- Documents decision points, exceptions, integrations, and prompts
- Produces visuals (Mermaid) and business-ready process descriptions

**Best for:** Standardizing and operationalizing processes

**Key Capabilities:**
- Analyzing BPMN diagrams, Langflow JSON, n8n workflows
- Generating business-focused SOPs in plain language
- Business process flow diagrams with Mermaid
- Data requirements and custom logic documentation
- LLM prompts documentation
- Business procedure steps and decision points
- Exception handling and integration points
- Translation from technical to business language

---

### 3. wxo-builder
**Location:** `wxo-builder/SKILL.md`

Turns SOPs or prompts into **fully implemented watsonx Orchestrate solutions**, then sees them through testing, debugging, and production deployment. It:

- Generates agents, tools (`@tool`), flows (`@flow`), connections, models, and knowledge bases
- Follows recommended ADK project structures and dependency-ordered import patterns
- Supports multiple KB backends and end-to-end CLI workflows
- Covers the full lifecycle: build → test → debug → publish → runtime API consumption

**Best for:** End-to-end wxO implementation and production-ready builds

**Key Capabilities:**
- Generating complete wxO implementations from Standard Operating Procedures (SOPs)
- Transforming business requirements into agents, tools, flows, and knowledge bases
- Recommended workflow: Use `sop-builder` to create SOPs from BPMN/n8n/Langflow first, then use `wxo-builder` to generate wxO solutions
- Knowledge base providers (built-in Milvus, AstraDB, Elasticsearch)
- Standard project structure with import and delete scripts for the full solution
- Python tools and flows guidance
- Agent YAML configuration 
- Connections and custom model setup
- Test gate and debugging playbook covering 15+ common failure modes
- Publishing, webchat embed, runtime REST API, and MCP toolkit integration

---

### 4. wxo-analyzer
**Location:** `wxo-analyzer/SKILL.md`

Reverse-engineers and documents existing **wxO projects**. It:

- Analyzes project structure and components
- Produces multi-report documentation (overview, agents, tools)
- Generates diagrams and relationship mappings
- Detects anti-patterns and provides recommendations

**Best for:** Understanding, auditing, or onboarding into existing wxO solutions

**Key Capabilities:**
- Analyzing existing wxO project structures
- Generating three-report documentation sets (Solution Overview, Agent Analysis, Tools & Components)
- Creating Mermaid diagrams showing component relationships
- Documenting agents, tools, connections, and knowledge bases
- Project structure and component inventory
- Relationship mapping between agents, tools, and resources
- Anti-pattern detection across 15 enterprise AI failure modes
- Instruction line counting and complexity analysis
- Production readiness assessment

---

### 5. agent-instructions-evaluator
**Location:** `agent-instructions-evaluator/SKILL.md`

Evaluates agent instructions and definitions for **operational achievability in production settings**. It:

- Analyzes runtime reliability rather than writing quality
- Identifies issues from hidden state, conflicting rules, vague scope, and brittle phrasing
- Produces structured evaluation reports with evidence-backed findings
- Provides per-dimension scores across 5 evaluation dimensions (0-5 scale)

**Best for:** Validating agent instructions before deployment and identifying production failure risks

**Key Capabilities:**
- Evaluating agent instructions across 5 dimensions (Task Understanding, Scope & Applicability, Execution & Tool Grounding, Instruction Followability, State & Conflict Manageability)
- Deterministic signal counting (exact phrases, nested branches, implicit state)
- Evidence-backed findings with impact analysis and recommendations
- Risk prioritization and high-leverage improvement identification
- Structured JSON output for evaluation harnesses
- Support for watsonx Orchestrate YAML, system prompts, and agent definitions
- Production readiness assessment focused on runtime reliability

---

### 6. telemetry-analyzer
**Location:** `telemetry-analyzer/SKILL.md`

Exports and analyzes **agent telemetry traces** from watsonx Orchestrate to identify bugs, failures, and inefficiencies. It:

- Supports OTel JSON (ADK `TracesController` / local IBM telemetry) and Langfuse JSON (agentops-v3 REST API)
- Detects trace format automatically, normalizes spans, and scans for errors
- Produces structured HTML bug reports and thread-scoped conversational flow reports

**Best for:** Debugging misbehaving agents and understanding production failures from telemetry data

**Key Capabilities:**
- Identifying trace source (remote wxO API, agentops-v3 REST API, local IBM telemetry, or files already on disk)
- Exporting traces by agent name or ID via ADK `TracesController` or `export_traces_agentops_v3.py`
- Format detection and normalization across OTel and Langfuse JSON schemas
- Detecting hard errors, LLM failures, tool call failures, agent logic bugs, flow/widget issues, token anomalies, and cache inefficiency
- Structured HTML bug reports with executive summary, trace summary table, issues, warnings, and fix recommendations
- Conversational flow reports reconstructing multi-turn threads from thread-scoped traces

---

### 7. customercare-mcp-builder
**Location:** `customercare-mcp-builder/SKILL.md`

Expert guide for building production-ready MCP (Model Context Protocol) servers for customer care agents. Covers:

- Transaction patterns with two-step confirmation
- Direct response and hybrid response patterns
- Tool chaining and context management
- Widget types (confirmation, datetime, number, options, text)
- Three-layer context system (context variables, global store, local store)
- Welcome tool and authentication patterns
- Agent handoff and knowledge/RAG integration
- Localization and multi-channel support
- Complete reference implementations and specifications

**Best for:** Building customer care MCP servers with rich UI interactions

---

### 8. agentic-workflow-advisor
**Location:** `agentic-workflow-advisor/SKILL.md`

Performs **static architecture analysis** of watsonx Orchestrate agentic workflow JSON artefacts (exported from Flow Builder or authored via ADK). It runs 6 detection checks covering the most impactful design patterns and returns a prioritised report grouped by High, Medium, and Low impact.

**Best for:** Pre-deployment workflow review, performance diagnosis, and repeatable design audits without engineering escalation

**Key Capabilities:**
- Detecting sequential tool nodes with no data dependencies (parallelism opportunity)
- Identifying auto-mapped input fields that trigger LLM calls at runtime (latency cost: 500–3000ms per field)
- Flagging LLM-based routing over already-deterministic upstream results (latency cost: 2–10s per turn)
- Detecting flow-scoped variable expressions in agent guidelines that will not resolve at runtime
- Identifying oversized input schemas that inflate auto-mapping token costs
- Flagging toolkit tool nodes that could be replaced with inline Logic Code Blocks (100–500ms saving per call)
- Evidence-backed findings referencing actual `display_name` values — no generic advice
- Clean result explicitly stated when no issues are found

---

### 9. wxo-test-case-generation
**Location:** `wxo-test-case-generation/SKILL.md`

Guides the full **test-case generation lifecycle** for a watsonx Orchestrate agent. Starting from an agent definition and its registered tools, it progressively moves from broad capability discovery to concrete, validated test cases with minimal user effort.

**Best for:** Authors who need to create agent evaluation test cases from scratch, from existing support tickets, or from behavioural checklists

**Key Capabilities:**
- Discovering scenario families from agent definition and tool definitions
- Proposing concrete test cases grouped by capability and scenario
- Clarifying test-defining inputs only when genuinely needed — skipping unnecessary form-filling
- Generating unified test case JSON files with `tool_call` steps, dependency graphs, and `assert_llm` assertions (no `summarize` step)
- Running the format check (`format_check.py`) and direct strict validation via the Orchestrate MCP `chat_with_agent` tool before saving
- Running Story Review and Assertion Review subagents after validation to refine the story and assertions
- Uploading finalised test cases via the Orchestrate MCP `upload_test_case` tool
- Producing a summary of scenarios chosen and test files saved

---

### 10. wxo-validate-test-case
**Location:** `wxo-validate-test-case/SKILL.md`

Validates unified test case JSON files against a **live watsonx Orchestrate agent** by directing the agent through the declared tool chain, preserving conversation context for dependent steps, and classifying all failures.

**Best for:** Running regression or acceptance validation of existing test case files against a deployed agent

**Key Capabilities:**
- Accepting a single `.json` test file or a directory of test files
- Validating the `goals` dependency graph and fixture structure before contacting the agent
- Driving the agent through each `tool_call` step via the Orchestrate MCP `chat_with_agent` tool with `include_reasoning=True`
- Handling chained tool steps in a single conversation thread
- Classifying failures into `AGENT_FAILURE`, `EXTERNAL_FAILURE`, `BAD_TEST_CASE / invalid_fixture`, `BAD_TEST_CASE / stale_data`, and `BAD_TEST_CASE / underspecified_story`
- Producing a run-status table, failure classification table, and aggregate summary
- Offering remediation for `BAD_TEST_CASE` failures, including re-opening `wxo-test-case-generation` to regenerate affected tests

---

## How They Fit Together

A typical end-to-end workflow looks like:

```
Business Problem
      ↓
[solution-architect] → Solution Architecture Documents
      ↓
[sop-builder] → Standard Operating Procedures
      ↓
[wxo-builder] → watsonx Orchestrate Implementation
      ↓
[wxo-analyzer] → Documentation & Anti-Pattern Analysis
      ↓
[telemetry-analyzer] → Bug Reports & Fix Recommendations
```

This creates a **closed-loop system** where:
1. **solution-architect** establishes the foundation and high-level design
2. **sop-builder** creates detailed, business-readable procedures
3. **wxo-builder** implements the technical solution
4. **wxo-analyzer** validates, documents, and identifies improvements
5. **telemetry-analyzer** debugs production issues from live telemetry traces
6. **wxo-test-case-generation** authors validated test cases for agent quality assurance
7. **wxo-validate-test-case** runs those test cases against a live agent and classifies failures

---

## Using These Skills

### In Bob

Place the skill folder(s) you want to use inside `.bob/skills/` in your workspace. Bob will automatically pick them up.

```
.bob/
└── skills/
    ├── wxo-builder/
    ├── solution-architect/
    ├── sop-builder/
    ├── wxo-analyzer/
    ├── agent-instructions-evaluator/
    └── customercare-mcp-builder/
```

---

### Using the watsonx Orchestrate ADK Extension in Bob

The **watsonx Orchestrate ADK** extension for Bob automatically initializes your workspace and loads all curated skills into the assistant, giving you instant access to the full skill set without manual imports.

**Install the extension:**

- [Open VSX Registry](https://open-vsx.org/extension/watson-devex/ibm-watsonx-orchestrate-agent-builder)
- [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=watson-devex.ibm-watsonx-orchestrate-agent-builder)

**Steps to get started:**

1. **Open Extensions Manager** in Bob: Click the Extensions icon in the Activity Bar (or press `Ctrl+Shift+X` / `Cmd+Shift+X`). Search for **"watsonx Orchestrate ADK"** and install the extension published by **IBM watsonx Orchestrate**.

2. **Open watsonx Orchestrate inside Bob**: Click the watsonx Orchestrate icon in the Activity Bar to open the extension panel.

3. **Click "Initialize Workspace"**: This sets up your local environment, installs the ADK Python package, configures the MCP server, and registers all available skills automatically.

4. **Hit Enter in the chat**: Once initialization is complete, press Enter in the Bob chat input to load all the latest curated skills into your session. The skills are now available and Bob will use them to assist you.

### With the MCP Server

The watsonx Orchestrate MCP server includes tools to fetch skills:

```python
# List available skills
list_available_skills()

# Fetch a specific skill
fetch_skill("solution-architect", "./my_skills")
fetch_skill("sop-builder", "./my_skills")
fetch_skill("wxo-builder", "./my_skills")
fetch_skill("wxo-analyzer", "./my_skills")
fetch_skill("agent-instructions-evaluator", "./my_skills")
fetch_skill("customercare-mcp-builder", "./my_skills")
fetch_skill("telemetry-analyzer", "./my_skills")
fetch_skill("agentic-workflow-advisor", "./my_skills")

# Fetch all skills at once
fetch_all_skills("./my_skills")
```

---

## Skill Structure

Each skill follows the Skills format:
- **SKILL.md**: Main skill file with frontmatter (name, description)
- **examples.md**: Complete reference implementations and code examples (where applicable)
- **Frontmatter**: Contains skill metadata
- **Content**: Expert guidance, specifications, and best practices

---

## Resources

- **solution-architect**: `solution-architect/SKILL.md`
- **sop-builder**: `sop-builder/SKILL.md`
- **wxo-builder**: `wxo-builder/SKILL.md`
- **wxo-analyzer**: `wxo-analyzer/SKILL.md`
- **agent-instructions-evaluator**: `agent-instructions-evaluator/SKILL.md`
- **customercare-mcp-builder**: `customercare-mcp-builder/SKILL.md`
- **telemetry-analyzer**: `telemetry-analyzer/SKILL.md`
- **agentic-workflow-advisor**: `agentic-workflow-advisor/SKILL.md`
- **wxo-test-case-generation**: `wxo-test-case-generation/SKILL.md`
- **wxo-validate-test-case**: `wxo-validate-test-case/SKILL.md`
- **Reference Examples**: `customercare-mcp-builder/references/examples.md`
- **IBM watsonx Orchestrate ADK**: https://github.com/IBM/ibm-watsonx-orchestrate-adk
- **MCP Server**: `packages/mcp-server/ibm_watsonx_orchestrate_mcp_server/`

---

## Support

For questions or issues:
- Review the skill documentation and examples
- Consult the IBM watsonx Orchestrate official documentation
- Open an issue in the IBM watsonx Orchestrate ADK repository
