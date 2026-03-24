import logging
import os
from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import BotoCoreError, ClientError


LOGGER = logging.getLogger()
LOGGER.setLevel(logging.INFO)

RETENTION_DAYS = int(os.getenv("SNAPSHOT_RETENTION_DAYS", "365"))
AWS_REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-2"))


def lambda_handler(event, context):
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
    ec2_client = boto3.client("ec2", region_name=AWS_REGION)

    deleted_snapshots = []
    failed_deletions = []

    try:
        paginator = ec2_client.get_paginator("describe_snapshots")
        page_iterator = paginator.paginate(OwnerIds=["self"])
    except (BotoCoreError, ClientError) as error:
        LOGGER.exception("Failed to initialize snapshot pagination: %s", error)
        raise

    for page in page_iterator:
        for snapshot in page.get("Snapshots", []):
            snapshot_id = snapshot["SnapshotId"]
            start_time = snapshot["StartTime"]

            if start_time >= cutoff_time:
                continue

            LOGGER.info(
                "Deleting snapshot: %s created at %s",
                snapshot_id,
                start_time.isoformat(),
            )

            try:
                ec2_client.delete_snapshot(SnapshotId=snapshot_id)
                deleted_snapshots.append(snapshot_id)
            except (BotoCoreError, ClientError) as error:
                LOGGER.error("Failed to delete snapshot %s: %s", snapshot_id, error)
                failed_deletions.append({"snapshot_id": snapshot_id, "error": str(error)})

    result = {
        "retention_days": RETENTION_DAYS,
        "cutoff_time": cutoff_time.isoformat(),
        "deleted_count": len(deleted_snapshots),
        "deleted_snapshots": deleted_snapshots,
        "failed_count": len(failed_deletions),
        "failed_deletions": failed_deletions,
    }

    LOGGER.info("Snapshot cleanup summary: %s", result)
    return result
