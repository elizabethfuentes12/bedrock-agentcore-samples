from aws_cdk import (
    aws_iam as iam,
    Stack,
    aws_bedrockagentcore as bedrockagentcore,
)
from constructs import Construct


class AgentCoreRuntime(Construct):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

    def create_runtime(self, name, description, package_dir, environment_variables, model_id):
        # CodeZip artifact (no Docker): CDK zips package_dir and uploads it to S3.
        self.runtime = bedrockagentcore.Runtime(
            self,
            "Runtime",
            runtime_name=name,
            description=description,
            agent_runtime_artifact=bedrockagentcore.AgentRuntimeArtifact.from_code_asset(
                path=package_dir,
                runtime=bedrockagentcore.AgentCoreRuntime.PYTHON_3_13,
                entrypoint=["opentelemetry-instrument", "runtime_agent.py"],
            ),
            environment_variables=environment_variables,
        )
        self.grant_model(model_id)

    def grant_model(self, model_id):
        # Global inference profile: the model ARNs are only usable through this profile.
        stk = Stack.of(self)
        profile_arn = f"arn:{stk.partition}:bedrock:{stk.region}:{stk.account}:inference-profile/{model_id}"
        foundation_model = model_id.split(".", 1)[1]
        actions = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
        self.runtime.add_to_role_policy(iam.PolicyStatement(actions=actions, resources=[profile_arn]))
        self.runtime.add_to_role_policy(
            iam.PolicyStatement(
                actions=actions,
                resources=[
                    f"arn:{stk.partition}:bedrock:{stk.region}::foundation-model/{foundation_model}",
                    f"arn:{stk.partition}:bedrock:::foundation-model/{foundation_model}",
                ],
                conditions={"StringEquals": {"bedrock:InferenceProfileArn": profile_arn}},
            )
        )
