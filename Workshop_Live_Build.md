# Build the Bitcoin harness live

The workshop goal is to answer a question about a real block on a local regtest node. For the final question, the model needs two pieces of data. Bitcoin Core first tells it which block is at the chain tip, then returns the header for that exact hash.

Python runs the whole exchange. It gives Ollama descriptions of the tools, receives requests for those tools, runs the matching Bitcoin Core commands, and sends the results back to Ollama.

```text
Question → Python → Ollama
                    ↓ requests a tool
         Python → bitcoin-cli → Bitcoin Core
                    ↓ Python sends back the tool result
                    Ollama → final answer
```

## Before the live build

Follow the [local macOS setup](Workshop_Local_macOS.md) through the model reply check. Leave the regtest node and Ollama running. Create an empty file named `harness_live.py` in the repo root and build it in the order below. The links jump to the code in [harness.py](harness.py) so you can refer to the finished reference during the workshop.

The commands below use the macOS workshop paths. Run them in a separate terminal from the repo root.

```sh
export PATH="$PWD/workshop/bitcoin-32.1/bin:$PATH"
export WORKSHOP_DATADIR="$PWD/workshop/regtest-data"
```

## 1. Read the chain from Python

Add the [module docstring and imports](harness.py#L1-L10), then write [`bitcoin_cli()` and `get_chain_tip()`](harness.py#L54-L80).

- `bitcoin_cli()` starts `bitcoin-cli` with an argument list. Bitcoin Core's CLI authenticates using the cookie in the regtest data directory. Python parses the JSON printed by the command.
- `get_chain_tip()` calls `getblockchaininfo`, checks that the chain is `regtest`, and returns just the chain name, height in `blocks`, and `bestblockhash`.

```sh
python3 -c 'import os, harness_live; print(harness_live.get_chain_tip(os.environ["WORKSHOP_DATADIR"]))'
```

Expect `regtest`, height `1` on the workshop chain, and its best block hash.

## 2. Give the model two tools

Add [`TOOLS`](harness.py#L24-L51) above the functions. Append [`run_tool()`](harness.py#L83-L92). The schemas tell Ollama which tools exist and what arguments they take. `run_tool()` is where Python decides whether the request is valid and which fixed RPC method to run.

| Tool Ollama requests | Argument | RPC Python runs | Fields sent back |
| --- | --- | --- | --- |
| `get_chain_tip` | An empty object | `getblockchaininfo` | `chain`, `blocks`, `bestblockhash` |
| `get_block_header` | `block_hash`, a 64-character hexadecimal string | `getblockheader` | `hash`, `height`, `nTx` |

Call both tools from Python before involving the model.

```sh
python3 - <<'PY'
import os
from harness_live import run_tool

data = os.environ["WORKSHOP_DATADIR"]
tip = run_tool(data, "get_chain_tip", {})
print(tip)
print(run_tool(data, "get_block_header", {"block_hash": tip["bestblockhash"]}))
print(run_tool(data, "get_block_header", {"block_hash": "invalid"}))
PY
```

The header should match the tip hash and show `height: 1` and `nTx: 1`. The invalid hash should produce an error before any RPC runs for that request.

## 3. See what Ollama returns

Add [the constants and system prompt](harness.py#L13-L22) above `TOOLS`, then append [`chat()`](harness.py#L95-L117). This function sends the model name, conversation history, and tool schemas as JSON to the local `/api/chat` endpoint. It returns the assistant message. [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)

```sh
python3 - <<'PY'
import json
from harness_live import SYSTEM_PROMPT, chat

message = chat("qwen3:4b", [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": "Use get_chain_tip to look up the current block height."},
])
print(json.dumps(message.get("tool_calls", []), indent=2))
PY
```

Look for a tool call whose function name is `get_chain_tip` and whose arguments are `{}`. So far, Python has received the request. The next checkpoint executes it.

## 4. Connect Ollama's tool request to Bitcoin Core

Append [`ask()`](harness.py#L120-L151). Walk through one pass before explaining the loop.

1. Start the history with the system prompt and the user's question. Call `chat()`.
2. If the assistant requests tools, append its message to the history and pass each tool request to `run_tool()`.
3. Append each result as a message with `role: "tool"`, the `tool_name`, and a JSON string in `content`. Call `chat()` again with that history.
4. When the assistant returns text with no tool calls, return the answer. The loop allows four rounds of tool calls before stopping.

The reason to keep the history is visible in the two-lookup demo. The model needs the first tool response's `bestblockhash` to supply the next call's `block_hash` argument. Python executes and logs both calls. The model chooses the second call after it sees the first result.

## 5. Add the command line and run the demo

Append [`main()` and the entry point](harness.py#L154-L180). `--check-node` calls the chain-tip function directly. A question starts the model loop. `--trace` shows the actual tool calls and results.

```sh
python3 harness_live.py --datadir "$WORKSHOP_DATADIR" --check-node

python3 harness_live.py --datadir "$WORKSHOP_DATADIR" --trace \
  "Look up the latest block. What are its height, hash, and transaction count?"
```

Ask participants to spot the handoff in the trace. `bestblockhash` in the first tool result should match `block_hash` in the second call. The answer should report the same hash, height **1**, and **one transaction** on a fresh workshop chain with one mined block.
