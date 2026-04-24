# Foundry Agent → GitHub → Redeploy PoC

Same-subscription, rename-target variant. Proves the agent-as-code round-trip:
authoring local → committing to Git → redeploying under a new name.

**Target project:** `proj-default` in `azfoundrypoc` (pay-as-you-go sub)
**Model deployment:** `gpt-4.1`
**Source agent:** `pizzaorder` (already exists at v7 in your Foundry)
**Target agent (rename):** `tgtpizzaorder` (will be created fresh by the script)

---

## One-time setup

```bash
# 1. Clone (or cd into the folder you already extracted)
cd foundry-agent-poc

# 2. Python venv
python3 -m venv .venv
source .venv/bin/activate

# 3. Dependencies
pip install -r requirements.txt

# 4. Real env file (NOT committed to Git)
cp config/poc.env.example config/poc.env
# endpoint is already filled in — no edit needed unless you change projects

# 5. Azure CLI sign-in
az login
az account show              # confirm you're on the right sub
```

**RBAC check:** your user needs the **Azure AI User** role on the Foundry project
(`proj-default`). Portal → Foundry project → Users → add if missing. Wait ~1 minute
after assigning for propagation.

---

## Step 1 — Redeploy `pizzaorder` from code (creates version 8)

Your existing `pizzaorder` is at v7 in the portal. Running this creates v8 from
*your repo's* spec. This proves Git is now the source of truth — any drift between
the portal version and your YAML is visible as a new version.

```bash
python scripts/deploy_agent.py \
    --agent-dir agents/pizzaorder \
    --env-file config/poc.env
```

Expected output:

```
  Spec file   : agents/pizzaorder/agent.yaml
  Agent name  : pizzaorder
  Model       : gpt-4.1
  Tools       : ['web_search_preview', 'code_interpreter']
  Endpoint    : https://azfoundrypoc.services.ai.azure.com/api/projects/proj-default

SUCCESS  name=pizzaorder  version=8  id=pizzaorder:8
```

Verify in Foundry portal → Agents → `pizzaorder` → version dropdown shows v8.

---

## Step 2 — List agents to confirm state

```bash
python scripts/list_agents.py --env-file config/poc.env
```

---

## Step 3 — Commit to GitHub

```bash
git init
git add .
git status        # sanity: config/poc.env should NOT appear
git commit -m "Foundry agent-as-code PoC: pizzaorder"
git branch -M main
git remote add origin https://github.com/JoKeerthi/warehouseassist.git
git push -u origin main
```

Verify on GitHub: you should see `agents/pizzaorder/agent.yaml`,
`agents/pizzaorder/instructions.md`, `scripts/*.py`, and
`config/poc.env.example` — but **NOT** `config/poc.env`.

---

## Step 4 — The rename-target test (the PoC payoff)

Simulate "fresh deploy to a different target" by re-cloning into a new folder,
then deploying the same YAML under the **override name** `tgtpizzaorder`.

```bash
# Move out, re-clone fresh
cd ~
git clone https://github.com/JoKeerthi/warehouseassist.git warehouseassist-fresh
cd warehouseassist-fresh

# Fresh venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Env file (endpoint is the same because same sub)
cp config/poc.env.example config/poc.env

# Deploy under the target name
python scripts/deploy_agent.py \
    --agent-dir agents/pizzaorder \
    --env-file config/poc.env \
    --override-name tgtpizzaorder
```

Expected output:

```
  Agent name  : tgtpizzaorder   (overridden from 'pizzaorder')
  ...
SUCCESS  name=tgtpizzaorder  version=1  id=tgtpizzaorder:1
```

Verify in portal:

```bash
python scripts/list_agents.py --env-file config/poc.env
```

You should now see **both** `pizzaorder` and `tgtpizzaorder` in the Agents list,
with identical instructions, model, and tools. Test `tgtpizzaorder` in the
playground — behavior should match `pizzaorder`.

---

## Step 5 — Prove idempotency

Re-run Step 4 without changing anything. `tgtpizzaorder` should go to v2 (new
version, same content — safe to re-run forever).

Change a line in `instructions.md`, re-run, see v3 with the updated instructions.

---

## What this proves

- Agent spec in Git is the portable artifact; agent IDs are throwaway per-project runtime
- Versioning is native — `create_version` is non-destructive
- Same YAML → any agent name via `--override-name` (swap this for `--env-file` targeting a different project in a real multi-sub scenario)
- Zero portal click-ops

---

## Cleanup

```bash
python scripts/delete_agent.py --name tgtpizzaorder --env-file config/poc.env
```

(Leave `pizzaorder` alone if you want to keep your original.)

---

## Gotchas

1. **`gpt-4.1` deployment name must be exactly `gpt-4.1`** in your Foundry project
   (Models + Endpoints tab). If yours is named differently, edit `agents/pizzaorder/agent.yaml`.
2. **SDK is pre-GA.** If `PromptAgentDefinition` import fails, `pip install -U azure-ai-projects`.
   If `project.agents.list()` errors, try `project.agents.list_versions()` — the method
   surface is still settling.
3. **Azure AI User role lag** — wait ~60 seconds after RBAC assignment before the SDK will
   authenticate.
4. **Portal edits = drift.** Once `pizzaorder` is repo-managed, don't edit it in the
   portal. Your next deploy will bump the version and overwrite.
