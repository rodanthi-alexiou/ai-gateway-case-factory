# Azure AI Gateway capability and adapter reference

**Status: not deployable.** This is a source review, not a subscription
assessment or a runtime test. A case must not be onboarded until every
mandatory control has evidence for the selected gateway and backend. Unknown,
unsupported, disabled, or unverified controls block live onboarding.

Reviewed against the sources below on 2026-12-22. Product behavior and preview
interfaces can change; revalidate before implementing or deploying them.

## Pinned hub-and-spoke reference

Use the official Azure AI Gateway
[lab 32](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/32-foundry-gateway-connection/README.md)
at commit `a51d1c67082363c967d601d1a27d161b69b726f7` as a topology reference.
The repository is [MIT licensed](https://raw.githubusercontent.com/Azure/aigateway/a51d1c67082363c967d601d1a27d161b69b726f7/LICENSE);
retain the license notice when copying substantial portions.

Its [Bicep track](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/32-foundry-gateway-connection/infra/main.bicep)
creates a resource group, gateway and system-assigned identity, Foundry account
and model deployment, provider, model registration, alias and API key. It also
creates a separate app-team Foundry account and project with managed identities,
a gateway connection and role assignments. The project is the spoke; the
gateway and backend are the hub. Its sample role grants model access at the
workspace scope, not per alias. See the
[hub resources](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/quickstart/infra/resources.bicep)
and [spoke resources](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/32-foundry-gateway-connection/infra/foundry-project.bicep).
The sample uses a preview Foundry API for the hub account and deployment;
the lab calls Foundry gateway connections an emerging capability.

This is **not** a hub-only bootstrap and must not be deployed unchanged.
The broader [lab 21 enterprise reference](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/21-enterprise-reference/README.md)
also creates monitoring, an MCP server, keys and GitHub OIDC automation across
gateway and Foundry resource groups. Its inventory is useful, not authorization
to provision these resources. The current [key lab](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/10-api-keys/README.md)
warns that its new-gateway key tracks require owner enablement not exposed by the
current API or CLI, with end-to-end enablement still release-readiness work.

## Service and management versions

The target is the standalone `Microsoft.ApiManagement/aigateways` resource,
not the older `Microsoft.ApiManagement/service` APIM resource. The official
[release notes](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/RELEASE-NOTES.md)
state that AI Gateway and its management API `2026-11-01` are generally
available. The [CLI 1.0.0b36 release](https://github.com/Azure/aigateway/releases/tag/cli-v1.0.0b36)
is **public preview**, uses Azure CLI 2.75.0 or later, and defaults to that
management API; its documented fallback is `2025-09-01-preview`
([CLI README](https://github.com/Azure/aigateway/blob/cli-v1.0.0b36/cli/README.md)).
Preview features and management paths must default off and require explicit
opt-in. This review does not install or run the CLI.

For future integration, the versioned
[CLI command reference](https://github.com/Azure/aigateway/blob/cli-v1.0.0b36/cli/command-reference.md)
documents gateway and asset management, alias publication, policy operations,
and key management. It is not proof of runtime enforcement or permission to
execute them. Verify exact commands and flags against the selected version
before adding executable automation.

## Case control evidence

| Control | Documented capability and limitation | Readiness |
|---------|--------------------------------------|-----------|
| Identity and access | Entra callers can receive runtime model and tool roles at a specific alias or MCP server. Runtime keys grant access to all published models and MCP servers. Gateway outbound identity is a separate boundary. [Entra lab](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/11-entra-rbac/README.md), [CLI reference](https://github.com/Azure/aigateway/blob/cli-v1.0.0b36/cli/command-reference.md#authentication-and-keys). | Documented; distinct case identities, least-privilege grants and propagation must be verified for the target. |
| Token quota | The `tokenLimit` policy supports identity counters and rejects later calls when exhausted. The [lab](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/06-token-limits/README.md) and [token policy reference](https://ai.gateway.azure.com/docs/policies/token-rate-limit) differ on workspace counter scope across assets. | Documented with a scope conflict; do not assume cross-model pooling without current proof. |
| Spend cutoff | `costLimit` counts estimated model spend by identity; admitted or concurrent calls can overshoot, and missing pricing can leave usage unaccounted. [Cost policy](https://ai.gateway.azure.com/docs/policies/cost-limit). | Estimated guardrail, not a hard billing ceiling. Verify pricing and whether its limits meet the case requirement. |
| Safety | The [current lab](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/08-content-safety/README.md#verify) says the gateway saves `contentSafety` but does not yet block calls with it. [CLI b36](https://github.com/Azure/aigateway/blob/cli-v1.0.0b36/cli/command-reference.md#policies) disables its content-safety setters. | Gateway runtime enforcement is not demonstrated. Foundry filtering is backend-specific and does not establish gateway-wide coverage. |
| PII | The [Foundry PII filter](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/content-filter-personal-information) describes detection and blocking for model outputs; it does not establish input, tool or log redaction. | End-to-end PII protection is not demonstrated. Synthetic or anonymised input attestation does not prove redaction. |
| Trusted logs | [Observability guidance](https://ai.gateway.azure.com/docs/observability) says payload capture is off by default and has no built-in PII redaction. | Keep payload capture off unless separately approved; verify destination access, retention, integrity and the required metadata without logging secrets or sensitive payloads. |
| Expiry and cleanup | The [API key schema](https://learn.microsoft.com/en-us/azure/templates/microsoft.apimanagement/aigateways/apikeys) exposes an optional expiry date; the [key lab](https://github.com/Azure/aigateway/blob/a51d1c67082363c967d601d1a27d161b69b726f7/labs/10-api-keys/README.md#revoke-a-leaked-key) documents suspension and deletion after propagation. It and the [b36 key reference](https://github.com/Azure/aigateway/blob/cli-v1.0.0b36/skills/manage-ai-gateway/references/keys-and-identities.md) disagree about single versus primary/secondary rotation. | Automatic expiry and removal of a case's Entra grants are not established. Verify lifecycle and revocation separately; do not assume rotation semantics. |

Separate MCP [tool threat protection](https://learn.microsoft.com/en-us/azure/ai-gateway/policy-tool-threat)
has licensing and delegated-user requirements; it is not a general model
filter or a substitute for the controls above.

## Local adapter boundary

This repository does not yet have a gateway adapter. The following
language-neutral contract is a boundary for a future swappable **local
control-plane integration**, not a proxy or an implementation:

1. **Input:** a case identifier, existing distinct caller identity reference,
   approved existing model aliases and MCP servers, requested quota and
   estimated budget, guardrails, expiry, and explicit preview opt-in. Inputs
   contain references, not credentials or customer payloads.
2. **Inspect and preflight:** return per-control status (`supported`,
   `unsupported`, or `unknown`) with scope, source/version and verification
   evidence. Check existing assignments and shared configuration; reject
   missing mandatory evidence, unapproved assets or preview paths without
   opt-in. Inspection alone cannot prove runtime behavior.
3. **Plan:** return the intended case-owned changes, unchanged shared settings,
   unsupported requirements and risks. A plan or successful read is neither
   permission to apply nor evidence that a control works.
4. **Apply or reconcile:** only after explicit, action-specific authorization,
   apply the approved changes to existing assets. Preserve unrelated settings,
   report partial failures explicitly and make repeated operations idempotent.
   Never interpret an unknown result as success; verify completion separately.
5. **Revoke and cleanup:** identify only case-owned grants and configuration,
   require separate authorization for destructive actions, report partial
   outcomes, and verify removal and propagation. Expiry is not complete merely
   because a date is stored.

Every operation returns a clear success, deferred, unsupported, unknown or
failed outcome with enough nonsecret evidence for an operator to act. Retry
only when the prior outcome and side effects are known. Implementations must not
create a new proxy, create per-case Azure resources, or bypass a missing
mandatory control without a new user decision.
