# Create Terraform structure to local run
* No dynamodb or s3 for remote state locking

# Registry
* Registry to hold agents detail in agent core
* API authorization IAM
* Record approval as flag from input

# Runtime
* Agent source ECR
* Permissions - Create IAM role 
* Create IAM role and policy for Permissions for each runtime
* Inbound auth - IAM
* Security cab be plublic or private
* Private - get VPC and subnets
* Environment variable as dict input and set
* VM life cycle - get inputs for timeout and life cycle
* Sample poicy in policy.json. Create a namepreifx and add it instead of using *


