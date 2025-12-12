# variables.tf
variable "snowflake_account" {
  description = "cq05026"
  type        = string
}

variable "snowflake_username" {
  description = "ashish"
  type        = string
}

variable "snowflake_password" {
  description = "TomarSnowFlake#12"
  type        = string
  sensitive   = true
}

variable "snowflake_role" {
  description = "accountadmin"
  type        = string
  default     = "SYSADMIN"
}

variable "snowflake_region" {
  description = "Snowflake region"
  type        = string
  default     = "ap-south-1.aws"
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

