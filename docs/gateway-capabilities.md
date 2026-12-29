# Azure AI Gateway capability boundaries

This guide records the reviewed public contract for the typed Azure AI Gateway
and a safe boundary for later case onboarding. It is not approval to deploy or
onboard live cases. Sources were checked on 2026-12-26; service behavior,
tenant configuration, and regional availability were not tested.

## Pinned sample and resource inventory

The official [Lab 32 hub-and-spoke sample](https://github.com/Azure/aigateway/tree/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection)
is pinned to commit `052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d` and declares
the [MIT license](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/LICENSE).
Its Bicep inventory includes:

* A gateway and model deployment, provider registration, model alias, and a
  conditionally-created gateway API key.
* An app team's Foundry resource/project, a gateway project connection, and
  role assignments for the project identity.
* Cleanup of the app role assignment and project resources; the sample warns
  that its infrastructure cleanup is resource-group-wide.

The quickstart module declares `createApiKey` with a default of `true`, although
its description says the quickstart default is false and Lab 32 does not
override it. Treat this as a source inconsistency; do not execute the sample or
assume its key is disabled. The sample provisions its own gateway and model, so
it is a connection-pattern reference, not a shared-hub or per-case onboarding
template.

## Capability matrix

| Area | Documented capability | Limit or onboarding consequence |
|---|---|---|
| Identity and model/server access | [Entra roles](https://ai.gateway.azure.com/docs/security/authenticate-entra) can authorize model-alias invocation and MCP-server invocation separately, with least-privilege scope. The required case model is one distinct, pre-existing identity per active case. | Gateway API keys are broad across published models and MCP servers. This guide does not establish an actual tenant identity mapping or prove runtime denial. |
| MCP tools | A role can scope access to an MCP server ([Entra role scopes](https://ai.gateway.azure.com/docs/security/authenticate-entra)). | The server's [allowed/blocked-tool settings](https://ai.gateway.azure.com/docs/toolservers/tool-availability) apply to all its clients; they do not prove different per-case tool access on one shared server. |
| Quotas | [`requestRateLimit`](https://ai.gateway.azure.com/docs/policies/request-rate-limit) and [`tokenLimit`](https://ai.gateway.azure.com/docs/policies/token-rate-limit) policies support counters and renewal periods; identity counters can separate allowances. | A request that crosses a token allowance can still complete; quotas are not a strict spend ceiling. |
| Estimated cost | [`costLimit`](https://ai.gateway.azure.com/docs/policies/cost-limit) supports estimated USD accounting and identity counters. | Admitted and concurrent work can exceed the nominal allowance. This does not establish the hard cutoff under concurrency, retries, and streaming required by [F-06](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/6). |
| Safety | The typed [`Microsoft.ApiManagement/aigateways` resource](https://learn.microsoft.com/en-us/azure/ai-gateway/ai-gateway-resource) documents Content Safety as unsupported. | The generic [CLI reference](https://ai.gateway.azure.com/docs/resources/cli-reference)'s `set-content-safety` entry does not override the resource-specific gap. Foundry/application mitigations are not gateway enforcement. |
| PII and logs | [OpenTelemetry](https://ai.gateway.azure.com/docs/observability) can export model/tool metadata and selected validated JWT claims. Payload capture is off by default. | [Payload capture](https://ai.gateway.azure.com/docs/observability/telemetry-reference) has no built-in PII redaction. A case ID needs a trusted claim/identity mapping; caller-supplied request metadata alone is not proof of attribution. Tenant mapping and log integrity were not verified. |
| Expiry and revocation | The [API-key schema](https://learn.microsoft.com/en-us/azure/templates/microsoft.apimanagement/2026-11-01/aigateways/apikeys) has an optional `expirationDate`; keys can be revoked or deleted. | The schema does not establish runtime denial at that time, and keys are gateway-wide. [Role removal or identity deletion](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/managed-identities-faq) may leave valid tokens active until expiry/propagation. No reviewed policy establishes case-scoped request-time denial required by [F-08](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/8). |
| Cleanup | [Gateway deletion](https://ai.gateway.azure.com/docs/resources/cli-reference) leaves a soft-delete record; deleting a model registration does not delete its underlying deployment. The [sample](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/README.md) removes its project role before cleanup. | Gateway, project, monitoring, and backend resources have separate lifecycles; resource-group-wide cleanup can affect unrelated resources. |

[The CLI reference](https://ai.gateway.azure.com/docs/resources/cli-reference)
documents these command and flag names:

* `az aigateway model policy set-token-limit` with `--token-limit`,
  `--token-period`, and `--token-counter-key`.
* `az aigateway model policy set-cost-limit` with `--cost-limit`,
  `--cost-period`, and `--cost-counter-key`.

The policy API names, commands, and flags above are source references only; no
Azure command was run. The `az aigateway` CLI extension is public preview.

## API versions and release states

* Typed gateway API version `2026-11-01` appears in the Azure REST API
  specification's [`stable` path](https://github.com/Azure/azure-rest-api-specs/blob/main/specification/apimanagement/resource-manager/Microsoft.ApiManagement/AIGateway/stable/2026-11-01/openapi.json).
  That classification does not establish general availability of every product
  capability or availability in a tenant/region.
* The pinned [Foundry project Bicep](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/infra/foundry-project.bicep)
  uses API version `2025-06-01`; [Lab 32](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/README.md)
  describes gateway project connections as an emerging capability.
* [Private endpoints](https://ai.gateway.azure.com/docs/networking) are public
  preview and require [access approval](https://ai.gateway.azure.com/docs/networking/request-private-endpoint-access).
* The [CLI extension](https://ai.gateway.azure.com/docs/quickstarts/cli) is
  public preview. Do not infer the status of one surface
  from another surface's API version or release label.

## Live-onboarding gate

F-02 establishes a documentation and offline adapter seam, not live-case
readiness. Do not onboard a live case until evidence establishes all mandatory
controls, including distinct existing case identities and asset scopes,
cross-case model/tool denial, trusted case-ID attribution, backend access only
through the gateway, required safety controls, a hard spend cutoff, and
request-time expiry denial. In particular, the reviewed sources do not
establish per-case tool filtering on one shared MCP server, typed-gateway
Content Safety, a strict cost cutoff, or case-scoped expiry enforcement.
Alerts, cleanup, local tests, and an API schema field are not substitutes.

## Sources

* [Pinned Lab 32 README](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/README.md), [main Bicep](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/infra/main.bicep), [Foundry project Bicep](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/32-foundry-gateway-connection/infra/foundry-project.bicep), [quickstart resources Bicep](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/labs/quickstart/infra/resources.bicep), and [license](https://github.com/Azure/aigateway/blob/052fdc0cbf4ba020bc773b5cefc2e0ac67e00f6d/LICENSE).
* [Typed gateway migration guidance](https://learn.microsoft.com/en-us/azure/ai-gateway/ai-gateway-resource), [gateway ARM/Bicep reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.apimanagement/2026-11-01/aigateways), and [stable REST API specification](https://github.com/Azure/azure-rest-api-specs/blob/main/specification/apimanagement/resource-manager/Microsoft.ApiManagement/AIGateway/stable/2026-11-01/openapi.json).
* [CLI quickstart](https://ai.gateway.azure.com/docs/quickstarts/cli) and [CLI reference](https://ai.gateway.azure.com/docs/resources/cli-reference).
* [Entra authentication](https://ai.gateway.azure.com/docs/security/authenticate-entra) and [security and identity](https://ai.gateway.azure.com/docs/security-identity).
* [MCP tool availability](https://ai.gateway.azure.com/docs/toolservers/tool-availability), [request-rate limits](https://ai.gateway.azure.com/docs/policies/request-rate-limit), [token-rate limits](https://ai.gateway.azure.com/docs/policies/token-rate-limit), [cost limits](https://ai.gateway.azure.com/docs/policies/cost-limit), and [policy overview](https://ai.gateway.azure.com/docs/policies).
* [Observability](https://ai.gateway.azure.com/docs/observability) and [telemetry reference](https://ai.gateway.azure.com/docs/observability/telemetry-reference).
* [API-key authentication](https://ai.gateway.azure.com/docs/security/authenticate-keys), [API-key ARM schema](https://learn.microsoft.com/en-us/azure/templates/microsoft.apimanagement/2026-11-01/aigateways/apikeys), [managed identity FAQ](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/managed-identities-faq), and [Azure role assignments](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments).
* [Gateway networking](https://ai.gateway.azure.com/docs/networking) and [private endpoint access request](https://ai.gateway.azure.com/docs/networking/request-private-endpoint-access).
* Downstream gates: [F-03](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/3), [F-06](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/6), and [F-08](https://github.com/rodanthi-alexiou/ai-gateway-case-factory/issues/8).
