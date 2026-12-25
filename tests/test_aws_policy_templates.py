import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

POLICIES = ROOT / "infrastructure" / "aws" / "iam"


def load_policy(filename):

    return json.loads(
        (POLICIES / filename).read_text()
    )


class TestAWSPolicyTemplates(unittest.TestCase):

    def test_policy_versions(self):

        for path in POLICIES.glob("*.json"):

            with self.subTest(policy=path.name):

                policy = json.loads(path.read_text())

                self.assertEqual(
                    policy["Version"],
                    "2012-10-17"
                )

                self.assertTrue(policy["Statement"])

    def test_ecs_trust_boundary(self):

        statement = load_policy(
            "ecs-task-trust.json"
        )["Statement"][0]

        self.assertEqual(
            statement["Principal"]["Service"],
            "ecs-tasks.amazonaws.com"
        )

        self.assertEqual(
            statement["Action"],
            "sts:AssumeRole"
        )

        self.assertIn(
            "aws:SourceAccount",
            statement["Condition"]["StringEquals"]
        )

        self.assertIn(
            "aws:SourceArn",
            statement["Condition"]["ArnLike"]
        )

    def test_agent_inference_permissions(self):

        statement = load_policy(
            "agent-model-policy.json"
        )["Statement"][0]

        self.assertEqual(
            statement["Action"],
            ["bedrock:InvokeModel"]
        )

        self.assertEqual(
            len(statement["Resource"]),
            1
        )

        self.assertIn(
            "__APPROVED_MODEL_ID__",
            statement["Resource"][0]
        )

    def test_gateway_embedding_permissions(self):

        statement = load_policy(
            "gateway-embedding-policy.json"
        )["Statement"][0]

        self.assertEqual(
            statement["Action"],
            ["bedrock:InvokeModel"]
        )

        self.assertIn(
            "amazon.titan-embed-text-v2:0",
            statement["Resource"][0]
        )

    def test_gateway_secret_permissions(self):

        statement = load_policy(
            "gateway-execution-secrets-policy.json"
        )["Statement"][0]

        self.assertEqual(
            statement["Action"],
            ["secretsmanager:GetSecretValue"]
        )

        self.assertEqual(
            set(statement["Resource"]),
            {
                "__READER_SECRET_ARN__",
                "__APPROVAL_SECRET_ARN__"
            }
        )

    def test_no_wildcard_identity_permissions(self):

        for path in POLICIES.glob("*-policy.json"):

            policy = json.loads(path.read_text())

            for statement in policy["Statement"]:

                for action in statement["Action"]:

                    self.assertNotIn("*", action)

                for resource in statement["Resource"]:

                    self.assertNotIn("*", resource)

    def test_no_cloud_mutation_permissions(self):

        allowed_actions = {
            "bedrock:InvokeModel",
            "secretsmanager:GetSecretValue"
        }

        for path in POLICIES.glob("*-policy.json"):

            policy = json.loads(path.read_text())

            for statement in policy["Statement"]:

                self.assertTrue(
                    set(statement["Action"]).issubset(
                        allowed_actions
                    )
                )


if __name__ == "__main__":
    unittest.main()
