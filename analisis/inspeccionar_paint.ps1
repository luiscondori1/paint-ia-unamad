# ===========================================================================
# Fase 1 - Analisis de caja negra / caja gris de MS Paint
# Usa la API UI Automation de Windows (la misma que usan Inspect.exe y
# Accessibility Insights) para volcar el arbol de controles de la ventana,
# y Get-Process para listar las DLL cargadas y el consumo de memoria.
# Uso:  powershell -ExecutionPolicy Bypass -File analisis\inspeccionar_paint.ps1
# ===========================================================================
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$salida = Split-Path -Parent $MyInvocation.MyCommand.Path

# 1. Ejecutar Paint y esperar su ventana principal
Start-Process "mspaint.exe"
$proc = $null
for ($i = 0; $i -lt 40 -and -not $proc; $i++) {
    Start-Sleep -Milliseconds 500
    $proc = Get-Process mspaint -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
}
if (-not $proc) { throw "No se encontro la ventana de Paint" }
Start-Sleep -Seconds 3   # dar tiempo a que cargue toda la interfaz
$proc.Refresh()

# 2. Recorrer el arbol de UI Automation (vista de controles)
$raiz   = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$lineas = New-Object System.Collections.Generic.List[string]
$conteo = @{}

function Recorrer($elem, $nivel) {
    if ($nivel -gt 12) { return }
    $c    = $elem.Current
    $tipo = $c.ControlType.ProgrammaticName -replace 'ControlType\.', ''
    $conteo[$tipo] = 1 + [int]$conteo[$tipo]
    $atajo = if ($c.AcceleratorKey) { "  [atajo: $($c.AcceleratorKey)]" } else { "" }
    $lineas.Add(("  " * $nivel) + "[$tipo] `"$($c.Name)`"  id=$($c.AutomationId)$atajo")
    $hijo = $walker.GetFirstChild($elem)
    while ($hijo) { Recorrer $hijo ($nivel + 1); $hijo = $walker.GetNextSibling($hijo) }
}
Recorrer $raiz 0

$enc = "ARBOL UI AUTOMATION - MS Paint ($((Get-Date).ToString('yyyy-MM-dd HH:mm')))`n" +
       "Proceso: $($proc.ProcessName)  PID=$($proc.Id)  Ruta=$($proc.Path)`n" +
       "Version: $($proc.MainModule.FileVersionInfo.ProductVersion)`n" +
       "Total de elementos: $($lineas.Count)`n" + ("=" * 70)
($enc, $lineas) | Out-File "$salida\arbol_ui_paint.txt" -Encoding utf8

"TIPO DE CONTROL;CANTIDAD" | Out-File "$salida\resumen_controles_paint.csv" -Encoding utf8
$conteo.GetEnumerator() | Sort-Object Value -Descending |
    ForEach-Object { "$($_.Key);$($_.Value)" } |
    Out-File "$salida\resumen_controles_paint.csv" -Append -Encoding utf8

# 3. Caja gris: DLL cargadas y consumo de memoria
$proc.Refresh()
$mods = $proc.Modules | Sort-Object ModuleName
"DLL CARGADAS POR MS PAINT (total: $($mods.Count))`n" + ("=" * 70) | Out-File "$salida\dlls_paint.txt" -Encoding utf8
$mods | ForEach-Object { "{0,-45} {1}" -f $_.ModuleName, $_.FileName } |
    Out-File "$salida\dlls_paint.txt" -Append -Encoding utf8

$memMB = [math]::Round($proc.WorkingSet64 / 1MB, 1)
"paint_memoria_mb;$memMB" | Out-File "$salida\memoria_paint.txt" -Encoding utf8
Write-Output "Elementos UI: $($lineas.Count) | DLL: $($mods.Count) | Memoria: $memMB MB | HWND: $($proc.MainWindowHandle)"
