"""
Lambda handler: AwaitHumanApproval (pre-wait setup)

This handler runs before the Step Functions WaitForTaskToken pause.
It records the task token in DynamoDB so the API can retrieve it
when the reviewer clicks Approve or Reject.

Step Functions passes the task token via context.$$.Task.Token when
the state's resource uses .waitForTaskToken.

Input includes:
  {
    "jobId": "uuid",
    "taskToken": "AQCgAAAAKgAAAA..."  (injected by Step Functions)
    ...rest of pipeline context...
  }
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Store the Step Functions task token in DynamoDB and update job status.

    The actual pause is handled by the Step Functions WaitForTaskToken resource;
    this Lambda just records state before the pause begins.
    """
    job_id = event["jobId"]
    task_token = event.get("taskToken", "")
    log = {"job_id": job_id, "stage": "AwaitHumanApproval"}
    logger.info("AwaitHumanApproval: storing task token", extra=log)

    from backend.models.job import ApprovalState, JobStage, JobStatus
    from backend.repositories.dynamodb_repo import DynamoDBRepository

    db = DynamoDBRepository()
    job = db.get_job_or_raise(job_id)

    job.mark_stage_started(JobStage.AWAIT_HUMAN_APPROVAL)
    job.approval_token = task_token
    job.approval_state = ApprovalState.PENDING
    job.status = JobStatus.AWAITING_APPROVAL
    db.put_job(job)

    logger.info("Task token stored; job is awaiting human approval", extra=log)

    # This return value is not used by Step Functions when WaitForTaskToken is active —
    # the execution is paused until SendTaskSuccess or SendTaskFailure is called.
    return {"jobId": job_id, "approvalState": "pending"}
