package devopsai.agent_gateway

default allow := {
  "allow": false,
  "reason": "no matching authorization rule"
}

read_tools := {
  "get_resource_details",
  "list_supported_resource_types",
}

action_tools := {
  "scale_deployment",
  "rollout_restart",
}

admin_tools := {
  "delete_resource",
  "patch_resource",
}

allow := {"allow": true, "reason": "read tool allowed"} if {
  read_tools[input.tool.name]
  input.user.email != ""
}

allow := {"allow": true, "reason": "operator action allowed"} if {
  action_tools[input.tool.name]
  input.user.role == "operator"
}

allow := {"allow": true, "reason": "admin tool allowed"} if {
  admin_tools[input.tool.name]
  input.user.role == "admin"
}

allow := {"allow": true, "reason": "platform admin group allowed"} if {
  input.user.groups[_] == "platform-admins"
}