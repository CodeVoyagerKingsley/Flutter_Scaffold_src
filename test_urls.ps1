$targets = @(
    @{ Name = 'pub_index';        Url = 'https://pub.dev';              IsStorage = $false }
    @{ Name = 'flutter_storage';  Url = 'https://storage.googleapis.com'; IsStorage = $true }
    @{ Name = 'android_maven';    Url = 'https://maven.google.com';      IsStorage = $true }
)

function Test-Url {
    param($Name, $Url, [bool]$IsStorage)
    $method = if ($IsStorage) { 'GET' } else { 'HEAD' }
    $headers = @{ 'User-Agent' = 'probe'; 'Range' = 'bytes=0-0' }
    try {
        $sw = [Diagnostics.Stopwatch]::StartNew()
        $r = Invoke-WebRequest -Uri $Url -Method (if ($IsStorage) { 'GET' } else { 'HEAD' }) `
            -Headers @{ 'User-Agent' = 'probe'; 'Range' = 'bytes=0-0' } `
            -TimeoutSec 30 -SkipCertificateCheck -ErrorAction Stop
        $elapsed = $sw.ElapsedMilliseconds
        $ok = if ($IsStorage) {
            @(200, 206, 400, 403, 405, 416) -contains $_.StatusCode.value__
        } else {
            $_.StatusCode -in 200..299
        }
        [pscustomobject]@{
            Name       = $Name
            Url        = $Url
            Success    = $ok
            StatusCode = $_.StatusCode
            LatencyMs  = $sw.ElapsedMilliseconds
        }
    }
    catch {
        [pscustomobject]@{
            Name       = $Name
            Url        = $Url
            Success    = $false
            Error      = ($_.Exception.Message -replace "`r|`n", ' ')  # Remove newlines
        }
    }
}

$results = foreach ($t in @(
    @{ Name = 'pub_index';        Url = 'https://pub.dev';              IsStorage = $false }
    @{ Name = 'flutter_storage';  Url = 'https://storage.googleapis.com'; IsStorage = $true }
    @{ Name = 'android_maven';    Url = 'https://maven.google.com';      IsStorage = $true }
)) {
    Test-Url -Name $t.Name -Url $t.Url -IsStorage $t.IsStorage
}

$results | Format-Table Name, Url, Success, StatusCode, LatencyMs, Error -AutoSize