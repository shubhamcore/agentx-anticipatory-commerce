# Optional Windows-only regeneration of synthesized demo narration.
param([string]$OutputDirectory = "$PSScriptRoot\..\tmp\video")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$scenes = Get-Content -LiteralPath "$PSScriptRoot\video_scenes.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.Rate = 2
try {
    for ($index = 0; $index -lt $scenes.Count; $index++) {
        $path = [IO.Path]::GetFullPath((Join-Path $OutputDirectory "scene_$index.wav"))
        $speaker.SetOutputToWaveFile($path)
        $speaker.Speak($scenes[$index].narration)
        $speaker.SetOutputToNull()
        Write-Output "Narrated scene $index"
    }
} finally { $speaker.Dispose() }
