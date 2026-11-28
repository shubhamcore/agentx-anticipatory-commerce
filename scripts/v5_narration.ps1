# Optional Windows demo narration. Run v5_media.py build first.
param([string]$folder = (Join-Path $PSScriptRoot '../tmp/v5_media'))
$ErrorActionPreference = 'Stop'
$lines = Get-Content (Join-Path $folder 'narration.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Add-Type -AssemblyName System.Speech
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.Rate = 1
try {
    for ($i=0; $i -lt $lines.Count; $i++) {
        $speaker.SetOutputToWaveFile([IO.Path]::GetFullPath((Join-Path $folder "$i.wav")))
        $speaker.Speak($lines[$i])
        $speaker.SetOutputToNull()
    }
} finally { $speaker.Dispose() }
