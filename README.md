# bitcoinharness

A workshop reference harness that lets a local model query a Bitcoin Core regtest node. The Python script uses the standard library, `bitcoin-cli`, and Ollama's local API.

## Run the reference harness

1. Follow the setup below to start Bitcoin Core, mine a block, and load `qwen3:4b` in Ollama. Leave both services running.
2. From this repo, verify that Python can reach your node. On Windows, use `py` in place of `python3`.

   ```sh
   python3 harness.py --check-node
   ```

   Expect a JSON object with `chain` set to `regtest`, the tip height in `blocks`, and the hash in `bestblockhash`. Use `--datadir "/path/to/your/regtest-data"` if you used a different folder from `~/harness-regtest`.

3. Ask the local model a question and watch the tool call.

   ```sh
   python3 harness.py --trace "What is the current block height on my regtest node?"
   ```

4. Try a question that needs two lookups.

   ```sh
   python3 harness.py --trace "Look up the latest block on my regtest node. What are its hash, height, and transaction count?"
   ```

   Look for `get_chain_tip` followed by `get_block_header` with the returned hash. On a fresh chain with one practice block, expect height `1` and one transaction. The first request may take longer while Ollama loads the model.

## Build it in the workshop

Use the [live-build guide](Workshop_Live_Build.md) to assemble the harness from an empty file and run each checkpoint. The finished reference is [harness.py](harness.py).

1. **Connect to the node.** Build `bitcoin_cli()` and `get_chain_tip()`, then run `--check-node` and compare the result with `bitcoin-cli getblockchaininfo` using the setup flags below. Bitcoin Core's CLI handles cookie authentication.
2. **Describe and implement the tools.** `TOOLS` tells the model what it can request. `run_tool()` validates the tool name and arguments and executes one of the two read-only lookups.
3. **Connect to the model.** `chat()` posts the question and the tool definitions to Ollama's local `/api/chat` endpoint. [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)
4. **Complete the tool loop.** `ask()` adds the assistant's tool request and the Bitcoin Core result to the message history, then sends it back to Ollama. Repeat until the model answers or reaches the tool-round limit.
5. **Verify against the node.** Run the two-lookup question with `--trace`. Compare the hash, height, and transaction count with the manual commands below.

If the node check fails, confirm that `bitcoin-cli` is on your PATH and that the running node uses the same data directory. If the model request fails, check that Ollama is running and `ollama list` includes `qwen3:4b`.

## Before the workshop · Bitcoin Core and Ollama

**Build Your First AI Agent Harness** · Guindy, Chennai · 19 December 2026, 4–6 PM IST

Prepare one laptop per pair. Regtest creates a private Bitcoin chain immediately. The model download is about **2.5 GB**, so download it before the meetup.

You’re ready when you can check both boxes:

- [ ] Your Bitcoin node reports `regtest` and has mined a block.
- [ ] Your local Qwen model answers a prompt.

### 1. Install Bitcoin Core’s command-line tools

Choose the archive for your operating system and CPU from the [official Bitcoin Core download page](https://bitcoincore.org/en/download/). The same page has instructions for verifying your download.

#### macOS or Linux

Download the `.tar.gz` archive. On an M1 or newer Apple Silicon Mac, choose **macOS arm64**. On an Intel Mac, choose **macOS x86_64**. On Linux, match the archive to your CPU.

Extract the archive and open Terminal in the extracted folder that contains `bin`. Run:

```sh
mkdir -p "$HOME/.local/bin"
cp bin/bitcoind bin/bitcoin-cli "$HOME/.local/bin/"
export PATH="$HOME/.local/bin:$PATH"
```

Run the same `export PATH` line in each new terminal, or add it once to your shell profile.

#### Windows

Download the Windows ZIP, extract it to a permanent folder, and locate `bitcoind.exe` and `bitcoin-cli.exe`. Add their containing folder to your user `Path` under **Edit environment variables for your account → Path → Edit → New**. Open a fresh PowerShell window.

#### Check the installation on any platform

```sh
bitcoin-cli -version
```

The command should print a version.

### 2. Start and check your private Bitcoin node

#### Terminal A — start the node

On any platform, start in your home folder and use a new directory for this workshop:

```sh
cd ~
mkdir harness-regtest
cd harness-regtest
bitcoind -regtest -datadir=. -listen=0
```

**Leave Terminal A open.** The flags select the test chain, keep its data inside the workshop folder, and disable incoming peer connections. Bitcoin Core handles local RPC authentication with a cookie.

#### Terminal B — check the chain and mine a block

Enter the same folder and check the chain:

```sh
cd ~/harness-regtest
bitcoin-cli -regtest -datadir=. -rpcwait getblockchaininfo
```

Look for `"chain": "regtest"` before continuing. Create the practice wallet once, mine one block, then read the block count and hash:

```sh
bitcoin-cli -regtest -datadir=. createwallet meetup
bitcoin-cli -regtest -datadir=. -rpcwallet=meetup -generate 1
bitcoin-cli -regtest -datadir=. getblockcount
bitcoin-cli -regtest -datadir=. getbestblockhash
```

**Expected result:** On a fresh chain, the count is `1` and the last command prints a 64-character block hash.

To rehearse the workshop’s second lookup, replace `HASH` with that block hash and find `height` and `nTx` in the result:

```sh
bitcoin-cli -regtest -datadir=. getblockheader HASH
```

#### Stop and resume the node

To stop the node, run this in Terminal B:

```sh
bitcoin-cli -regtest -datadir=. stop
```

To resume later, enter the same folder and rerun the `bitcoind` command in Terminal A. If the existing wallet needs loading, run this in Terminal B from the workshop folder:

```sh
bitcoin-cli -regtest -datadir=. loadwallet meetup
```

### 3. Install Ollama and load the workshop model

- **macOS:** On macOS 14 or newer, download [Ollama for macOS](https://ollama.com/download/mac), drag the app into Applications, and launch it. Accept the prompt to install the command-line tool.
- **Windows:** Download and run the [Ollama for Windows installer](https://ollama.com/download/windows), launch Ollama, then open a fresh PowerShell window.
- **Linux:** Follow the [Ollama for Linux installation instructions](https://ollama.com/download/linux). If the service is not already running, start `ollama serve` and leave that terminal open.

In a fresh terminal on any platform, run:

```sh
ollama --version
ollama pull qwen3:4b
ollama list
ollama run qwen3:4b "Reply with the word ready."
```

**Expected result:** The list includes `qwen3:4b` and the model replies.

Open the [local Ollama model list](http://127.0.0.1:11434/api/tags) in your browser and check that the same model appears. This checks the local API that the Python harness will use. If the check fails, open the Ollama app or start its Linux service and retry.

#### Workshop settings

| Setting | Value |
| --- | --- |
| [Workshop model](https://ollama.com/library/qwen3:4b) | `qwen3:4b` |
| Ollama server | `http://127.0.0.1:11434` |

Keep the default local binding.
