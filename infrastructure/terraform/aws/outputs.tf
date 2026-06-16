output "runtimes" {
  description = "AgentCore runtime outputs."
  value = {
    for key, runtime in module.runtime : key => {
      role_arn            = runtime.role_arn
      runtime_arn         = runtime.runtime_arn
      runtime_id          = runtime.runtime_id
      container_uri       = runtime.container_uri
      ecr_repository_name = runtime.ecr_repository_name
    }
  }
}
