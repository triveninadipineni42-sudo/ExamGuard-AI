$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$python = Join-Path $projectRoot "venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Project virtual environment not found at $python"
}

$gmailAddress = Read-Host "Gmail address to send exam results from"
if ($gmailAddress -notmatch '^[^@\s]+@gmail\.com$') {
    throw "Enter a valid Gmail address."
}

$securePassword = Read-Host "Gmail App Password (not your normal password)" -AsSecureString
if ($securePassword.Length -eq 0) {
    throw "A Gmail App Password is required."
}

$passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
try {
    $smtpPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPointer)
    $env:SMTP_HOST = "smtp.gmail.com"
    $env:SMTP_PORT = "587"
    $env:SMTP_USERNAME = $gmailAddress
    $env:SMTP_PASSWORD = $smtpPassword -replace '\s', ''
    $env:SMTP_FROM_EMAIL = $gmailAddress
    $env:SMTP_USE_SSL = "false"

    $listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($listener) {
        $existingProcess = Get-Process -Id $listener.OwningProcess -ErrorAction Stop
        $answer = Read-Host "Port 8000 is used by $($existingProcess.ProcessName), PID $($existingProcess.Id). Stop it and start ExamGuard? (y/N)"
        if ($answer -notmatch '^(y|yes)$') {
            throw "Stop the existing server, then run this script again."
        }
        Stop-Process -Id $existingProcess.Id -Force
        Start-Sleep -Seconds 1
    }

    Write-Host "Starting ExamGuard AI. Keep this window open while using the app."
    & $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) {
        throw "ExamGuard AI stopped with exit code $LASTEXITCODE."
    }
}
finally {
    Remove-Item Env:\SMTP_HOST -ErrorAction SilentlyContinue
    Remove-Item Env:\SMTP_PORT -ErrorAction SilentlyContinue
    Remove-Item Env:\SMTP_USERNAME -ErrorAction SilentlyContinue
    Remove-Item Env:\SMTP_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:\SMTP_FROM_EMAIL -ErrorAction SilentlyContinue
    Remove-Item Env:\SMTP_USE_SSL -ErrorAction SilentlyContinue
    if ($passwordPointer -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
    }
    $smtpPassword = $null
}
