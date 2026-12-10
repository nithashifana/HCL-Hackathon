$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m src.prepare_history
if ($LASTEXITCODE -ne 0) { throw 'Preparation failed' }
python -m src.build_index
if ($LASTEXITCODE -ne 0) { throw 'Indexing failed' }
python -m src.verify_index
if ($LASTEXITCODE -ne 0) { throw 'Verification failed' }
