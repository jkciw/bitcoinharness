# Run the Bitcoin harness locally on Apple Silicon

This guide runs Bitcoin Core 32.1 and Ollama from the workshop repo on an Apple Silicon Mac. It uses an isolated Bitcoin Core regtest chain and the local `qwen3:4b` model. The harness requires Python 3 and uses the standard library.

Open each terminal below in the root of the `bitcoinharness` repo, where `harness.py` lives.

## 1. Download and extract the tools

- Download **`bitcoin-32.1-arm64-apple-darwin.tar.gz`** and **`SHA256SUMS`** from the Bitcoin Core 32.1 release directory. The macOS `.tar.gz` contains `bitcoind` and `bitcoin-cli`. The `.zip` contains the Bitcoin-Qt desktop app. [Bitcoin Core 32.1 downloads](https://bitcoincore.org/bin/bitcoin-core-32.1/)
- Download **`ollama-darwin.tgz`** from the Ollama release assets. [Ollama releases](https://github.com/ollama/ollama/releases/latest)

These commands assume the downloads are in `~/Downloads`. Adjust `download_dir` if you saved them elsewhere.

```sh
download_dir="$HOME/Downloads"
core_archive="bitcoin-32.1-arm64-apple-darwin.tar.gz"

(
  cd "$download_dir" &&
    grep -F " $core_archive" SHA256SUMS | shasum -a 256 -c
)
```

Once the Bitcoin Core checksum prints `OK`, extract both archives.

```sh
mkdir -p workshop/regtest-data workshop/ollama .workshop/ollama-home
tar -xvzf "$download_dir/$core_archive" -C workshop
tar -xzf "$download_dir/ollama-darwin.tgz" -C workshop/ollama

./workshop/bitcoin-32.1/bin/bitcoin-cli -version
```

The last command should report v32.1. The explicit path selects the workshop binary if another Bitcoin Core version is already on your `PATH`.

## 2. Terminal A · Start Bitcoin Core

```sh
./workshop/bitcoin-32.1/bin/bitcoind \
  -regtest -datadir="$PWD/workshop/regtest-data" -listen=0
```

Leave this terminal open. The node uses its own data directory and Bitcoin Core's local RPC cookie authentication.

## 3. Terminal B · Start Ollama

```sh
HOME="$PWD/.workshop/ollama-home" \
OLLAMA_MODELS="$PWD/.workshop/models" \
OLLAMA_HOST=127.0.0.1:11434 \
  ./workshop/ollama/ollama serve
```

Leave this terminal open. The model files are stored in `.workshop/models`. [Ollama model storage](https://docs.ollama.com/faq#where-are-models-stored)

## 4. Terminal C · Verify the chain and mine a practice block

```sh
cli="$PWD/workshop/bitcoin-32.1/bin/bitcoin-cli"
data="$PWD/workshop/regtest-data"

"$cli" -regtest -datadir="$data" -rpcwait getblockchaininfo
```

Check that `chain` is `regtest`. On a fresh workshop chain, create the wallet and mine one block. If you already mined the practice block, skip straight to `getblockcount`.

```sh
"$cli" -regtest -datadir="$data" createwallet meetup
"$cli" -regtest -datadir="$data" -rpcwallet=meetup -generate 1
"$cli" -regtest -datadir="$data" getblockcount
```

The count should be `1` after mining the first block.

## 5. Terminal C · Download and test the model

With Ollama still running in Terminal B, pull the model. The first pull downloads about 2.5 GB. [Qwen3 4B model](https://ollama.com/library/qwen3:4b)

```sh
OLLAMA_HOST=127.0.0.1:11434 ./workshop/ollama/ollama pull qwen3:4b
```

Once the pull completes, send a prompt with a separate `run` command. If you already downloaded the model for this Ollama server, start here.

```sh
OLLAMA_HOST=127.0.0.1:11434 \
  ./workshop/ollama/ollama run qwen3:4b "Reply with the single word ready."
```

Once the model replies, Ollama is ready for the harness.

## 6. Terminal C · Verify the harness

First check that Python can read the chain.

```sh
PATH="$PWD/workshop/bitcoin-32.1/bin:$PATH" \
  python3 harness.py --datadir "$PWD/workshop/regtest-data" --check-node
```

Expect `chain` to be `regtest`, `blocks` to be `1`, and `bestblockhash` to be a 64-character hash. Then ask the local model for details about the latest block.

```sh
PATH="$PWD/workshop/bitcoin-32.1/bin:$PATH" \
  python3 harness.py --datadir "$PWD/workshop/regtest-data" --trace \
  "Look up the latest block. What are its height, hash, and transaction count?"
```

The trace should show `get_chain_tip` followed by `get_block_header` with the returned hash. The practice block has height `1` and one transaction. The `PATH=...` prefix selects the workshop copy of `bitcoin-cli` for each Python invocation.

## Stop and resume

Press **Ctrl+C** in Terminals A and B to stop the workshop services. To resume, start both services again and rerun the harness. The chain and model files persist between runs.

If a service reports that its address is already in use, check for an existing regtest node on port `18443` or an Ollama server on port `11434`.

When uploading this guide, exclude the extracted binaries, model files, and local chain data in `workshop/` and `.workshop/`.
