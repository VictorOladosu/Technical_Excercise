variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Name prefix for resources."
  type        = string
  default     = "snapshot-cleanup"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "private_subnet_cidr" {
  description = "CIDR block for the private subnet."
  type        = string
  default     = "10.0.1.0/24"
}

variable "schedule_expression" {
  description = "EventBridge schedule expression for the Lambda trigger."
  type        = string
  default     = "rate(1 day)"
}

variable "snapshot_retention_days" {
  description = "Retention period in days for snapshots."
  type        = number
  default     = 365
}

variable "tags" {
  description = "Common tags applied to resources."
  type        = map(string)
  default = {
    Project     = "snapshot-cleanup"
    ManagedBy   = "terraform"
    Environment = "dev"
  }
}
