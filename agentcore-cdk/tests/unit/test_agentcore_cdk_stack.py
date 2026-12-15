import os

import aws_cdk as core
import aws_cdk.assertions as assertions
import pytest

from agentcore_cdk.agentcore_cdk_stack import AgentcoreCdkStack


@pytest.fixture(scope="module")
def template():
    # Synth without running scripts/build_agent_zip.sh; the asset folders only need to exist.
    os.makedirs("build/agent_package", exist_ok=True)
    os.makedirs("build/layer/python", exist_ok=True)
    app = core.App(context={"skip_build": True})
    stack = AgentcoreCdkStack(app, "agentcore-cdk")
    return assertions.Template.from_stack(stack)


def statements(template):
    for policy in template.find_resources("AWS::IAM::Policy").values():
        yield from policy["Properties"]["PolicyDocument"]["Statement"]


def actions(statement):
    return statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]]


def test_runtime_uses_code_zip_not_container(template):
    template.has_resource_properties("AWS::BedrockAgentCore::Runtime", {
        "AgentRuntimeName": "AWS_Researcher",
        "AgentRuntimeArtifact": {
            "CodeConfiguration": {"Runtime": "PYTHON_3_13", "EntryPoint": ["opentelemetry-instrument", "runtime_agent.py"]}
        },
    })
    assert not template.find_resources("AWS::ECR::Repository")
    template.has_output("AgentArn", {})


def test_gateway_uses_iam_auth(template):
    template.has_resource_properties("AWS::BedrockAgentCore::Gateway", {"AuthorizerType": "AWS_IAM"})
    template.resource_count_is("AWS::BedrockAgentCore::GatewayTarget", 2)
    gateway = next(iter(template.find_resources("AWS::BedrockAgentCore::Gateway").values()))
    assert gateway["Properties"]["ProtocolConfiguration"] == {"Mcp": {"SupportedVersions": ["2025-03-26"]}}


def test_no_wildcard_actions(template):
    for statement in statements(template):
        assert not any(a == "*" or a.endswith(":*") for a in actions(statement)), statement
        assert "iam:PassRole" not in actions(statement), statement


def test_runtime_can_invoke_only_its_gateway_and_model(template):
    assert any("bedrock-agentcore:InvokeGateway" in actions(s) for s in statements(template))
    model_resources = [s["Resource"] for s in statements(template) if "bedrock:InvokeModel" in actions(s)]
    assert model_resources and "*" not in str(model_resources)
