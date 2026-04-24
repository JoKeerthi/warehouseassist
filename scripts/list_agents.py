"""
List all agents in the target Foundry project.

Usage:
    python scripts/list_agents.py --env-file config/poc.env
"""
import argparse
import os

from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", required=True)
    args = parser.parse_args()
    load_dotenv(args.env_file, override=True)

    project = AIProjectClient(
        endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )

    print(f"{'NAME':<30}  LATEST VERSION")
    print("-" * 50)
    for agent in project.agents.list():
        # AgentDetails has .versions (collection), not .version (scalar).
        # Pre-GA SDK — shape varies, so be defensive.
        latest = "?"
        try:
            versions = list(getattr(agent, "versions", []) or [])
            if versions:
                # Items may be strings or objects with .version
                def _vnum(v):
                    raw = v.version if hasattr(v, "version") else v
                    return int(str(raw)) if str(raw).isdigit() else -1
                latest = str(max(versions, key=_vnum))
                if hasattr(max(versions, key=_vnum), "version"):
                    latest = str(max(versions, key=_vnum).version)
        except Exception as exc:
            latest = f"err:{type(exc).__name__}"
        print(f"{agent.name:<30}  {latest}")


if __name__ == "__main__":
    main()
