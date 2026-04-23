"""Step Functions workflow service — starts executions and sends task signals."""

from __future__ import annotations

import json
import logging
import os
import uuid
from typing import Any

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class WorkflowService:
    """
    Thin wrapper around the Step Functions API.

    Responsible for starting executions and sending task success/failure
    signals for WaitForTaskToken states (human approval gate).
    """

    def __init__(
        self,
        state_machine_arn: str | None = None,
        endpoint_url: str | None = None,
        region: str | None = None,
    ) -> None:
        self._arn = state_machine_arn or os.environ.get("STEP_FUNCTIONS_ARN", "")
        _endpoint = endpoint_url or os.environ.get("STEP_FUNCTIONS_ENDPOINT_URL") or None
        _region = region or os.environ.get("AWS_REGION", "us-east-1")

        self._sfn = boto3.client(
            "stepfunctions",
            region_name=_region,
            endpoint_url=_endpoint or None,
        )

    def start_execution(
        self,
        job_id: str,
        topic: str,
        audience: str,
        tone: str,
        target_word_count: int,
    ) -> str:
        """
        Start a new state machine execution and return its ARN.

        The execution name is scoped to the job_id for easy correlation in
        the AWS Console and CloudWatch Logs.
        """
        if not self._arn:
            logger.warning(
                "STEP_FUNCTIONS_ARN not set — skipping execution start (local/mock mode)"
            )
            return f"arn:aws:states:local:000000000000:execution:mock:{job_id}"

        input_payload = json.dumps(
            {
                "jobId": job_id,
                "topic": topic,
                "audience": audience,
                "tone": tone,
                "targetWordCount": target_word_count,
            }
        )

        # Execution names must be ≤80 chars and unique per state machine
        execution_name = f"job-{job_id[:36]}"

        try:
            response = self._sfn.start_execution(
                stateMachineArn=self._arn,
                name=execution_name,
                input=input_payload,
            )
            arn = response["executionArn"]
            logger.info(
                "Step Functions execution started: %s",
                arn,
                extra={"job_id": job_id},
            )
            return arn
        except ClientError as exc:
            logger.error(
                "start_execution failed: %s",
                exc.response["Error"]["Message"],
                extra={"job_id": job_id},
            )
            raise

    def send_task_success(self, task_token: str, output: dict[str, Any]) -> None:
        """Resume a WaitForTaskToken state with a successful outcome."""
        try:
            self._sfn.send_task_success(
                taskToken=task_token,
                output=json.dumps(output),
            )
            logger.info("send_task_success completed")
        except ClientError as exc:
            logger.error("send_task_success failed: %s", exc.response["Error"]["Message"])
            raise

    def send_task_failure(self, task_token: str, error: str, cause: str) -> None:
        """Fail a WaitForTaskToken state, triggering the Catch branch."""
        try:
            self._sfn.send_task_failure(
                taskToken=task_token,
                error=error,
                cause=cause[:256],  # Step Functions caps cause at 256 chars
            )
            logger.info("send_task_failure sent: %s", error)
        except ClientError as exc:
            logger.error("send_task_failure failed: %s", exc.response["Error"]["Message"])
            raise

    def describe_execution(self, execution_arn: str) -> dict[str, Any]:
        """Return raw Step Functions execution details (for debugging)."""
        try:
            return self._sfn.describe_execution(executionArn=execution_arn)
        except ClientError as exc:
            logger.error("describe_execution failed: %s", exc.response["Error"]["Message"])
            raise
