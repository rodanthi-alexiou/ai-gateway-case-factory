# ai-gateway-case-factory
Onboard Agentic Use Cases in AI Gateway in minutes: one shared Azure AI Gateway hub, one contract file and pull request per case, with a separate identity, quota, budget and expiry for each. Cases graduate to Citadel or the AI Landing Zone for production.

## Copilot issue assignments

Once the repository customization is reviewed and merged into the default branch,
assign an eligible issue to Copilot without repeating an RPI prompt. Repository
instructions start automatic, issue-scoped RPI with bundled AI Gateway skills;
Azure operations still require separate authorization. See
[assignment setup and limits](docs/copilot-assignment.md).

## Gateway capabilities

Before designing case onboarding, review the [typed Azure AI Gateway capability
boundaries](docs/gateway-capabilities.md), including the unsupported controls
that keep live onboarding gated.

## Offline case validation

Install the local validation dependencies and run the focused contract tests and
validator:

```sh
python3 -m pip install -r tools/requirements-validation.txt
python3 -m unittest discover -s tests -p 'test_case*.py'
python3 tools/validate_cases.py
```

Active JSON and YAML case files live under `cases/`. When any are present, add a
root-level `case-inventory.yaml` containing the existing identity references and
exact configuration-slot references used by the cases:

```yaml
identity_refs:
  - existing-identity-reference
configuration_slot_refs:
  - exact-preview-management-path-reference
```

These inventory values are opaque references; the validator does not discover
or provision them. With no active cases, the schema and catalogs are still
checked and the validator reports the empty case set. Local and pull-request
validation is offline and does not access Azure or write to the repository.
