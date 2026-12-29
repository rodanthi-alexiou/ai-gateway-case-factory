from collections.abc import Mapping
from copy import deepcopy
from typing import Protocol, runtime_checkable


@runtime_checkable
class GatewayAdapter(Protocol):
    def invoke_model(
        self, *, alias: str, request: Mapping[str, object]
    ) -> Mapping[str, object]: ...

    def call_tool(
        self,
        *,
        server: str,
        tool: str,
        arguments: Mapping[str, object],
    ) -> Mapping[str, object]: ...


class UnconfiguredGatewayCallError(LookupError):
    """Raised when the local fake has no fixture for a requested operation."""


class LocalGatewayAdapter:
    def __init__(
        self,
        *,
        model_fixtures: Mapping[str, Mapping[str, object]],
        tool_fixtures: Mapping[tuple[str, str], Mapping[str, object]],
    ) -> None:
        self._model_fixtures = {
            alias: deepcopy(dict(result)) for alias, result in model_fixtures.items()
        }
        self._tool_fixtures = {
            key: deepcopy(dict(result)) for key, result in tool_fixtures.items()
        }

    def invoke_model(
        self, *, alias: str, request: Mapping[str, object]
    ) -> Mapping[str, object]:
        try:
            return deepcopy(self._model_fixtures[alias])
        except KeyError as error:
            raise UnconfiguredGatewayCallError(
                f"No model fixture configured for alias {alias!r}."
            ) from error

    def call_tool(
        self,
        *,
        server: str,
        tool: str,
        arguments: Mapping[str, object],
    ) -> Mapping[str, object]:
        key = (server, tool)
        try:
            return deepcopy(self._tool_fixtures[key])
        except KeyError as error:
            raise UnconfiguredGatewayCallError(
                f"No MCP tool fixture configured for server {server!r} "
                f"and tool {tool!r}."
            ) from error
