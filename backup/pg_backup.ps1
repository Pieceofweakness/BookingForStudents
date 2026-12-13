# pg_backup.ps1 — резервное копирование BookingForStudents
$ErrorActionPreference = "Stop"

# ==== НАСТРОЙКИ — поменяй под себя ====
$DbName   = "BookingForStudents"
$DbUser   = "postgres"
$DbHost   = "localhost"
$PgDump   = "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"  # путь к pg_dump
$Root     = "C:\backup\postgres"
$LogFile  = "$Root\logs\backup_$(Get-Date -Format 'yyyyMMdd').log"
# =====================================

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$DayOfWeek = (Get-Date).DayOfWeek.value__   # 0=Вс, 1=Пн, ... 6=Сб

New-Item -ItemType Directory -Force -Path "$Root\weekly", "$Root\hourly", "$Root\logs" | Out-Null

function Write-Log($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    Add-Content -Path $LogFile -Value $line
    Write-Host $line
}

try {
    if ($DayOfWeek -eq 0) {
        # Воскресенье — полная копия
        $OutFile = "$Root\weekly\${DbName}_full_${Timestamp}.dump"
        & $PgDump -h $DbHost -U $DbUser -Fc -d $DbName -f $OutFile
        Write-Log "FULL backup: $OutFile"
    }
    else {
        # Пн–Сб — разностная (только если были изменения)
        $LastFile = "$Root\.last_count"
        $CurCount = & psql -h $DbHost -U $DbUser -d $DbName -tAc "SELECT COUNT(*) FROM bookings" 2>$null
        if ($null -eq $CurCount) { $CurCount = "0" }
        $CurCount = $CurCount.Trim()

        if ((Test-Path $LastFile) -and ((Get-Content $LastFile) -eq $CurCount)) {
            Write-Log "No changes (bookings=$CurCount). Skip."
            exit 0
        }

        Set-Content -Path $LastFile -Value $CurCount
        $OutFile = "$Root\hourly\${DbName}_diff_${Timestamp}.dump"
        & $PgDump -h $DbHost -U $DbUser -Fc -d $DbName -f $OutFile
        Write-Log "DIFF backup: $OutFile (bookings=$CurCount)"
    }

    # Удаление копий старше 30 дней
    Get-ChildItem "$Root\weekly", "$Root\hourly" -Filter "*.dump" |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } |
        Remove-Item -Force
    Write-Log "Old backups cleaned."
}
catch {
    Write-Log "ERROR: $_"
    exit 1
}
