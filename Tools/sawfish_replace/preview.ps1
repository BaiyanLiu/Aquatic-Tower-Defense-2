# Renders each preview model in ATDGallery by standing it in for the Sawfish for one run (the Sawfish's file is restored after).
# powershell -File Tools\sawfish_replace\preview.ps1 [-Yaw 150] [-List 7] [-Names SawfishPreviewSurgeon,...] [-Extra "-ATDGalleryOrtho=1300"]
param([int]$Yaw = 150, [string]$List = "7", [string[]]$Names = @("SawfishPreviewSurgeon", "SawfishPreviewThresher", "SawfishPreviewBarracuda"), [string]$Extra = "", [string]$Res = "2400x1200")
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$models = "$root\Content\ATDModels"; $keep = "$root\Saved\SawfishPreviews\Sawfish.atdm.live"
Copy-Item "$models\Sawfish.atdm" $keep -Force
try {
	foreach ($n in $Names) {
		Copy-Item "$root\Saved\SawfishPreviews\$n.atdm" "$models\Sawfish.atdm" -Force
		Remove-Item "$root\Saved\Gallery\Page*.png" -ErrorAction SilentlyContinue
		$proc = Start-Process "C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$root\AquaticTowerDefense.uproject`" -game -RenderOffscreen -windowed -nosound -ExecCmds=`"r.setres ${Res}w, ATDGallery 4 0 999`" -ATDGalleryList=$List -ATDGalleryYaw=$Yaw -ATDGalleryQuit $Extra" -PassThru
		$proc.WaitForExit(300000) | Out-Null
		Get-ChildItem "$root\Saved\Gallery\Page*.png" | ForEach-Object { Copy-Item $_.FullName "$root\Saved\SawfishPreviews\$n-y$Yaw-$($_.BaseName).png" -Force }
	}
} finally {
	Copy-Item $keep "$models\Sawfish.atdm" -Force
}
