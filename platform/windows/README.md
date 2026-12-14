# Windows Server support

The API is container-first and can run through Docker on supported Windows Server configurations, or under Node.js 20 with a managed service wrapper. Cloud Run is the recommended API runtime; Windows Server may host an on-premise worker or reverse proxy if required. Use TLS, least-privilege service accounts, patching, backups, Windows Defender and centralized logs. Never store cloud credentials in scripts or source control.

## Active Directory worker identity
Use `setup-ad-worker.ps1` from an elevated PowerShell session with the ActiveDirectory module and delegated OU permissions. It creates/validates a worker-host security group, an operator group and a group Managed Service Account (gMSA), then adds the named worker computer to the host group. After AD replication and a host reboot, install the gMSA on the worker host with `Install-ADServiceAccount gmsaYouthWorker`. Grant “Log on as a service” through an approved GPO. Keep worker operators separate from the service identity; do not grant Domain Admin or interactive logon. The script is a domain-specific template and must be reviewed by the client's AD administrator before execution.
