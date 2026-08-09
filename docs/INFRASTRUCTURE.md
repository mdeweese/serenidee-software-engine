# Infrastructure Topology

## Hardware

| Component | Spec | Role |
|-----------|------|------|
| WSL2 Linux | Ubuntu, x86 | Primary agent runtime, scripts, cron |
| GX10 Box 0 | ARM64, 121GB RAM | Ollama LLM server, 11 models loaded |
| GX10 Box 1-3 | ARM64, 121GB RAM each | Cluster nodes (SSH + DNS in progress) |
| Buzz Desktop | Windows | Team communication, agent dispatch |

## Network

```
[Internet]
    |
    +-- Cloudflare Tunnel -> serenidee.xyz
    |       |-- crm.serenidee.xyz -> localhost:8765 (CRM)
    |       |-- git.serenidee.xyz -> localhost:3000 (Forgejo)
    |
    +-- Tailscale VPN (tailnet)
    |       |-- [TAILNET-IP] (GX10 Box 0, Ollama)
    |       |-- 100.x.x.x (other cluster nodes)
    |
    +-- Home LAN
            |-- [LAN-IP] (GX10, CRM, Headscale)
```

## Services

| Service | Port | Purpose | Exposure |
|---------|------|---------|----------|
| Hermes Agent | - | AI agent runtime | Local (WSL2) |
| Ollama | 11434 | Local LLM inference | Tailscale only |
| Forgejo | 3000 | Self-hosted Git | Cloudflare Tunnel |
| Knomad CRM | 8765 | Client management | Cloudflare Tunnel |
| Buzz Relay | wss:// | Nostr messaging | Public WebSocket |
| Guardian | - | Health monitor (15min) | Cron |

## Data Security Tiers

### BUILD (safe to document, replicate, deploy)
- CRM schemas, API design, automation rules
- Content series, presentations, marketing copy
- Voice models, research notes, backlog items
- Storage: WSL, GitHub, Surge.sh, Obsidian vault

### DATA (sacred -- GX10 only)
- Real client records, contact details, policy details
- PHI, account notes, tax IDs
- Legal strategy documents
- Storage: GX10 only. No copies to WSL, GitHub, cloud, or other machines.
