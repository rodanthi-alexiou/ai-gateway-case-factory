import unittest

from gateway_adapter import (
    GatewayAdapter,
    LocalGatewayAdapter,
    UnconfiguredGatewayCallError,
)


class GatewayAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LocalGatewayAdapter(
            model_fixtures={
                "shared": {
                    "kind": "model",
                    "output": "fixture",
                    "payload": {"items": ["original"]},
                }
            },
            tool_fixtures={
                ("shared", "shared"): {
                    "kind": "tool",
                    "output": "fixture",
                    "payload": {"items": ["original"]},
                }
            },
        )

    def test_local_fake_satisfies_contract_and_returns_deterministic_fixtures(self):
        self.assertIsInstance(self.adapter, GatewayAdapter)

        first = self.adapter.invoke_model(alias="shared", request={"prompt": "one"})
        first["output"] = "changed"
        first["payload"]["items"].append("changed")
        second = self.adapter.invoke_model(alias="shared", request={"prompt": "two"})

        self.assertEqual(
            {
                "kind": "model",
                "output": "fixture",
                "payload": {"items": ["original"]},
            },
            second,
        )

    def test_returned_nested_tool_fixture_values_are_isolated(self):
        first = self.adapter.call_tool(
            server="shared", tool="shared", arguments={"input": "one"}
        )
        first["payload"]["items"].append("changed")
        second = self.adapter.call_tool(
            server="shared", tool="shared", arguments={"input": "two"}
        )

        self.assertEqual(
            {
                "kind": "tool",
                "output": "fixture",
                "payload": {"items": ["original"]},
            },
            second,
        )

    def test_model_and_mcp_tool_operations_use_distinct_fixtures(self):
        model_result = self.adapter.invoke_model(
            alias="shared", request={"prompt": "request"}
        )
        tool_result = self.adapter.call_tool(
            server="shared", tool="shared", arguments={"input": "request"}
        )

        self.assertEqual("model", model_result["kind"])
        self.assertEqual("tool", tool_result["kind"])

    def test_unconfigured_model_or_tool_fails_explicitly(self):
        with self.assertRaisesRegex(
            UnconfiguredGatewayCallError, "No model fixture configured"
        ):
            self.adapter.invoke_model(alias="unknown", request={})

        with self.assertRaisesRegex(
            UnconfiguredGatewayCallError, "No MCP tool fixture configured"
        ):
            self.adapter.call_tool(server="unknown", tool="unknown", arguments={})


if __name__ == "__main__":
    unittest.main()
