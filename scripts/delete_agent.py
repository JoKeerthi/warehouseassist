"""
Delete an agent (all versions) from the target Foundry project.

Usage:
    python scripts/delete_agent.py --name tgtpizzaorder --env-file config/poc.env
"""
import argparse
import os
import sys

from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--env-file", required=True)
    args = parser.parse_args()
    load_dotenv(args.env_file, override=True)

    project = AIProjectClient(
        endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )

    try:
        project.agents.delete(agent_name=args.name)
        print(f"Deleted agent '{args.name}'")
    except Exception as e:
        sys.exit(f"ERROR deleting '{args.name}': {e}")


if __name__ == "__main__":
    main()
