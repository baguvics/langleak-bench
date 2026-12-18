# sweep-qwen38fn.ps1 - llama-server sweep for Qwen3.8-Flash-Next UD-Q2_0 (Windows PowerShell 5.1)
# Published copy: local folder paths replaced by <local>.
# Starts ONE server per config on its own port, measures, stops it BY PID. Never touches other llama-server processes.
param(
  [string[]]$Configs = @('A0','A1','B1','B2','C1'),   # stage 1; stage 2: K,U,T5,T12,S,P,M
  [int]$Port = 8377,
  [int]$NPredict = 600,
  [int]$Rounds = 1,
  [string]$Best = 'B2',                               # base config for the stage 2 arms
  [string[]]$DepthFor = @('B2'),                      # the 9k-depth test only for these configs
  [double]$SkipBelow = 10                             # first measured answer slower than this: skip the rest of the config
)
$ErrorActionPreference = 'Stop'
$Bin   = '<local>\langfix\out\clean-copy\llama-server.exe'
$Dir   = '<local>\wave\active\qwen38fn-q2\UD-Q2_0'
$Model = Join-Path $Dir 'Qwen3.8-Flash-Next-UD-Q2_0-00001-of-00003.gguf'
$Mtp   = '<local>\wave\active\qwen38fn-q2\MTP\mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf'
$Out   = '<local>\wave\active\qwen38fn-q2\sweep'      # on C: (NVMe), never E:
New-Item -ItemType Directory -Force $Out | Out-Null

$Common = @('-m',$Model,'-c','16384','--jinja','-np','1','--host','127.0.0.1','--port',"$Port",
            '-fa','on','-b','2048','--cache-ram','0','-lv','4')
$Arms = @{
  A0 = @('--fit','on','-t','6','-ub','512')                                                  # today's bench line
  A1 = @('--fit','on','--moe-cache-mib','3600','-t','6','-ub','512')                        # fit + ~10% cache
  B1 = @('--fit','off','-ngl','all','-cmoe','--moe-cache-mib','8000','-t','6','-ub','512')
  B2 = @('--fit','off','-ngl','all','-cmoe','--moe-cache-mib','10000','-t','6','-ub','512')
  B3 = @('--fit','off','-ngl','all','-cmoe','--moe-cache-mib','6000','-t','6','-ub','512')
  C1 = @('--fit','off','-ngl','all','-ncmoe','40','--moe-cache-mib','4000','-t','6','-ub','512')
}
# stage 2 arms = $Best with one change each
function Swap-Arg([string[]]$a, [string]$flag, [string]$val) {
  $r = @($a); $i = [array]::IndexOf($r, $flag)
  if ($i -ge 0) { $r[$i+1] = $val } else { $r += @($flag, $val) }
  return ,$r
}
$b = $Arms[$Best]
$Arms['K']   = $b + @('-ctk','q8_0','-ctv','q8_0')
$Arms['U']   = Swap-Arg $b '-ub' '256'
$Arms['T5']  = Swap-Arg $b '-t' '5'
$Arms['T12'] = Swap-Arg $b '-t' '12'
$Arms['S']   = $b + @('--moe-cache-cpu-share','0.5')
$Arms['P']   = $b + @('--prio','2')
$Arms['M']   = (Swap-Arg $b '--moe-cache-mib' '7000') + @('-md',$Mtp,'--spec-type','draft-mtp','--spec-draft-n-max','3','-ngld','all')

# ---------- preflight ----------
$sizes = @{ '00001' = 10946618; '00002' = 41738806688; '00003' = 28800138432 }
foreach ($k in $sizes.Keys) {
  $f = Join-Path $Dir "Qwen3.8-Flash-Next-UD-Q2_0-$k-of-00003.gguf"
  if (-not (Test-Path $f) -or (Get-Item $f).Length -ne $sizes[$k]) { throw "shard $k missing or incomplete: $f" }
}
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { throw "port $Port is busy" }
$gpu = (& nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits) -split ','
if ([int]$gpu[0] -gt 2500 -or [int]$gpu[1] -gt 30) { throw "GPU is busy (used $($gpu[0]) MiB, util $($gpu[1])%). Not starting." }
$others = Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" | Select-Object ProcessId, CommandLine
if ($others) { Write-Host "Other llama-server processes are running; they are NOT touched:"; $others | Format-List }
$VramBase = [int]$gpu[0]

# ---------- helpers ----------
# Clean stop: Ctrl+C from a child PowerShell attached to the server's console, so the server prints its exit stats.
$CtrlC = Join-Path $Out 'send-ctrlc.ps1'
@'
param([int]$TargetPid)
Add-Type -Namespace W -Name K -MemberDefinition @"
[DllImport("kernel32.dll")] public static extern bool FreeConsole();
[DllImport("kernel32.dll")] public static extern bool AttachConsole(uint pid);
[DllImport("kernel32.dll")] public static extern bool SetConsoleCtrlHandler(IntPtr h, bool add);
[DllImport("kernel32.dll")] public static extern bool GenerateConsoleCtrlEvent(uint e, uint g);
"@
[W.K]::FreeConsole() | Out-Null
if ([W.K]::AttachConsole([uint32]$TargetPid)) {
  [W.K]::SetConsoleCtrlHandler([IntPtr]::Zero, $true) | Out-Null
  [W.K]::GenerateConsoleCtrlEvent(0, 0) | Out-Null
  Start-Sleep -Seconds 2
}
'@ | Set-Content -Encoding ascii $CtrlC

function Stop-Own([int]$ServerPid) {
  $p = Get-Process -Id $ServerPid -ErrorAction SilentlyContinue
  if (-not $p -or $p.ProcessName -ne 'llama-server') { return }
  Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',$CtrlC,'-TargetPid',"$ServerPid" -WindowStyle Hidden -Wait
  if (-not $p.WaitForExit(30000)) { Stop-Process -Id $ServerPid -Force }        # by PID only
  Start-Sleep -Seconds 3
  if (Get-Process -Id $ServerPid -ErrorAction SilentlyContinue) { throw "PID $ServerPid is still alive" }
  for ($i = 0; $i -lt 30; $i++) {                                              # wait until VRAM is released
    $u = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
    if ($u -le $VramBase + 500) { break }; Start-Sleep -Seconds 2
  }
}

# Sampler + watchdog job. Primary sources need no performance counters (they were not readable from the agent shell);
# the perf classes are tried as optional extras and left blank when missing.
$SamplerBlock = {
  param($ServerPid, $Csv, $MinAvailMB)
  $low = 0; $pfPrev = $null
  'time,avail_mb,ws_gb,private_gb,pagefaults_soft_hard_s,gpu_used_mb,hard_pages_input_s,c_read_mb_s,vram_shared_mb' | Set-Content $Csv
  while (Get-Process -Id $ServerPid -ErrorAction SilentlyContinue) {
    $os = Get-CimInstance Win32_OperatingSystem
    $avail = [int]($os.FreeVirtualMemory / 1024)      # free commit (RAM + page file), MB: running out of it is what crashes; mapped model pages are reclaimable and do not count
    $p  = Get-CimInstance Win32_Process -Filter "ProcessId=$ServerPid"
    $nv = (& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
    $pf = 0
    if ($null -ne $pfPrev) { $pf = ($p.PageFaults - $pfPrev) / 2 }      # soft + hard; mmap page-ins are NOT in process I/O counters
    $pfPrev = $p.PageFaults
    $pin = ''; $crd = ''; $shr = ''
    try {
      $pin = (Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory -ErrorAction Stop).PagesInputPersec      # hard faults
      $crd = [math]::Round((Get-CimInstance Win32_PerfFormattedData_PerfDisk_LogicalDisk -Filter "Name='C:'" -ErrorAction Stop).DiskReadBytesPersec / 1MB, 1)
      $g   = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -ErrorAction Stop |
             Where-Object { $_.Name -like "pid_$($ServerPid)_*" }
      $shr = [math]::Round(($g | Measure-Object SharedUsage -Sum).Sum / 1MB)
    } catch { }
    $row = @((Get-Date).ToString('HH:mm:ss'), $avail, [math]::Round($p.WorkingSetSize / 1GB, 2), [math]::Round($p.PrivatePageCount / 1GB, 2),
             [math]::Round($pf), "$nv".Trim(), $pin, $crd, $shr)
    ($row -join ',') | Add-Content $Csv
    if ($avail -lt $MinAvailMB) { $low++ } else { $low = 0 }
    if ($low -ge 10) {                                                          # ~20 s under the floor: stop OUR pid
      Stop-Process -Id $ServerPid -Force
      "WATCHDOG: available RAM < $MinAvailMB MB for 20 s, stopped PID $ServerPid" | Add-Content ($Csv + '.watchdog')
      break
    }
    Start-Sleep -Seconds 2
  }
}

function Ask([string]$Text, [int]$MaxTokens) {
  $body = @{ messages = @(@{ role = 'user'; content = $Text }); max_tokens = $MaxTokens; stream = $false
             temperature = 1.0; top_p = 0.95; top_k = 20; seed = 42; cache_prompt = $false } | ConvertTo-Json -Depth 6
  $r = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/chat/completions" -Method Post -ContentType 'application/json; charset=utf-8' `
         -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 3600
  return $r.timings
}

# Prompts: put 3 real benchmark prompts (different languages) into prompts.txt, UTF-8, one per line.
# Expert usage depends on the language, so English-only prompts overstate the cache hit rate.
$Prompts = @(
  'Write a detailed technical article of about 1500 words on how a mixture-of-experts language model routes tokens.',
  'Write a detailed essay of about 1500 words on the history of railways in Europe. Answer in German.',
  'Write a detailed guide of about 1500 words on drilling horizontal wells. Answer in Russian.'
)
$pf = Join-Path $Out 'prompts.txt'
if (Test-Path $pf) { $Prompts = @(Get-Content $pf -Encoding UTF8 | Where-Object { $_.Trim() }) }
$Para  = 'The quick survey of the field notes that every layer routes each token to ten of its five hundred and twelve experts. '
$Depth = ($Para * 330)                                                       # roughly 8-9k tokens; repetitive, flatters the cache
$df = Join-Path $Out 'depth.txt'
if (Test-Path $df) { $Depth = (Get-Content $df -Encoding UTF8 -Raw) }       # better: real text of ~9k tokens
$Depth = $Depth + "`n`nSummarise the text above, then continue it with 800 new words."

# ---------- main loop ----------
$Results = Join-Path $Out 'results.csv'
if (-not (Test-Path $Results)) { 'config,phase,prompt,prompt_n,prompt_tps,gen_n,gen_tps,args' | Set-Content $Results }
foreach ($name in $Configs) {
  if (-not $Arms.ContainsKey($name)) { Write-Host "unknown config $name"; continue }
  $log  = Join-Path $Out "$name.server.log"
  $csv  = Join-Path $Out "$name.sys.csv"
  $argv = $Common + $Arms[$name] + @('--log-file', $log)
  Write-Host "=== $name : $($Arms[$name] -join ' ')"
  $srv = Start-Process -FilePath $Bin -ArgumentList $argv -PassThru -WindowStyle Minimized   # own console window, needed for Ctrl+C
  Set-Content (Join-Path $Out 'server.pid') $srv.Id
  $job = Start-Job -ScriptBlock $SamplerBlock -ArgumentList $srv.Id, $csv, 3000   # MinAvailMB: not validated, see section 3
  try {
    $t0 = Get-Date; $ok = $false
    while (((Get-Date) - $t0).TotalMinutes -lt 20 -and -not $srv.HasExited) {
      try { if ((Invoke-RestMethod "http://127.0.0.1:$Port/health" -TimeoutSec 5).status -eq 'ok') { $ok = $true; break } } catch { }
      Start-Sleep -Seconds 5
    }
    if (-not $ok) { "$name,LOAD_FAILED,,,,,,$($Arms[$name] -join ' ')" | Add-Content $Results; continue }
    Write-Host ("loaded in {0:N0} s" -f ((Get-Date) - $t0).TotalSeconds)
    # warm-up: pages the hot experts in from NVMe and fills the GPU expert cache; reported but not the result
    foreach ($i in 0..($Prompts.Count - 1)) {
      $t = Ask $Prompts[$i] 300
      "$name,warmup,$i,$($t.prompt_n),$($t.prompt_per_second),$($t.predicted_n),$($t.predicted_per_second),$($Arms[$name] -join ' ')" | Add-Content $Results
    }
    $slow = $false
    foreach ($r in 1..$Rounds) {
      foreach ($i in 0..($Prompts.Count - 1)) {
        if ($slow) { break }
        $t = Ask $Prompts[$i] $NPredict
        if ($i -eq 0 -and [double]$t.predicted_per_second -lt $SkipBelow) { $slow = $true }
        "$name,measure$r,$i,$($t.prompt_n),$($t.prompt_per_second),$($t.predicted_n),$($t.predicted_per_second),$($Arms[$name] -join ' ')" | Add-Content $Results
        Write-Host ("  prompt {0}: gen {1:N1} tok/s over {2} tokens, prompt {3:N0} tok/s" -f $i, $t.predicted_per_second, $t.predicted_n, $t.prompt_per_second)
      }
    }
    if ($slow -or $DepthFor -notcontains $name) { continue }
    $t = Ask $Depth 1000                                                        # generation at ~9k tokens of depth
    "$name,depth,long,$($t.prompt_n),$($t.prompt_per_second),$($t.predicted_n),$($t.predicted_per_second),$($Arms[$name] -join ' ')" | Add-Content $Results
    Write-Host ("  depth: gen {0:N1} tok/s at {1} prompt tokens, prompt {2:N0} tok/s" -f $t.predicted_per_second, $t.prompt_n, $t.prompt_per_second)
  }
  catch { "$name,ERROR,,,,,,$($_.Exception.Message -replace '[,\r\n]',' ')" | Add-Content $Results; Write-Host "  error: $_" }
  finally {
    Stop-Own $srv.Id
    Stop-Job $job -ErrorAction SilentlyContinue; Remove-Job $job -Force -ErrorAction SilentlyContinue
    if (Test-Path $log) {
      Select-String -Path $log -Pattern 'MoE cache|llama_moe_cache|offloaded|host experts|lazy|fit' |
        Select-Object -ExpandProperty Line | Set-Content (Join-Path $Out "$name.placement.txt")
    }
    if (Test-Path $csv) {
      $s = Import-Csv $csv
      if ($s) {
        $n = { param($col, $kind) ($s | ForEach-Object { [double]$_.$col } | Measure-Object -Maximum -Minimum).$kind }
        Write-Host ("  peak working set {0} GB, private {1} GB, GPU used {2} MiB (baseline {3}), min available RAM {4} MB, max page faults/s (soft+hard) {5}" -f `
          (& $n 'ws_gb' 'Maximum'), (& $n 'private_gb' 'Maximum'), (& $n 'gpu_used_mb' 'Maximum'), $VramBase,
          (& $n 'avail_mb' 'Minimum'), (& $n 'pagefaults_soft_hard_s' 'Maximum'))
      }
    }
  }
}
Write-Host "done: $Results"
