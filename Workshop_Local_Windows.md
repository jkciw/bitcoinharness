# Run Bitcoin Core locally on Windows

This guide runs Bitcoin Core 32.1 on a private regtest chain from the workshop repo. It uses PowerShell on 64-bit Windows with an Intel or AMD processor. Open each PowerShell window in the root of the `bitcoinharness` repo.

## 1. Download and verify Bitcoin Core

Download **`bitcoin-32.1-win64.zip`** and **`SHA256SUMS`**. The ZIP contains the command-line tools and can be extracted directly into the repo. [Bitcoin Core 32.1 downloads](https://bitcoincore.org/bin/bitcoin-core-32.1/)

The commands below assume the files are in `Downloads`. Change `$downloads` if you saved them elsewhere.

```powershell
$downloads = Join-Path $HOME 'Downloads'
$archive = 'bitcoin-32.1-win64.zip'
$archivePath = Join-Path $downloads $archive
$sumsPath = Join-Path $downloads 'SHA256SUMS'

$pattern = '^[0-9a-fA-F]{64}\s+\*?' + [regex]::Escape($archive) + '$'
$entry = Select-String -LiteralPath $sumsPath -Pattern $pattern | Select-Object -First 1
if (-not $entry) { throw "No checksum found for $archive." }

$expected = ($entry.Line -split '\s+')[0]
$actual = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "SHA-256 mismatch for $archive." }
Write-Output 'SHA-256 matches.'
```

After the checksum matches, extract the ZIP from the same PowerShell window.

```powershell
New-Item -ItemType Directory -Force -Path '.\workshop\regtest-data' | Out-Null
Expand-Archive -LiteralPath $archivePath -DestinationPath '.\workshop'

& '.\workshop\bitcoin-32.1\bin\bitcoin-cli.exe' -version
```

Expect Bitcoin Core v32.1. The explicit path selects the workshop binary even if another version is on your `Path`.

## 2. PowerShell A · Start Bitcoin Core

```powershell
$data = Join-Path (Get-Location).Path 'workshop\regtest-data'
& '.\workshop\bitcoin-32.1\bin\bitcoind.exe' -regtest "-datadir=$data" -listen=0
```

Leave this window open. Bitcoin Core uses the workshop data directory and handles local RPC authentication with a cookie.

## 3. PowerShell B · Verify the chain and mine a practice block

```powershell
$data = Join-Path (Get-Location).Path 'workshop\regtest-data'
$cli = '.\workshop\bitcoin-32.1\bin\bitcoin-cli.exe'

& $cli -regtest "-datadir=$data" -rpcwait -rpcwaittimeout=30 getblockchaininfo
```

Look for `"chain": "regtest"`. On a fresh chain, create the wallet and mine one block.

```powershell
& $cli -regtest "-datadir=$data" createwallet meetup
& $cli -regtest "-datadir=$data" -rpcwallet=meetup -generate 1
```

To verify the result, read the height and use the best block hash to look up its header.

```powershell
& $cli -regtest "-datadir=$data" getblockcount
$hash = & $cli -regtest "-datadir=$data" getbestblockhash
& $cli -regtest "-datadir=$data" getblockheader $hash
```

On a fresh chain with one block mined, expect a block count of `1` and a header with `"height": 1` and `"nTx": 1`.

## Stop and resume

Run this from PowerShell B to stop the workshop node.

```powershell
& $cli -regtest "-datadir=$data" stop
```

To resume, rerun the start command in PowerShell A with the same data directory. The block and wallet persist. If the node reports that its RPC address is already in use, check whether another regtest node is running on port `18443`.

When uploading this guide, exclude the extracted binaries and local chain data in `workshop/`.
