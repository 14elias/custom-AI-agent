AI Agent with OpenRouter API Integration

This project provides a simple AI Agent framework that connects to the OpenRouter API (which serves models like gpt-4o, Claude, Mistral, etc.).
It demonstrates how to build an autonomous agent capable of:

Interacting with users,

Dynamically choosing and executing tools/functions, and

Performing file system operations such as reading, editing, and listing files.

🚀 Features

✅ Integrates with OpenRouter’s Chat Completions API
✅ Supports tool calling (function calling) for AI agents
✅ Implements three built-in tools:

read_file(path) → reads file contents

list_files(path) → lists files & directories

edit_file(path, old_text, new_text) → edits or creates files

✅ Handles multiple tool calls in one loop
✅ Easy to extend with new tools
✅ Includes robust error handling and debug logs

🧰 Requirements

Python 3.9+

requests

python-dotenv

Install dependencies with:

pip install -r requirements.txt

⚙️ Setup

Clone the repository

git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>

Create a .env file

OPENAI_API_KEY=your_openrouter_api_key_here

You can get an API key from https://openrouter.ai
.

Run the script

python main.py

💡 Example Usage

The script creates an instance of the AiAgent class and runs an example prompt that asks the agent to edit a .gitignore file:

agent = AiAgent(OPENROUTER_API_KEY)
print(agent.invoke("edit .gitignore file add log files, temporary files, specific directories"))

Example output:

Successfully created file .gitignore

The agent automatically determines which tool to use, calls it, and performs the file modification.

🧩 Code Structure
.
├── main.py # Core AI agent logic
├── .env # Environment file with your API key
├── .gitignore # Ignored files (created by the agent)
└── README.md # Documentation

Key Class: AiAgent

Method Description
\_setup_tools() Defines available AI tools (functions)
\_read_file() Reads the content of a file
\_list_files() Lists files and folders in a directory
\_edit_file() Creates or edits a file
\_execute_tool() Executes a tool call by name
invoke() Main entry point — sends conversation to OpenRouter and handles tool calls
🧠 How It Works

The user sends an instruction via invoke().

The AI model (e.g. gpt-4o) decides if it needs to call any tools.

The agent executes the requested function locally.

The result is sent back to the model, which may issue more calls or return a final answer.

The loop continues up to 3 iterations.

🧩 Example Tools You Can Add

You can easily extend the \_setup_tools() list to include more custom tools, such as:

search_files()

run_shell_command()

summarize_file()

Just add a new function and register it in \_setup_tools().

🧾 License

MIT License © 2025 [Your Name]
