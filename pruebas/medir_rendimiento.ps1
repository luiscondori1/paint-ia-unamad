# ===========================================================================
# Fase 4 - Cuadro comparativo: tiempo de arranque (hasta que aparece la ventana)
# y consumo de memoria (Working Set), MS Paint frente a Paint IA. 3 corridas c/u.
# Uso (desde la raíz): powershell -ExecutionPolicy Bypass -File pruebas\medir_rendimiento.ps1
# ===========================================================================
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$filas = New-Object System.Collections.Generic.List[string]
$filas.Add("PROGRAMA;CORRIDA;ARRANQUE_MS;MEMORIA_MB;DLL_CARGADAS")

function Medir($nombre, $exe, $argumentos, $nombreProceso, $corrida) {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    # Nota: $args es una variable reservada de PowerShell, por eso se usa $argumentos
    if ($argumentos) { $proc = Start-Process $exe -ArgumentList $argumentos -WorkingDirectory $raiz -PassThru }
    else { $proc = Start-Process $exe -WorkingDirectory $raiz -PassThru }
    $p = $null
    while (-not $p -and $sw.ElapsedMilliseconds -lt 30000) {
        Start-Sleep -m 50
        # Paint se lanza por un alias de aplicación (otro PID), así que se busca por nombre;
        # Python se busca por el PID exacto que se inició
        if ($nombreProceso -eq "mspaint") { $p = Get-Process mspaint -EA 0 | ? { $_.MainWindowHandle -ne 0 } | select -f 1 }
        else { $p = Get-Process -Id $proc.Id -EA 0 | ? { $_.MainWindowHandle -ne 0 } }
    }
    $ms = $sw.ElapsedMilliseconds
    Start-Sleep 4; $p.Refresh()
    $mem = [math]::Round($p.WorkingSet64 / 1MB, 1)
    $dll = $p.Modules.Count
    $filas.Add("$nombre;$corrida;$ms;$mem;$dll")
    $p.CloseMainWindow() | Out-Null; Start-Sleep 2
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
}

Get-Process mspaint -EA 0 | % { $_.CloseMainWindow() | Out-Null }; Start-Sleep 2
foreach ($i in 1..3) {
    Medir "MS Paint" "mspaint.exe" $null "mspaint" $i
    Medir "Paint IA" "pythonw.exe" @("main.py") "pythonw" $i
}
$filas | Out-File "$raiz\pruebas\resultados_rendimiento.csv" -Encoding utf8
$filas
