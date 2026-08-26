$ErrorActionPreference = "Stop"

$ProjectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$ThirdParty = Join-Path $ProjectRoot "third_party"
$Destination = Join-Path $ThirdParty "Real-ESRGAN"
$Repository = "https://github.com/xinntao/Real-ESRGAN.git"
$Commit = "a4abfb2979a7bbff3f69f58f58ae324608821e27"

New-Item -ItemType Directory -Path $ThirdParty -Force | Out-Null

if (Test-Path (Join-Path $Destination ".git")) {
    git -C $Destination fetch --depth 1 origin $Commit
} else {
    git clone --filter=blob:none --no-checkout $Repository $Destination
    git -C $Destination fetch --depth 1 origin $Commit
}

git -C $Destination checkout --detach $Commit
Write-Host "Real-ESRGAN pinned at $Commit"
