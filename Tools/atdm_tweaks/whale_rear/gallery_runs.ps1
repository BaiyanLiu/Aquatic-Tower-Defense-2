# Renders the three whales in ATDGallery for each named setup and copies the pages to the output folder.
# powershell -File gallery_runs.ps1 -Out <dir> [-Prefix After]
param([string]$Out, [string]$Prefix = "After", [string]$Only = "")
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$exe = "C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
$names = @("Humpback", "Sonar", "Chorus")
# name, extra args
$runs = @(
	@("Side-Rest", "-ATDGalleryOrtho=185 -ATDGalleryYaw=125"),
	@("Side-TailUp", "-ATDGalleryOrtho=185 -ATDGalleryYaw=125 -ATDGalleryTail=12.6"),
	@("Side-TailDown", "-ATDGalleryOrtho=185 -ATDGalleryYaw=125 -ATDGalleryTail=-21.2"),
	@("Rear-Rest", "-ATDGalleryOrtho=185 -ATDGalleryYaw=35"),
	@("Rear-TailUp", "-ATDGalleryOrtho=185 -ATDGalleryYaw=35 -ATDGalleryTail=12.6"),
	@("Rear-TailDown", "-ATDGalleryOrtho=185 -ATDGalleryYaw=35 -ATDGalleryTail=-21.2"),
	@("Game-Rest", "-ATDGalleryOrtho=1300"),
	@("Game-TailDown", "-ATDGalleryOrtho=1300 -ATDGalleryTail=-21.2")
)
New-Item -ItemType Directory -Force $Out | Out-Null
foreach ($r in $runs) {
	if ($Only -and $r[0] -ne $Only) { continue }
	Remove-Item "$root\Saved\Gallery\Page*.png" -ErrorAction SilentlyContinue
	$args = "`"$root\AquaticTowerDefense.uproject`" -game -RenderOffscreen -windowed -nosound -ExecCmds=`"r.setres 1596x1540w, ATDGallery 1 0 999`" -ATDGalleryList=8+49+50 -ATDGalleryQuit $($r[1])"
	$proc = Start-Process $exe -ArgumentList $args -PassThru -WindowStyle Hidden
	$proc.PriorityClass = 'BelowNormal'
	if (-not $proc.WaitForExit(300000)) { $proc.Kill(); Write-Output "timeout $($r[0])" }
	for ($i = 0; $i -lt 3; $i++) {
		$src = "$root\Saved\Gallery\Page{0:D2}.png" -f $i
		if (Test-Path $src) { Copy-Item $src "$Out\$Prefix-$($r[0])-$($names[$i]).png" -Force }
		else { Write-Output "missing $src for $($r[0])" }
	}
	Write-Output "done $($r[0])"
}
Get-Process CrashReportClientEditor -ErrorAction SilentlyContinue | ForEach-Object { Write-Output "crash reporter running: $($_.Id)" }
