$ErrorActionPreference = 'Stop'
$evidence = Join-Path $PSScriptRoot 'UiSimulationEvidence'

function ValuesFromEvents([string[]] $events, [string] $pattern) {
    foreach ($event in $events) {
        if ($event -match $pattern) { $Matches[1] }
    }
}

function CsvValues([string] $path) {
    $rows = @(Import-Csv -LiteralPath $path)
    if ($rows.Count -eq 0) { throw "No rows in $path" }
    $column = $rows[0].PSObject.Properties.Name[2]
    foreach ($row in $rows) { $row.$column }
}

function CheckSame([string[]] $left, [string[]] $right, [string] $what) {
    if (($left.Count -ne $right.Count) -or
        ([string]::Join(',', $left) -cne [string]::Join(',', $right))) {
        throw "Mismatch: $what"
    }
}

$baseline = @(Get-Content (Join-Path $evidence 'v3-baseline-events.txt'))
$oldQueued = @(ValuesFromEvents $baseline ' ENQUEUE (\d+)$')
$oldWritten = @(ValuesFromEvents $baseline ' WRITE end (\d+) frames=')
$oldCsv = @(CsvValues (Join-Path $evidence 'v3-baseline.csv'))
CheckSame $oldWritten $oldCsv 'baseline completed writes versus CSV'
if ($oldQueued.Count -ne ($oldWritten.Count + 1)) { throw 'Baseline did not reproduce one lost row.' }
$closeIndex = [Array]::FindIndex($baseline, [Predicate[string]] { param($x) $x -match ' CLOSE end ' })
$lateIndex = [Array]::FindLastIndex($baseline, [Predicate[string]] { param($x) $x -match ' WRITE begin ' })
if ($closeIndex -lt 0 -or $lateIndex -le $closeIndex) { throw 'Missing post-close write attempt.' }

$fixed = @(Get-Content (Join-Path $evidence 'v3-fixed-events.txt'))
$queued = @(ValuesFromEvents $fixed ' ENQUEUE (\d+)$')
$written = @(ValuesFromEvents $fixed ' WRITE end (\d+) frames=')
$csv = @(CsvValues (Join-Path $evidence 'v3-fixed.csv'))
CheckSame $queued $written 'queued versus written synthetic values'
CheckSame $queued $csv 'queued versus saved synthetic values'
if ($queued.Count -ne 149) { throw 'Unexpected fixed recording count.' }
$closes = @($fixed | Where-Object { $_ -match ' CLOSE end ' })
if ($closes.Count -ne 2 -or $closes[0] -notmatch 'frames=98$' -or
    $closes[1] -notmatch 'frames=149$') { throw 'Unexpected segment frame counts.' }
$firstWrite = [Array]::FindIndex($fixed, [Predicate[string]] { param($x) $x -match ' WRITE end ' })
if (@($fixed[0..$firstWrite] | Where-Object { $_ -match ' ENQUEUE ' }).Count -lt 2) {
    throw 'Delayed-writer test did not build a queue.'
}

$inflight = @(Get-Content (Join-Path $evidence 'v3-saved-reopened-events.txt'))
$stop = [Array]::FindIndex($inflight, [Predicate[string]] { param($x) $x -match ' USER STOP$' })
$inflightClose = [Array]::FindIndex($inflight, [Predicate[string]] { param($x) $x -match ' CLOSE begin ' })
if ($stop -lt 0 -or $inflightClose -le $stop -or
    @($inflight[($stop + 1)..($inflightClose - 1)] | Where-Object { $_ -match ' ENQUEUE ' }).Count -eq 0) {
    throw 'Expected an in-flight sample after Stop and before close.'
}
$inflightQueued = @(ValuesFromEvents $inflight ' ENQUEUE (\d+)$')
$saved = @(CsvValues (Join-Path $evidence 'v3-saved-reopened.csv'))
CheckSame $inflightQueued $saved 'in-flight capture versus reopened CSV'
if ($saved.Count -ne 4) { throw 'Unexpected reopened recording count.' }

$shutdown = @(Get-Content (Join-Path $evidence 'v3-shutdown-events.txt'))
$shutdownQueued = @(ValuesFromEvents $shutdown ' ENQUEUE (\d+)$')
$shutdownWritten = @(ValuesFromEvents $shutdown ' WRITE end (\d+) frames=')
$shutdownCsv = @(CsvValues (Join-Path $evidence 'v3-shutdown.csv'))
CheckSame $shutdownQueued $shutdownWritten 'shutdown queued versus written values'
CheckSame $shutdownQueued $shutdownCsv 'shutdown queued versus saved values'
if ($shutdownQueued.Count -ne 74 -or
    @($shutdown | Where-Object { $_ -match ' CLOSE begin frames=74 drained=True$' }).Count -ne 1) {
    throw 'Unexpected shutdown-drain result.'
}

$malformedRequests = @(Get-Content (Join-Path $evidence 'v3-final-malformed-requests.txt'))
if ($malformedRequests.Count -ne 2 -or $malformedRequests[1] -ne '22-11-C9') {
    throw 'Unexpected malformed-response request audit.'
}

$finalEvents = @(Get-Content (Join-Path $evidence 'v3-final-save-events.txt'))
$finalQueued = @(ValuesFromEvents $finalEvents ' ENQUEUE (\d+)$')
$finalWritten = @(ValuesFromEvents $finalEvents ' WRITE end (\d+) frames=')
$finalCsv = @(CsvValues (Join-Path $evidence 'v3-final-saved-reopened.csv'))
CheckSame $finalQueued $finalWritten 'final repeated capture queued versus written'
CheckSame $finalQueued $finalCsv 'final repeated capture queued versus reopened'
$finalCloses = @($finalEvents | Where-Object { $_ -match ' CLOSE end ' })
if ($finalQueued.Count -ne 52 -or $finalCloses.Count -ne 2 -or
    $finalCloses[0] -notmatch 'frames=26$' -or $finalCloses[1] -notmatch 'frames=52$') {
    throw 'Unexpected final repeated capture counts.'
}

$failure = @(Get-Content (Join-Path $evidence 'v3-final-failure-events.txt'))
if (@($failure | Where-Object { $_ -match ' CLOSE begin frames=0 drained=False$' }).Count -ne 1 -or
    @($failure | Where-Object { $_ -match ' WRITE end ' }).Count -ne 0) {
    throw 'Unexpected simulated write-failure audit.'
}

Write-Output 'PASS: baseline loss reproduced; queued, in-flight, shutdown and malformed-response evidence verified.'
