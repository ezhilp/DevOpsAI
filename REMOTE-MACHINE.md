# In Mult machine setup enable firewall and set firewall rule to allow specific ports
* In Windows set the network profile to private. Settings -> Network & InterNet -> Ethernet/Wi-Fi -> Select the Network -> Netowrk profile to private.
* Enable firewall `netsh advfirewall set allprofiles state on`
* Firewall rules for specific ports
```
New-NetFirewallRule -DisplayName "DevOpsAI k3d API" -Direction Inbound -Protocol TCP -LocalPort 6445 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI k3d Ingress HTTP" -Direction Inbound -Protocol TCP -LocalPort 8080 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI k3d Ingress HTTPS" -Direction Inbound -Protocol TCP -LocalPort 8443 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI OpenWebUI" -Direction Inbound -Protocol TCP -LocalPort 3000 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI Ollama" -Direction Inbound -Protocol TCP -LocalPort 11434 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI mcp" -Direction Inbound -Protocol TCP -LocalPort 8000 -RemoteAddress 192.168.1.0/24 -Action Allow
New-NetFirewallRule -DisplayName "DevOpsAI n8n" -Direction Inbound -Protocol TCP -LocalPort 5678 -RemoteAddress 192.168.1.0/24 -Action Allow
```