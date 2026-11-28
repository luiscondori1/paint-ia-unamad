# Fase 2: MS Paint vuelve a codificar y guarda la imagen de prueba de 10x10 px.
# Se abre el archivo, se voltea 2 veces (queda igual pero "modificado") y se usa Archivo > Guardar.
param([string]$Archivo)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A=[System.Windows.Automation.AutomationElement]; $S=[System.Windows.Automation.TreeScope]
function Buscar($raiz,$prop,$valor,$tipo){
  $c=New-Object System.Windows.Automation.PropertyCondition($prop,$valor)
  for($i=0;$i -lt 20;$i++){ $r=$raiz.FindAll($S::Descendants,$c)|?{-not $tipo -or $_.Current.ControlType.ProgrammaticName -eq "ControlType.$tipo"}|select -f 1; if($r){return $r}; Start-Sleep -m 250 }
  throw "No encontrado: $valor" }
function Patron($e,$pat){ $e.GetCurrentPattern($pat::Pattern) }
Get-Process mspaint -EA 0 | %{ $_.CloseMainWindow() | Out-Null }; Start-Sleep 2
$antes = (Get-FileHash $Archivo).Hash
Start-Process "mspaint.exe" -ArgumentList "`"$Archivo`""
$p=$null; for($i=0;$i -lt 40 -and -not $p;$i++){Start-Sleep -m 500; $p=Get-Process mspaint -EA 0|?{$_.MainWindowHandle -ne 0}|select -f 1}
Start-Sleep 3; $win=$A::FromHandle($p.MainWindowHandle)
for($k=0;$k -lt 2;$k++){
  (Patron (Buscar $win $A::AutomationIdProperty "Flip") ([System.Windows.Automation.ExpandCollapsePattern])).Expand(); Start-Sleep -m 600
  $item = $A::RootElement.FindAll($S::Descendants,(New-Object System.Windows.Automation.PropertyCondition($A::ProcessIdProperty,$p.Id))) | ?{ $_.Current.Name -like "*horizontal*" } | select -f 1
  (Patron $item ([System.Windows.Automation.InvokePattern])).Invoke(); Start-Sleep -m 600 }
(Patron (Buscar $win $A::NameProperty "Archivo" "MenuItem") ([System.Windows.Automation.ExpandCollapsePattern])).Expand(); Start-Sleep -m 700
(Patron (Buscar $A::RootElement $A::NameProperty "Guardar" "MenuItem") ([System.Windows.Automation.InvokePattern])).Invoke()
Start-Sleep 2
$despues = (Get-FileHash $Archivo).Hash
"$Archivo -> reescrito por Paint: " + ($antes -ne $despues) + "  | titulo: " + $A::FromHandle($p.MainWindowHandle).Current.Name
