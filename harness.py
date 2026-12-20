"""Ask a local Ollama model to look up data on a Bitcoin Core regtest node."""

import argparse  # To define and read command-line arguments
import json
import re  # To check the format of block hashes
import subprocess # To enable python run bitcoin CLI
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


OLLAMA_CHAT = "http://127.0.0.1:11434/api/chat"
MAX_TOOL_ROUNDS = 4
SYSTEM_PROMPT = (
    "You answer questions about the user's local Bitcoin Core regtest chain. "
    "Use the tools for live chain data and base your answer on their results. "
    "For details about the latest block, call get_chain_tip first, then pass its "
    "bestblockhash to get_block_header. Copy hashes exactly. "
    "If a lookup fails, explain the error without guessing. "
    "You can only read chain data."
) # A prompt to guide the model's behaviour. Every request includes this.

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_chain_tip",
            "description": "Get the local chain's network, current height, and best block hash.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_block_header",
            "description": "Look up a block by hash. Returns its height and transaction count.",
            "parameters": {
                "type": "object",
                "properties": {
                    "block_hash": {
                        "type": "string",
                        "description": "The exact 64-character hexadecimal block hash.",
                    },
                },
                "required": ["block_hash"],
                "additionalProperties": False,
            },
        },
    },
]


def bitcoin_cli(datadir, rpc_method, *params):
    """Call the workshop node using Bitcoin Core's built-in cookie authentication."""
    command = [
        "bitcoin-cli",
        "-regtest",
        f"-datadir={datadir}",
        "-rpcconnect=127.0.0.1",
        "-rpcclienttimeout=10",
        rpc_method,
        *params,
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=15)
    except FileNotFoundError as exc:
        raise RuntimeError("bitcoin-cli is missing from PATH. See the Bitcoin Core setup guide.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("bitcoin-cli timed out. Check that the workshop node is running.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(exc.stderr.strip() or "bitcoin-cli returned an error.") from exc
    return json.loads(result.stdout)


def get_chain_tip(datadir):
    info = bitcoin_cli(datadir, "getblockchaininfo")
    if info["chain"] != "regtest":
        raise RuntimeError(f"Expected a regtest node, received {info['chain']!r}.")
    return {key: info[key] for key in ("chain", "blocks", "bestblockhash")}


def run_tool(datadir, name, arguments):
    # The model can choose only these two lookups. RPC names are fixed in Python.
    if name == "get_chain_tip" and arguments == {}:
        return get_chain_tip(datadir)
    if name == "get_block_header" and isinstance(arguments, dict) and arguments.keys() == {"block_hash"}:
        block_hash = arguments["block_hash"]
        if isinstance(block_hash, str) and re.fullmatch(r"[0-9a-fA-F]{64}", block_hash):
            header = bitcoin_cli(datadir, "getblockheader", block_hash)
            return {key: header[key] for key in ("hash", "height", "nTx")}
    return {"error": f"Unknown tool or invalid arguments for {name}."}


def chat(model, messages):
    request = Request(                 #HTTP request object
        OLLAMA_CHAT,                   #Request URL set to the local Ollama endpoint
        data=json.dumps({              #Python dictionary that will be serialized as request body
            "model": model,
            "messages": messages,      #The conversation so far, including results of any previous tool calls is included
            "tools": TOOLS,
            "stream": False,
            "think": True,            # Request the model's thinking output
            "options": {"temperature": 0},
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    # Connect directly to the local server even when a system proxy is configured.
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(request, timeout=120) as response:
            return json.load(response)["message"]
    except HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        raise RuntimeError(f"Ollama returned HTTP {exc.code} for {model}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Ollama request failed. Check that Ollama is running: {exc}") from exc


def ask(question, datadir, model, trace):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for round_number in range(MAX_TOOL_ROUNDS + 1):
        message = chat(model, messages)
        calls = message.get("tool_calls") or []
        if not calls:
            # Qwen can include its draft and a closing think tag in the answer field.
            content = message.get("content", "")
            answer = content.rpartition("</think>")[2].strip()
            if answer:
                return answer
            raise RuntimeError("Ollama returned an empty answer.")
        if round_number == MAX_TOOL_ROUNDS:
            break

        messages.append(message)
        for call in calls:
            name = call["function"]["name"]
            arguments = call["function"]["arguments"]
            try:
                result = run_tool(datadir, name, arguments)
            except RuntimeError as exc:
                result = {"error": str(exc)}
            content = json.dumps(result)
            if trace:
                print(f"{name}({json.dumps(arguments)}) -> {content}", file=sys.stderr)
            messages.append({"role": "tool", "tool_name": name, "content": content})

    raise RuntimeError(f"The model reached the limit of {MAX_TOOL_ROUNDS} tool rounds.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", help="Natural-language question to send to Ollama")
    parser.add_argument("--datadir", type=Path, default=Path.home() / "harness-regtest",
                        help="Bitcoin Core data directory (default: ~/harness-regtest)")
    parser.add_argument("--model", default="qwen3:4b", help="Local Ollama model (default: qwen3:4b)")
    parser.add_argument("--trace", action="store_true", help="Show tool calls and results on stderr")
    parser.add_argument("--check-node", action="store_true", help="Print regtest chain data directly")
    args = parser.parse_args()
    if args.check_node == bool(args.question):
        parser.error("provide either a question or --check-node")

    datadir = args.datadir.expanduser().resolve()
    try:
        tip = get_chain_tip(datadir)
        if args.check_node:
            print(json.dumps(tip, indent=2))
        else:
            print(ask(args.question, datadir, args.model, args.trace))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
