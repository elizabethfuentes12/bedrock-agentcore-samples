from aws_cdk import aws_bedrockagentcore as bedrockagentcore
from constructs import Construct


def to_schema(schema):
    """Convert a JSON Schema dict into the CDK SchemaDefinition."""
    return bedrockagentcore.SchemaDefinition(
        type=bedrockagentcore.SchemaDefinitionType.of(schema["type"]),
        description=schema.get("description"),
        properties={k: to_schema(v) for k, v in schema["properties"].items()} if "properties" in schema else None,
        items=to_schema(schema["items"]) if "items" in schema else None,
        required=schema.get("required"),
    )


class AgentCoreGateway(Construct):

    def __init__(
        self, scope: Construct, construct_id: str, name, description, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.gateway = bedrockagentcore.Gateway(
            self,
            "Gateway",
            gateway_name=name,
            description=description,
            authorizer_configuration=bedrockagentcore.GatewayAuthorizer.using_aws_iam(),
            # No search_type: the L2 default enables SEMANTIC search, which cannot be removed later.
            protocol_configuration=bedrockagentcore.McpProtocolConfiguration(
                supported_versions=[bedrockagentcore.MCPProtocolVersion.MCP_2025_03_26]
            ),
        )

    def add_lambda_target(self, target_name, description, input_schema, lambda_function):
        # The L2 target grants the gateway role lambda:InvokeFunction on this function only.
        return self.gateway.add_lambda_target(
            f"Target-{target_name}",
            gateway_target_name=target_name.replace("_", "-") + "-target",
            description=description[:200],
            lambda_function=lambda_function,
            tool_schema=bedrockagentcore.ToolSchema.from_inline(
                [
                    bedrockagentcore.ToolDefinition(
                        name=target_name,
                        description=description,
                        input_schema=to_schema(input_schema),
                    )
                ]
            ),
        )
