# EC2 Snapshot Cleanup Lambda

This solution uses Terraform to provision AWS infrastructure for a Python Lambda function that runs inside a VPC and deletes EC2 snapshots older than one year. Terraform is the better fit here because it keeps infrastructure, packaging, and deployment in one workflow with minimal boilerplate.

## Architecture
Please refer to the PDF file Arch.drawio.pdf

## Components

- VPC with one private subnet
- Security group for the Lambda function
- Security group for the EC2 interface VPC endpoint
- EC2 interface VPC endpoint so the Lambda can call the EC2 API from a private subnet
- IAM role with CloudWatch Logs, VPC networking, `ec2:DescribeSnapshots`, and `ec2:DeleteSnapshot`
- Lambda function implemented in Python 3.12
- EventBridge rule that runs the Lambda daily

## Repository Layout

```text
.
├── .github
│   └── workflows
│       └── deploy.yml
├── README.md
├── lambda
│   └── snapshot_cleanup.py
└── terraform
    ├── main.tf
    ├── outputs.tf
    ├── providers.tf
    └── variables.tf
```

## Why Terraform

Terraform was chosen because it:

- packages the Lambda artifact as part of the plan/apply workflow
- keeps AWS infrastructure and deployment in a single toolchain
- is concise for IAM, networking, Lambda, and EventBridge resources

## How To Deploy

### 1. Prerequisites

- Terraform `>= 1.5`
- AWS CLI configured with credentials that can create VPC, IAM, Lambda, and EventBridge resources
- An AWS region input or `AWS_REGION` I set this as a repository secret
- For GitHub Actions, an IAM role that GitHub can assume through OIDC (I chose to use this for this deployment because it's a more mature 
setup, clean and repeatable)

### 2. Initialize Terraform

```bash
cd terraform
terraform init
```

### 3. Review the Plan

```bash
terraform plan -var="aws_region=us-east-2"
```

### 4. Apply the Infrastructure and Lambda Deployment

```bash
terraform apply -var="aws_region=us-east-2"
```

Terraform will:

- create the VPC, private subnet, route table, and security groups
- create the EC2 interface VPC endpoint
- create the IAM role and policies
- package `lambda/snapshot_cleanup.py` into a zip archive
- deploy the Lambda function
- create the EventBridge schedule and Lambda invoke permission

## GitHub Actions Deployment

The repository includes a GitHub Actions workflow in [.github/workflows/deploy.yml] that can deploy the Terraform-managed Lambda into an AWS account. I pass the deployement role arn as a repository secret.

### Workflow Behavior

- On pull requests, it runs `terraform fmt`, `terraform init`, `terraform validate`, and `terraform plan`
- On pushes to `main`, it runs the same checks and then executes `terraform apply`
- It can also be started manually with `workflow_dispatch`

### Required GitHub Secrets

Add these repository secrets before enabling the workflow:

- `AWS_DEPLOY_ROLE_ARN`

The workflow is configured to deploy into `us-east-2`.

The IAM role referenced by `AWS_DEPLOY_ROLE_ARN` needs permission to create and update:

- VPC, subnet, route table, security group, and VPC endpoint resources
- IAM roles and policies
- Lambda functions
- EventBridge rules and targets
- CloudWatch Logs resources used by Lambda



## Lambda Deployment Details

Packaging and deployment are handled by Terraform through the `archive_file` data source and the `aws_lambda_function` resource. No separate Serverless Framework or manual AWS CLI zip upload step is required.

If we want to do a manual deployment the equivalent flow would be (although why would we deploy manually?):

```bash
cd lambda
zip snapshot_cleanup.zip snapshot_cleanup.py
aws lambda update-function-code \
  --function-name snapshot-cleanup \
  --zip-file fileb://snapshot_cleanup.zip
```

## VPC Configuration

The Lambda is configured to run inside the VPC with:

- private subnet IDs from the Terraform-created subnet
- a Lambda security group that allows all egress
- an EC2 interface VPC endpoint inside the same subnet
- an endpoint security group that allows HTTPS from the Lambda security group

This design avoids the need for a NAT gateway while still allowing the function to call the EC2 API.

## How the Lambda Works

The function:

- connects to EC2 using `boto3`
- lists snapshots owned by the current AWS account in the configured region
- compares each snapshot `StartTime` with the current UTC time
- deletes snapshots older than `365` days
- logs each delete action and any API failures
- future enhancement would be generating a pre-delete report and sending it to resource owners one week before they get deleted using SES

## Assumptions

- Default region example is `us-east-2`
- Only snapshots owned by the current AWS account are targeted
- Retention threshold is `365` days
- The function runs once per day using EventBridge
- One private subnet is sufficient for this exercise

## Monitoring

Monitor the solution with:

- CloudWatch Logs for execution logs under `/aws/lambda/<function-name>`
- CloudWatch Metrics for Lambda `Errors`, `Invocations`, `Duration`, and `Throttles`
- EventBridge rule metrics to confirm the schedule is firing
- Optional CloudWatch alarms on Lambda `Errors > 0`
- If we want we can do a splunk integration and create alerts and queries based on errors, SNS integration can also be included to trigger a notification in case there's a failure within ghe lambda

## Cleanup

To remove all infrastructure:

```bash
cd terraform
terraform destroy -var="aws_region=us-east-2"
```
