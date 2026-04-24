"""
Deploy a Foundry agent spec (New Foundry, Agents v1 API).

Usage:
    # Deploy as-is (uses name from agent.yaml)
    python scripts/deploy_agent.py \
        --agent-dir agents/pizzaorder \
        --env-file config/poc.env

    # Deploy under a different name (the rename-target test)
    python scripts/deploy_agent.py \
        --agent-dir agents/pizzaorder \
        --env-file config/poc.env \
        --override-name tgtpizzaorder

Behavior:
- If the agent name doesn't exist in the target project: creates agent + v1.
- If it exists: creates a new version (v2, v3, ...). Native to the API.
- You always get a non-destructive version bump; old versions remain queryable.
"""
import argparse
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition


def load_agent_spec(agent_dir: Path) -> dict:
    spec_path = agent_dir / "agent.yaml"
    if not spec_path.exists():
        sys.exit(f"ERROR: no agent.yaml in {agent_dir}")

    with spec_path.open() as f:
        spec = yaml.safe_load(f)

    definition = spec.get("definition") or {}
    if "instructions_file" in definition:
        inst_path = agent_dir / definition.pop("instructions_file")
        if not inst_path.exists():
            sys.exit(f"ERROR: instructions_file not found: {inst_path}")
        definition["instructions"] = inst_path.read_text(encoding="utf-8").strip()

    # Sanity checks
    for field in ("model", "instructions"):
        if not definition.get(field):
            sys.exit(f"ERROR: definition.{field} is required")
    if not spec.get("name"):
        sys.exit("ERROR: name is required at the top level of agent.yaml")

    spec["definition"] = definition
    return spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent-dir", required=True,
                        help="Folder containing agent.yaml (+ instructions.md)")
    parser.add_argument("--env-file", required=True,
                        help=".env file with FOUNDRY_PROJECT_ENDPOINT")
    parser.add_argument("--override-name", default=None,
                        help="Deploy under this name instead of the spec's name")
    args = parser.parse_args()

    load_dotenv(args.env_file, override=True)
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
    if not endpoint:
        sys.exit("ERROR: FOUNDRY_PROJECT_ENDPOINT not set")

    spec = load_agent_spec(Path(args.agent_dir))
    agent_name = args.override_name or spec["name"]
    definition = spec["definition"]

    print(f"  Spec file   : {args.agent_dir}/agent.yaml")
    print(f"  Agent name  : {agent_name}"
          + (f"   (overridden from '{spec['name']}')" if args.override_name else ""))
    print(f"  Model       : {definition['model']}")
    print(f"  Tools       : {[t.get('type') for t in definition.get('tools', [])]}")
    print(f"  Endpoint    : {endpoint}")
    print()

    project = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())

    agent = project.agents.create_version(
        agent_name=agent_name,
        definition=PromptAgentDefinition(
            model=definition["model"],
            instructions=definition["instructions"],
            tools=definition.get("tools", []),
        ),
    )

    print(f"SUCCESS  name={agent.name}  version={agent.version}  id={agent.id}")


if __name__ == "__main__":
    main()
