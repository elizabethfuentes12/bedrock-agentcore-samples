import ast
import math
import operator
import os

from bedrock_agentcore import BedrockAgentCoreApp
from strands import Agent, tool

# System prompt for the agent
SYSTEM_PROMPT = "You are a helpful assistant that can perform calculations. Use the calculator tool for any math problems."

# Model configuration from environment variable
MODEL_ID = os.getenv("MODEL_ID", "global.anthropic.claude-haiku-5-5")


def _pow(base, exp):
    # Integer powers are exact; bound them so nested powers can't hang the runtime.
    if abs(exp) > 1000 or (isinstance(base, int) and abs(exp) * abs(base).bit_length() > 10_000):
        raise ValueError("Result too large")
    return operator.pow(base, exp)


_OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: _pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_FUNCTIONS = {"sqrt": math.sqrt, "log": math.log, "sin": math.sin, "cos": math.cos, "tan": math.tan, "abs": abs, "round": round}


def _evaluate(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.left), _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS:
        return _FUNCTIONS[node.func.id](*[_evaluate(arg) for arg in node.args])
    if isinstance(node, ast.Name) and node.id in ("pi", "e"):
        return getattr(math, node.id)
    raise ValueError(f"Unsupported expression: {ast.dump(node)}")


@tool
def calculator(expression: str) -> str:
    """Evaluate a math expression such as "25 * 4", "sqrt(144)" or "(15 * 8 + 7) / 3".

    Args:
        expression: The expression. Supports + - * / // % **, sqrt, log, sin, cos, tan, abs, round, pi and e.
    """
    return str(_evaluate(ast.parse(expression, mode="eval").body))


# Global agent instance for reuse across invocations
agent = None

# Initialize the Bedrock Agent Core application
app = BedrockAgentCoreApp()

def create_agent(tools):
    """Create agent with lazy loading pattern for performance"""
    global agent
    if agent is None:
        agent = Agent(
            model=MODEL_ID,
            tools=[tools],
            system_prompt=SYSTEM_PROMPT
        )
    return agent

@app.entrypoint
def invoke(payload):
    """AgentCore Runtime entry point"""
    agent = create_agent(calculator)
    prompt = payload.get("prompt", "Hello!")
    result = agent(prompt)

    return {
        "response": str(result).strip()
    }

if __name__ == "__main__":
    app.run()
