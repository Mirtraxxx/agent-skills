# Is this PC free enough for a heavy step (tests, screenshot runs, installs, benchmarks)?
#   pc_check.ps1          one check: prints OK or BUSY (exit 0 / 1)
#   pc_check.ps1 -Wait    checks again every 30 s until OK, up to -MaxMinutes (default 10)
#   -Tests                for a test run: needs 3 GB of available RAM instead of 12, and ignores CPU load
#   -Gpu                  also checks free VRAM (nvidia-smi)
# The limits below suit a 64 GB PC; change them to fit yours.
param([switch]$Wait, [switch]$Gpu, [switch]$Tests, [int]$MaxMinutes = 10)

$MinFreeRamGB  = 12    # less available RAM than this: busy
if ($Tests) { $MinFreeRamGB = 3 }
$MaxCpuPct     = 60    # average CPU over 3 s above this: busy (ignored with -Tests)
$MinDiskIdle   = 40    # disk idle % below this: busy (something is loading models or copying)
$MinFreeVramGB = 3     # with -Gpu: less free VRAM than this: busy
$MinFreeDiskGB = 40    # less free space than this on C: (temp, worker copies, venvs) or the project's drive: busy

function Check {
    # "Available" RAM, not "free": free leaves out the file cache, which Windows hands back at once
    $s = (Get-Counter '\Processor(_Total)\% Processor Time', '\PhysicalDisk(_Total)\% Idle Time', `
          '\Memory\Available MBytes' -SampleInterval 1 -MaxSamples 3).CounterSamples
    $ram = ($s | Where-Object Path -like '*available mbytes*' | Measure-Object CookedValue -Minimum).Minimum / 1024
    $cpu  = ($s | Where-Object Path -like '*processor*' | Measure-Object CookedValue -Average).Average
    $disk = ($s | Where-Object Path -like '*physicaldisk*' | Measure-Object CookedValue -Average).Average
    $why = @()
    if ($ram -lt $MinFreeRamGB) { $why += ("available RAM {0:N1} GB < {1}" -f $ram, $MinFreeRamGB) }
    if (-not $Tests -and $cpu -gt $MaxCpuPct) { $why += ("CPU {0:N0}% > {1}%" -f $cpu, $MaxCpuPct) }
    if ($disk -lt $MinDiskIdle) { $why += ("disk idle {0:N0}% < {1}%" -f $disk, $MinDiskIdle) }
    $free = @{}
    foreach ($d in @('C', (Get-Location).Drive.Name) | Select-Object -Unique) {
        $free[$d] = (Get-PSDrive $d).Free / 1GB
        if ($free[$d] -lt $MinFreeDiskGB) {
            $why += ("free space on {0}: {1:N0} GB < {2}" -f $d, $free[$d], $MinFreeDiskGB)
        }
    }
    $vram = $null
    if ($Gpu) {
        try {
            $q = (nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits) -split ','
            $vram = ([double]$q[1] - [double]$q[0]) / 1024
            if ($vram -lt $MinFreeVramGB) { $why += ("free VRAM {0:N1} GB < {1}" -f $vram, $MinFreeVramGB) }
        } catch { $why += "VRAM unknown (nvidia-smi failed)" }
    }
    $line = "available RAM {0:N1} GB, CPU {1:N0}%, disk idle {2:N0}%" -f $ram, $cpu, $disk
    foreach ($d in $free.Keys) { $line += (", {0}: {1:N0} GB free" -f $d, $free[$d]) }
    if ($null -ne $vram) { $line += (", free VRAM {0:N1} GB" -f $vram) }
    return @{ ok = ($why.Count -eq 0); line = $line; why = ($why -join '; ') }
}

$deadline = (Get-Date).AddMinutes($MaxMinutes)
while ($true) {
    $r = Check
    if ($r.ok) { Write-Output "OK: $($r.line)"; exit 0 }
    if (-not $Wait -or (Get-Date) -gt $deadline) {
        Write-Output "BUSY: $($r.why) ($($r.line)). Do not start the heavy step; stop and report it."
        exit 1
    }
    Write-Output "busy ($($r.why)), checking again in 30 s"
    Start-Sleep -Seconds 30
}
