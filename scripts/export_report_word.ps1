# Run on Windows with Microsoft Word installed; opens only this report, hidden.
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$docx=Join-Path $root 'report\ENSO_RF_Research_Report.docx'
$pdf=Join-Path $root 'report\ENSO_RF_Research_Report.pdf'
$word=New-Object -ComObject Word.Application
$word.Visible=$false
$word.DisplayAlerts=0
$document=$null
try {
 $document=$word.Documents.Open($docx,$false,$true)
 $document.Repaginate()
 Write-Output ('PAGES '+$document.ComputeStatistics(2))
 $document.ExportAsFixedFormat($pdf,17)
}
finally {
 if ($null -ne $document) {$document.Close(0)}
 $word.Quit()
 [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
