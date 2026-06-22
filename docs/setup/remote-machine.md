# Remote Machine Access

Use this only when another machine on your network needs to reach DevOpsAI services running on your development machine.

Do not expose these ports to untrusted networks. Local development ports should stay limited to trusted hosts. For MCP tool access, use the OPA-backed tool gateway or an equivalent protected ingress/gateway path before exposing services beyond a trusted development network.

## Windows Network Profile

Set the Windows network profile to private:

1. Open Settings.
2. Go to Network & Internet.
3. Select Ethernet or Wi-Fi.
4. Set Network profile to Private.

## Enable Firewall

Run PowerShell as administrator:

```powershell
netsh advfirewall set allprofiles state on
```

## Allow Required Ports

Replace `<TRUSTED_CIDR>` with your trusted local subnet, such as a VPN or
workstation CIDR.

```powershell
New-NetFirewallRule -DisplayName "DevOpsAI k3d API" -Direction Inbound -Protocol TCP -LocalPort 6445 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI k3d Ingress HTTP" -Direction Inbound -Protocol TCP -LocalPort 8080 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI k3d Ingress HTTPS" -Direction Inbound -Protocol TCP -LocalPort 8443 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI Open WebUI" -Direction Inbound -Protocol TCP -LocalPort 4000 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI Ollama" -Direction Inbound -Protocol TCP -LocalPort 11434 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI MCP" -Direction Inbound -Protocol TCP -LocalPort 8000 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI n8n" -Direction Inbound -Protocol TCP -LocalPort 5678 -RemoteAddress <TRUSTED_CIDR> -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI MongoDB" -Direction Inbound -Protocol TCP -LocalPort 27017 -RemoteAddress <TRUSTED_CIDR> -Action Allow
```

## Remote Hosts File

On the remote machine, add this hosts entry:

```text
<DEVOPS_AI_MACHINE_IP> k3d.local
```

Copy the kubeconfig to the remote machine if it needs `kubectl` access. Update the cluster server URL to use:

```text
https://k3d.local:6445
```
