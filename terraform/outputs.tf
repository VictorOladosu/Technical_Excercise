output "lambda_function_name" {
  description = "Name of the deployed Lambda function."
  value       = aws_lambda_function.snapshot_cleanup.function_name
}

output "private_subnet_id" {
  description = "Private subnet ID used by the Lambda function."
  value       = aws_subnet.private.id
}

output "lambda_security_group_id" {
  description = "Security group ID attached to the Lambda function."
  value       = aws_security_group.lambda.id
}

output "ec2_vpc_endpoint_id" {
  description = "Interface VPC endpoint for the EC2 API."
  value       = aws_vpc_endpoint.ec2.id
}
