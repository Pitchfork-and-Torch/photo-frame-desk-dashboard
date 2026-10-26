$ErrorActionPreference = 'Stop'
$disks = @(Get-Disk | ForEach-Object {
  [pscustomobject]@{
    Number = [int]$_.Number
    FriendlyName = [string]$_.FriendlyName
    BusType = [string]$_.BusType
    PartitionStyle = [string]$_.PartitionStyle
    Size = [int64]$_.Size
    LogicalSectorSize = [int]$_.LogicalSectorSize
    IsBoot = [bool]$_.IsBoot
    IsSystem = [bool]$_.IsSystem
  }
})
$parts = @(Get-Partition | ForEach-Object {
  [pscustomobject]@{
    DiskNumber = [int]$_.DiskNumber
    PartitionNumber = [int]$_.PartitionNumber
    DriveLetter = [string]$_.DriveLetter
    Size = [int64]$_.Size
  }
})
$vols = @(Get-Volume | ForEach-Object {
  [pscustomobject]@{
    DriveLetter = [string]$_.DriveLetter
    FileSystemLabel = [string]$_.FileSystemLabel
    FileSystem = [string]$_.FileSystem
    Size = [int64]$_.Size
  }
})
@{ disks = $disks; parts = $parts; vols = $vols } | ConvertTo-Json -Depth 5 -Compress
