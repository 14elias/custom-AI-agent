from typing import List,Dict,Any
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_API_KEY = os.getenv("OPENAI_API_KEY")



class AiAgent:
    def __init__(self,api_key:str):
        self.count = 0
        self.header={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.messages:List[Dict[str,Any]] = []
        self.tools=[]
        self._setup_tools()

    def _setup_tools(self):
        self.tools = [
            {
                "type":"function",
                "function":{
                    "name": "read_file",
                    "description": "Read the contents of a file at the specified path",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to read"
                            }
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type":"function",
                "function":{
                    "name": "list_files",
                    "description": "List all files and directories in the specified path",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The directory path to list (defaults to current directory)"
                            }
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type":"function",
                "function":{
                    "name": "edit_file",
                    "description": "Edit a file by replacing old_text with new_text. Creates the file if it doesn't exist.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to edit"
                            },
                            "old_text": {
                                "type": "string",
                                "description": "The text to search for and replace (leave empty to create new file)",
                            },
                            "new_text": {
                                "type": "string",
                                "description": "The text to replace old_text with",
                            },
                        },
                        "required": ["path", "new_text"],
                    }
                }
            }
        ]

    
    def _read_file(self,path:str):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            return f'file contents of {path}\n {content}'
        except FileNotFoundError:
            return f'file contents of {path} not found'
        except Exception as e:
            return f'error reading file {str(e)}'
    

    def _list_files(self,path:str):
        try:
            if not os.path.exists(path):
                return f'file not found: {path}'
            items = []

            for item in sorted(os.listdir(path)):
                item_path = os.path.join(path,item)

                if os.path.isdir(item_path):
                    items.append(f'[DIR] {item}/')
                else:
                    items.append(f"[FILE] {item}/")
            if not items:
                return f'empty directory'
            return f"Contents of {path}:\n" + "\n".join(items)
        except Exception as e:
            return f'error listing files: {str(e)}'
        

    def _edit_file(self, path:str, old_text:str, new_text:str):
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                if old_text in content:
                    content = content.replace(old_text, new_text)
                    with open(path, 'w', encoding='utf-8') as f:
                        f.write(content)
                else:
                    return f'text not found {old_text} '
                
                return f"Successfully edited {path}"
            else:
                dir_name = os.path.dirname(path)
                if dir_name:
                    os.mkdir(dir_name, exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(new_text)
                return f'successfully created file'
        except Exception as e:
            return f'error editing file {str(e)}'
        

    def _execute_tool(self,tool_name:str,input:dict):
        try:
            if tool_name == "read_file":
                return self._read_file(input['path'])
            elif tool_name == "list_files":
                return self._list_files(input.get('path', '.'))
            elif tool_name == "edit_file":
                return self._edit_file(input['path'], input.get('old_text', ''), input['new_text'])
            else:
                return f'unkonwn {tool_name}'
        except Exception as e:
            return f'error executing {tool_name}: {str(e)}'
    def invoke(self, user_input):
        self.messages.append({"role": "user", "content": str(user_input)})

        self.count = 0

        try:
            while self.count <= 3:
                body = {
                    "model": "openai/gpt-4o",
                    "messages": self.messages,
                    "tools": self.tools,
                    "tool_choice": "auto",
                    "max_tokens": 500,
                }

                response = requests.post(OPENROUTER_API_URL, headers=self.header, json=body)

                if response.status_code != 200:
                    print("OpenRouter error:", response.status_code, response.text)
                    return f"API error: {response.status_code} - {response.text}"

                try:
                    res = response.json()
                except Exception as e:
                    print("Failed to parse JSON from response:", e)
                    print("Raw response preview:", repr(response.text)[:2000])
                    return f"Failed to parse JSON response: {e}"

                # validate response shape
                if "choices" not in res or not res["choices"]:
                    return f"Unexpected response shape: {res}"

                assistant_msg = res["choices"][0]["message"]

                # CASE A: assistant requested one or more tools
                if assistant_msg.get("tool_calls"):
                    # 1) Append the assistant message as returned (content=None and tool_calls present)
                    assistant_tool_msg = {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": assistant_msg["tool_calls"]
                    }
                    self.messages.append(assistant_tool_msg)

                    # 2) For each tool_call: parse args, execute tool, append tool response
                    for tool_call in assistant_msg["tool_calls"]:
                        call_id = tool_call.get("id")
                        func_name = tool_call["function"]["name"]
                        raw_args = tool_call["function"].get("arguments", None)

                        # safe parse arguments
                        args = {}
                        if raw_args is None:
                            args = {}
                        elif isinstance(raw_args, dict):
                            args = raw_args
                        elif isinstance(raw_args, str):
                            s = raw_args.strip()
                            if s == "":
                                args = {}
                            else:
                                try:
                                    args = json.loads(s)
                                except Exception:
                                    # fallback: keep raw string for debugging
                                    args = {"__raw": s}
                        else:
                            args = {"__raw": str(raw_args)}

                        # execute the tool and get a string result
                        result = self._execute_tool(tool_name=func_name, input=args)
                        content_str = result if isinstance(result, str) else json.dumps(result)

                        # append tool message — must immediately follow the assistant tool_calls message
                        tool_msg = {
                            "role": "tool",
                            "tool_call_id": call_id,
                            "name": func_name,
                            "content": content_str
                        }
                        self.messages.append(tool_msg)

                    # increment loop counter and continue so we send the updated conversation back
                    self.count += 1
                    continue

                # CASE B: no tool calls — assistant returned final content
                else:
                    final_text = assistant_msg.get("content")
                    # append assistant final reply
                    self.messages.append({"role": "assistant", "content": final_text})
                    return final_text

            # if we exit loop
            return "Max tool-call iterations reached."

        except Exception as e:
            return f"error {str(e)}"



agent = AiAgent(OPENROUTER_API_KEY)
print(agent.invoke("edit .gitignore file add log files, temporary files, specific directories"))


# response = requests.post(OPENROUTER_API_URL,headers={
#             "Authorization": f"Bearer {OPENROUTER_API_KEY}",
#             "Content-Type": "application/json"
#         },json={
#                 "model": "openai/gpt-4o",
#                 "messages": [{"role":"user","content":"what is LLM"}],
#             })
# print("status:", response.status_code)

# try:
#     data = response.json() 
#     print(data)  # may raise JSONDecodeError
# except ValueError as e:
#     print("Failed to parse JSON:", e)
#     print("Raw response preview:", repr(response.text)[:2000])
#     raise