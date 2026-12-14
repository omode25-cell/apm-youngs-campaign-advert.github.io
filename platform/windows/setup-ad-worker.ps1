#requires -Modules ActiveDirectory
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$DomainDnsName,
  [Parameter(Mandatory=$true)][string]$OrganizationalUnitDn,
  [Parameter(Mandatory=$true)][string]$WorkerComputerName,
  [string]$HostGroupName="YouthPlatform-Worker-Hosts",
  [string]$OperatorGroupName="YouthPlatform-Worker-Operators",
  [string]$GmsaName="gmsaYouthWorker"
)
$ErrorActionPreference="Stop"
Import-Module ActiveDirectory
$domain=Get-ADDomain
if ($domain.DNSRoot -ne $DomainDnsName) { throw "DomainDnsName does not match the current AD domain." }
$ou=Get-ADOrganizationalUnit -Identity $OrganizationalUnitDn -ErrorAction Stop
$hostGroup=Get-ADGroup -Filter "Name -eq '$HostGroupName'" -ErrorAction SilentlyContinue
if (-not $hostGroup) { $hostGroup=New-ADGroup -Name $HostGroupName -SamAccountName $HostGroupName -GroupScope Global -GroupCategory Security -Path $ou.DistinguishedName -PassThru }
$operatorGroup=Get-ADGroup -Filter "Name -eq '$OperatorGroupName'" -ErrorAction SilentlyContinue
if (-not $operatorGroup) { $operatorGroup=New-ADGroup -Name $OperatorGroupName -SamAccountName $OperatorGroupName -GroupScope Global -GroupCategory Security -Path $ou.DistinguishedName -PassThru }
$computer=Get-ADComputer -Identity $WorkerComputerName -ErrorAction Stop
$member=Get-ADGroupMember -Identity $hostGroup -Recursive | Where-Object DistinguishedName -eq $computer.DistinguishedName
if (-not $member) { Add-ADGroupMember -Identity $hostGroup -Members $computer }
$gmsa=Get-ADServiceAccount -Identity $GmsaName -ErrorAction SilentlyContinue
if (-not $gmsa) {
  New-ADServiceAccount -Name $GmsaName -DNSHostName "$GmsaName.$DomainDnsName" -PrincipalsAllowedToRetrieveManagedPassword $hostGroup -Path $ou.DistinguishedName
}
Write-Host "Created/verified AD worker groups and gMSA."
Write-Host "Next: replicate group membership, reboot the worker host, then run Install-ADServiceAccount $GmsaName on that host."
Write-Host "Grant 'Log on as a service' to $DomainDnsName\$GmsaName through your approved GPO. Do not grant Domain Admin or interactive logon."
Write-Host "The worker executable and service registration must be reviewed and deployed separately."
