#!/usr/bin/env bash

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)
FLOW_DIR="${SCRIPT_DIR}/../../flow_builder/customer_care_escalation"

# Import the escalation workflow first so the agent can reference it by name
orchestrate tools import -k flow -f "${FLOW_DIR}/tools/customer_care_escalation_flow.py"

# Import agent
orchestrate agents import -f "${SCRIPT_DIR}/agents/support_agent.yaml"
