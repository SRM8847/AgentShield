#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export TF_IN_AUTOMATION=1

unset AWS_ACCESS_KEY_ID
unset AWS_SECRET_ACCESS_KEY
unset AWS_SESSION_TOKEN
unset AWS_PROFILE
unset AWS_DEFAULT_PROFILE
unset AWS_ROLE_ARN
unset AWS_WEB_IDENTITY_TOKEN_FILE
unset AWS_CONTAINER_CREDENTIALS_RELATIVE_URI
unset AWS_CONTAINER_CREDENTIALS_FULL_URI

export AWS_EC2_METADATA_DISABLED=true
export AWS_SHARED_CREDENTIALS_FILE=/dev/null
export AWS_CONFIG_FILE=/dev/null

cd "${ROOT}"

echo "Validating AWS IAM policy templates"

python3 -m unittest discover \
  -s tests \
  -p "test_aws_policy_templates.py" \
  -v

cd "${ROOT}/infrastructure/aws/terraform"

echo "Checking Terraform formatting"

terraform fmt -check -recursive

echo "Initializing locked Terraform dependencies"

terraform init \
  -backend=false \
  -input=false \
  -lockfile=readonly

echo "Validating Terraform configuration"

terraform validate

echo "Running mocked infrastructure tests"

terraform test \
  -filter=tests/networking.tftest.hcl \
  -filter=tests/identity_registry.tftest.hcl \
  -filter=tests/data_security.tftest.hcl \
  -filter=tests/compute_security.tftest.hcl

echo "Infrastructure validation completed."
