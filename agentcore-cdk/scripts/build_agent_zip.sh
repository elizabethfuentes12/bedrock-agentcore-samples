#!/bin/bash
# Builds the AgentCore Runtime CodeZip package and the Lambda layer with ARM64 wheels (no Docker).
# CDK zips and uploads both folders. Run from agentcore-cdk/ (cdk synth/deploy runs it for you).
set -euo pipefail

cd "$(dirname "$0")/.."
rm -rf build/agent_package build/layer

uv pip install --quiet \
  --python-platform aarch64-manylinux2014 --python-version 3.13 --only-binary=:all: \
  --target build/agent_package -r agent_container/requirements.txt
cp agent_container/*.py build/agent_package/

uv pip install --quiet \
  --python-platform aarch64-manylinux2014 --python-version 3.13 --only-binary=:all: \
  --target build/layer/python -r layers/requirements.txt
