Before the workshop · Bitcoin Core and Ollama

Build Your First AI Agent Harness · Guindy, Chennai · 19 December 2026, 4–6 PM IST

Prepare one laptop per pair. You’re ready when your Bitcoin node reports regtest and has mined a block, and your local Qwen model answers a prompt. Regtest creates a private chain immediately. The model download is about 2.5 GB, so do it before the meetup.

1. Install Bitcoin Core’s command-line tools

Open the official Bitcoin Core download page. Choose the archive for your operating system and CPU. The same page has instructions for verifying your download.

macOS or Linux. Download the tar.gz archive. For an M1 or newer Apple Silicon Mac, choose macOS arm64. For an Intel Mac, choose macOS x86_64. On Linux, match the archive to your CPU. Extract it, open Terminal inside the extracted folder that contains bin, and run the commands below.

Windows. Download the Windows ZIP, extract it to a permanent folder, and locate bitcoind.exe and bitcoin-cli.exe. Add their containing folder to your user Path under Edit environment variables for your account → Path → Edit → New. Open a fresh PowerShell window.

macOS / Linux

mkdir -p "$HOME/.local/bin"
cp bin/bitcoind bin/bitcoin-cli "$HOME/.local/bin/"
export PATH="$HOME/.local/bin:$PATH"

Run the same export PATH line in each new terminal, or add it once to your shell profile. On all platforms, check that bitcoin-cli -version prints a version.

2. Start and check your private Bitcoin node

In Terminal A, run the following on any platform. Start in your home folder and use a new directory for this workshop.

cd ~
mkdir harness-regtest
cd harness-regtest
bitcoind -regtest -datadir=. -listen=0

Leave Terminal A open. The flags select the test chain, keep its data inside the workshop folder, and disable incoming peer connections. Bitcoin Core handles local RPC authentication with a cookie.

In Terminal B, enter the same folder and check the chain before creating the wallet.

cd ~/harness-regtest
bitcoin-cli -regtest -datadir=. -rpcwait getblockchaininfo

Look for "chain": "regtest". Then create the practice wallet once and mine one block.

bitcoin-cli -regtest -datadir=. createwallet meetup
bitcoin-cli -regtest -datadir=. -rpcwallet=meetup -generate 1
bitcoin-cli -regtest -datadir=. getblockcount
bitcoin-cli -regtest -datadir=. getbestblockhash

Success: On a fresh chain, the count is 1 and the last command prints a 64-character block hash. To rehearse the workshop’s second lookup, run bitcoin-cli -regtest -datadir=. getblockheader HASH, replacing HASH with that value. Find height and nTx in the result.

To stop the node, run bitcoin-cli -regtest -datadir=. stop from Terminal B. To resume later, enter the same folder and rerun the bitcoind command in Terminal A. If the existing wallet needs loading, run bitcoin-cli -regtest -datadir=. loadwallet meetup.

3. Install Ollama and load the workshop model

macOS. On macOS 14 or newer, download the app, drag it into Applications, and launch it. Accept the prompt to install the command-line tool. Ollama for macOS

Windows. Download and run the Windows installer, launch Ollama, then open a fresh PowerShell window. Ollama for Windows

Linux. Follow the official installer instructions. If the service is not already running, start ollama serve and leave that terminal open. Ollama for Linux

In a fresh terminal on any platform, run:

ollama --version
ollama pull qwen3:4b
ollama list
ollama run qwen3:4b "Reply with the word ready."

Success: The list includes qwen3:4b and the model replies. Open http://127.0.0.1:11434/api/tags in your browser and check that the same model appears. This checks the local API that the Python harness will use. Workshop model

Two settings for the workshop: Use qwen3:4b as the model name and http://127.0.0.1:11434 as the Ollama server. Keep the default local binding. If the API check fails, open the Ollama app or start its Linux service and retry.