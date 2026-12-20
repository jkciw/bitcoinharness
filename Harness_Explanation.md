# How `harness.py` works

The harness takes a question about a local Bitcoin Core regtest chain and sends it to Ollama. When the model asks for chain data, Python validates the request, runs `bitcoin-cli`, and adds the result to the conversation. Ollama then uses that data to ask for another lookup or write the answer.

## Overall structure

| Part | Job |
| --- | --- |
| `main()` | Read the command-line arguments, check the node, and choose between `--check-node` and a question. |
| `ask()` | Keep the message history and coordinate the model, tool calls, and final answer. |
| `chat()` | Send the history and tool definitions to the local Ollama API and return the latest assistant message. |
| `run_tool()` | Validate the tool name and arguments, then choose a read-only Bitcoin RPC. |
| `get_chain_tip()` and `bitcoin_cli()` | Fetch chain data, verify that the node reports `regtest`, and return Python data that the harness can use. |

```text
main()
  ├─ get_chain_tip() → bitcoin_cli() → Bitcoin Core
  ├─ --check-node → print the chain tip and exit
  └─ question → ask()
       ┌→ chat() → Ollama → assistant message
       │                    ├─ final text → print the answer
       │                    └─ tool request
       │                         ↓
       │                   run_tool() → bitcoin_cli() → Bitcoin Core
       └──── append the assistant request and tool result to history
```

### Follow the workshop question

For “Look up the latest block. What are its height, hash, and transaction count?”, the successful exchange goes through three Ollama responses:

1. **Find the tip.** Ollama asks for `get_chain_tip({})`. Python calls Bitcoin Core's `getblockchaininfo` and returns `chain`, `blocks`, and `bestblockhash`.
2. **Read that block's header.** Ollama uses `bestblockhash` from the first result as the `block_hash` argument to `get_block_header`. Python calls `getblockheader` and returns `hash`, `height`, and `nTx`.
3. **Answer the question.** Ollama sees the header result in the same conversation and writes a reply. For the workshop's first mined block, the answer is height **1**, the hash from the header, and **one transaction**.

With `--trace`, the first two steps appear as tool-call lines on standard error. The answer goes to standard output. The initial node check in `main()` also reads the tip, but it runs before the model loop and is separate from the tool call shown in the trace.

## Line-by-line walkthrough

The line numbers refer to [the workshop reference implementation](harness.py). Blank lines group related code for readability.

### Lines 1–22 · Imports and model settings

| Line | What it does |
| --- | --- |
| 1 | Defines the module docstring. The command-line parser also uses it as the description shown by `--help`. |
| 3 | Imports `argparse` to define and read command-line arguments. |
| 4 | Imports `json` to decode Bitcoin Core and Ollama responses and encode requests and tool results. |
| 5 | Imports `re` to check the format of block hashes. |
| 6 | Imports `subprocess` so Python can run the external `bitcoin-cli` program. |
| 7 | Imports `sys` for standard error and the program's exit status. |
| 8 | Imports `Path` to work with the Bitcoin Core data directory. |
| 9 | Imports the exception classes used to handle HTTP responses with errors and failures reaching Ollama. |
| 10 | Imports the objects for building an HTTP request and opening a direct connection to Ollama. |
| 13 | Sets Ollama's chat endpoint to port 11434 on the loopback interface. |
| 14 | Sets the limit to four rounds of tool calls. One round can contain several calls from a single assistant response. |
| 15 | Starts the system prompt. Python joins the adjacent string literals in the parentheses into one string. |
| 16 | Tells the model its role and identifies the local regtest chain. |
| 17 | Tells the model to fetch current chain data through the tools and answer from their results. |
| 18 | Tells the model to start a latest-block lookup with `get_chain_tip`. |
| 19 | Tells the model to pass the resulting `bestblockhash` to `get_block_header` and preserve the hash exactly. |
| 20 | Tells the model to explain a failed lookup without guessing. |
| 21 | Describes the tools as read-only. The dispatch rules in `run_tool()` enforce the available operations. |
| 22 | Closes the parenthesized prompt expression. |

### Lines 24–51 · Tool definitions sent to Ollama

These dictionaries become JSON descriptions that Ollama sees with each chat request. They describe the names, purpose, and argument shape of the tools. The Python code in `run_tool()` performs the actual validation and execution.

| Line | What it does |
| --- | --- |
| 24 | Starts the list of tools offered to the model. |
| 25 | Opens the first tool definition. |
| 26 | Marks the first tool as a function. |
| 27 | Opens the dictionary that holds the first function's description and schema. |
| 28 | Sets the name Ollama must request to `get_chain_tip`. |
| 29 | Tells the model that the tool returns the network, height, and tip hash. |
| 30 | Describes an empty argument object. The empty `properties` and `additionalProperties: False` mean the tool takes no named arguments. |
| 31 | Closes the first function's description dictionary. |
| 32 | Closes the first tool definition. |
| 33 | Opens the second tool definition. |
| 34 | Marks the second tool as a function. |
| 35 | Opens the second function's description dictionary. |
| 36 | Sets the name Ollama must request to `get_block_header`. |
| 37 | Tells the model that a block-hash lookup returns the height and transaction count. |
| 38 | Opens the schema for this function's arguments. |
| 39 | Defines the arguments as a JSON object. |
| 40 | Opens the dictionary of named arguments. |
| 41 | Defines the `block_hash` argument. |
| 42 | Declares that the hash must come as a string. |
| 43 | Explains the expected 64-character hexadecimal format. |
| 44 | Closes the `block_hash` definition. |
| 45 | Closes the argument properties dictionary. |
| 46 | Makes `block_hash` a required argument. |
| 47 | Disallows extra argument names in the schema. |
| 48 | Closes the parameter schema. |
| 49 | Closes the second function's description dictionary. |
| 50 | Closes the second tool definition. |
| 51 | Closes the list of tools. |

### Lines 54–80 · Connecting to Bitcoin Core

| Line | What it does |
| --- | --- |
| 54 | Defines `bitcoin_cli()` with a data directory, an RPC method name, and any extra positional parameters collected in `params`. |
| 55 | Documents that Bitcoin Core's CLI handles authentication with the node's cookie. |
| 56 | Starts building the process argument list. |
| 57 | Names the executable. Python looks for `bitcoin-cli` using the process's executable search path. |
| 58 | Selects the regtest network settings. |
| 59 | Supplies the data directory so the CLI can find the matching regtest configuration and RPC cookie. The full flag is one argument, so spaces in the path stay together. |
| 60 | Connects the CLI to the Bitcoin Core RPC server on this machine. |
| 61 | Sets the CLI's RPC timeout to 10 seconds. |
| 62 | Adds the RPC method, such as `getblockchaininfo` or `getblockheader`. |
| 63 | Expands the extra parameters into separate command arguments. For a header lookup, this supplies the block hash. |
| 64 | Closes the process argument list. |
| 65 | Starts the block that handles failures while running the CLI. |
| 66 | Runs the argument list directly without a shell, captures output and errors as text, raises on an unsuccessful exit, and sets a 15-second subprocess timeout. |
| 67 | Catches a missing executable. |
| 68 | Explains that the user needs `bitcoin-cli` on their search path and preserves the original exception as the cause. |
| 69 | Catches the Python subprocess timeout. |
| 70 | Reports that the command timed out and points the user to the running node. |
| 71 | Catches a nonzero exit from the CLI, such as an RPC error. |
| 72 | Uses the CLI's error text if present and a generic message if it is empty. |
| 73 | Parses the CLI's standard output as JSON and returns the resulting Python value. |
| 76 | Defines `get_chain_tip()` as a specific lookup against the selected data directory. |
| 77 | Calls `getblockchaininfo` through the CLI wrapper. |
| 78 | Checks the network reported by the node itself. |
| 79 | Raises an error if the returned network is anything other than `regtest`. |
| 80 | Returns only three fields. `blocks` is the height of the fully validated chain tip, and `bestblockhash` identifies that block. |

### Lines 83–92 · Deciding which RPC to execute

| Line | What it does |
| --- | --- |
| 83 | Defines `run_tool()` with the node directory, the model-requested tool name, and arguments. |
| 84 | Documents the dispatch rule. Python supplies the actual RPC names from fixed code. |
| 85 | Accepts the tip tool only when its arguments are an empty object. |
| 86 | Runs the tip lookup and returns its three fields. |
| 87 | Checks for the header tool, requires a dictionary, and requires exactly one key named `block_hash`. |
| 88 | Extracts the hash argument. |
| 89 | Requires a string made of exactly 64 hexadecimal characters. `fullmatch()` checks the entire string. |
| 90 | Calls the fixed `getblockheader` RPC with the validated hash. |
| 91 | Returns the header fields needed for the demo. Bitcoin Core names the transaction count `nTx`. |
| 92 | Returns an error object if the tool is unknown or the supplied arguments fail validation. |

### Lines 95–117 · Sending one request to Ollama

| Line | What it does |
| --- | --- |
| 95 | Defines `chat()` for one model request using a model tag and the current message history. |
| 96 | Starts constructing the HTTP request object. |
| 97 | Sets the request URL to the local Ollama endpoint. |
| 98 | Starts the Python dictionary that will be serialized as the request body. Passing the resulting bytes as request data makes this a POST. |
| 99 | Includes the model tag, which defaults to `qwen3:4b` in `main()`. |
| 100 | Includes the conversation so far, including any previous tool results. |
| 101 | Includes the tool descriptions and input schemas. |
| 102 | Requests one complete response instead of a stream of chunks. |
| 103 | Asks Ollama to include model thinking output. The harness displays the final answer from `content`. |
| 104 | Sets temperature to zero to make sampling less variable. |
| 105 | Serializes the dictionary to JSON text and encodes it as bytes. |
| 106 | Labels the HTTP request body as JSON. |
| 107 | Finishes constructing the request. |
| 108 | Explains why the HTTP client bypasses configured proxies for the local connection. |
| 109 | Creates a request opener with an empty proxy mapping. |
| 110 | Starts the block that handles failures from the Ollama request. |
| 111 | Opens the request with a 120-second network timeout and closes the response when the block exits. |
| 112 | Parses the JSON response and returns just its `message` object, which can contain text, tool calls, or both. |
| 113 | Catches an HTTP error response from Ollama. |
| 114 | Reads the response body and decodes it to text, replacing any bytes it cannot decode. |
| 115 | Reports the HTTP status, model tag, and Ollama's error body. |
| 116 | Catches a connection error or timeout. |
| 117 | Reports the failure and suggests checking that Ollama is running. |

### Lines 120–151 · The model and tool loop

| Line | What it does |
| --- | --- |
| 120 | Defines `ask()`, which coordinates a complete question from the first model request through the final answer. |
| 121 | Starts the conversation history. |
| 122 | Sets the system message that tells the model how to use live chain data. |
| 123 | Adds the user's question as a user message. |
| 124 | Closes the initial history list. |
| 125 | Allows up to five model requests. The first four responses can trigger tool rounds. The fifth can deliver the answer after the fourth round. |
| 126 | Sends the full history and gets Ollama's latest assistant message. |
| 127 | Reads the tool calls and falls back to an empty list if the response has none. |
| 128 | Takes the final-answer branch when there are no tool calls. |
| 129 | Records a behavior observed with Qwen in the workshop. Draft text can appear in the answer field before a closing think tag. |
| 130 | Gets the assistant's text, defaulting to an empty string when the field is missing. |
| 131 | Keeps the text after the last `</think>` and strips surrounding whitespace. If there is no tag, that expression keeps the full text. |
| 132 | Checks that some answer text remains. |
| 133 | Returns the final answer to `main()`. |
| 134 | Raises an error if the assistant supplied neither a tool call nor usable final text. |
| 135 | Checks whether the model is still asking for tools on the last allowed request. |
| 136 | Exits the loop before executing any further tool calls. |
| 138 | Appends the assistant's original tool-request message so Ollama sees it alongside the tool results on the next request. |
| 139 | Iterates through every call the assistant requested in this round. |
| 140 | Extracts the requested function name. |
| 141 | Extracts the function's arguments. |
| 142 | Starts the block that handles runtime errors from tool execution. |
| 143 | Validates and executes the requested tool through `run_tool()`. |
| 144 | Catches a runtime error from the tool, such as Bitcoin Core failing to find a block. |
| 145 | Converts the error to data that the model can read and explain. |
| 146 | Serializes the result dictionary as JSON text for the tool message. |
| 147 | Checks whether the user enabled tracing. |
| 148 | Prints the tool name, arguments, and JSON result to standard error. |
| 149 | Appends a message with role `tool`, the tool's name, and its result. The next call to `chat()` sends this history back to Ollama. |
| 151 | Reports that the tool-round limit was reached if the loop ends without a final answer. |

### Lines 154–180 · Command-line entry point

| Line | What it does |
| --- | --- |
| 154 | Defines the function that runs the command-line program. |
| 155 | Creates the argument parser using the module docstring for its help description. |
| 156 | Defines the optional positional question. It is optional at parse time because `--check-node` can be used by itself. |
| 157 | Defines `--datadir` as a path, defaulting to `harness-regtest` in the user's home directory. The local workshop setup passes a different path explicitly. |
| 158 | Completes the flag definition with its help text. |
| 159 | Defines `--model` so the user can select a different local model tag. |
| 160 | Defines `--trace` as a flag that is false by default and true when present. |
| 161 | Defines `--check-node` as a flag for getting the tip directly from Bitcoin Core. |
| 162 | Parses the arguments supplied in the terminal. |
| 163 | Compares the check flag with whether a nonempty question was supplied. Equal values mean both were selected or both were omitted. |
| 164 | Prints a usage error and exits if the user did not choose exactly one mode. |
| 166 | Expands `~` in the data path and resolves the path to an absolute location. |
| 167 | Starts the block that reports common runtime failures from the node check or question. |
| 168 | Reads the chain tip first in either mode. A question only proceeds to Ollama once the node check succeeds. |
| 169 | Checks whether the user chose the direct node-check mode. |
| 170 | Prints the chain tip as indented JSON. This path does not call Ollama. |
| 171 | Takes the question path when the node-check flag is absent. |
| 172 | Runs the model and tool loop with the chosen settings, then prints the returned answer. |
| 173 | Catches common OS, runtime, parsing, and data-shape errors during the node check or question. |
| 174 | Prints the error to standard error. |
| 175 | Returns exit status 1 to indicate failure. |
| 176 | Returns exit status 0 after a successful check or answer. |
| 179 | Checks whether Python is executing the file as a script. Importing the file makes its functions available without starting the CLI. |
| 180 | Calls `main()` and uses its return value as the process exit status. |
