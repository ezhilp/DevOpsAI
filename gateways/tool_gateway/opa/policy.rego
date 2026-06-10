package devopsai.agent_gateway

default allow := {
  "allow": false,
  "reason": "no matching authorization rule"
}

read_tools := {
  "read_get_resource_details",
  "read_list_supported_resource_types",
}

action_tools := {
  "action_scale_deployment",
  "action_rollout_restart",
}

admin_tools := {
  "admin_delete_resource",
  "admin_patch_resource",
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
