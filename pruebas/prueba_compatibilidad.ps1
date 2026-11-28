# ===========================================================================
# Fase 4 - Interoperabilidad: los archivos guardados por Paint IA deben abrirse
# sin errores en el MS Paint original. Para cada archivo se verifica que Paint
# muestre su nombre en el título y que no aparezca ningún cuadro de error.
# Uso (desde la raíz): powershell -ExecutionPolicy Bypass -File pruebas\prueba_compatibilidad.ps1
# ===========================================================================
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]; $S = [System.Windows.Automation.TreeScope]
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$salidas = Join-Path $raiz "pruebas\salidas"
$reporte = New-Object System.Collections.Generic.List[string]
$reporte.Add("ARCHIVO;FORMATO;TAMANO_BYTES;ABRE_EN_PAINT;DIALOGOS_DE_ERROR;TITULO_PAINT")

foreach ($f in Get-ChildItem $salidas -Filter "casa_paint_ia.*") {
    Get-Process mspaint -EA 0 | % { $_.CloseMainWindow() | Out-Null }; Start-Sleep 2
    Start-Process "mspaint.exe" -ArgumentList "`"$($f.FullName)`""
    $p = $null
    for ($i = 0; $i -lt 40 -and -not $p; $i++) { Start-Sleep -m 500; $p = Get-Process mspaint -EA 0 | ? { $_.MainWindowHandle -ne 0 } | select -f 1 }
    Start-Sleep 3; $p.Refresh()
    $win = $A::FromHandle($p.MainWindowHandle)
    $titulo = $win.Current.Name
    $dialogos = $win.FindAll($S::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Window))).Count
    $abre = ($titulo -like "$($f.BaseName)*Paint") -and ($dialogos -eq 0)
    $reporte.Add("$($f.Name);$($f.Extension.TrimStart('.').ToUpper());$($f.Length);$(if($abre){'SI'}else{'NO'});$dialogos;$titulo")
    if ($f.Extension -eq ".png") {
        & python "$raiz\analisis\captura_ventana.py" $p.MainWindowHandle "$raiz\informe\img\paint_abre_replica.png" | Out-Null
    }
}
Get-Process mspaint -EA 0 | % { $_.CloseMainWindow() | Out-Null }
$reporte | Out-File "$raiz\pruebas\resultados_compatibilidad.csv" -Encoding utf8
$reporte
