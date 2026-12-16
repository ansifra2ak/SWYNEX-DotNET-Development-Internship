$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) {
    throw 'Install the .NET 10 SDK, then run this command again.'
}
& dotnet run --project OrderService.csproj
if ($LASTEXITCODE -ne 0) { throw "C# execution failed (exit $LASTEXITCODE). Review Evidence/." }
Write-Host 'Finished. Review Output/ and Evidence/.'
