import argparse
import json
import os
import subprocess
import sys
import shlex

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def read(file_path: str) -> str:
    """Read and return the contents of a file.

    Args:
        file_path: The path to the file to read
    """
    with open(file_path, "r") as f:
        return f.read()


def write(file_path, content):

    if not file_path or not content:
        return "Error: file_path and content are required"
    try:
        with open(file_path, 'w') as f:
            f.write(content)
            return "OK"
    except(FileNotFoundError, PermissionError) as e:
        return f"Error Occurred: {e}"


def bash(command):
    if not command:
        return "Command Needed for the Operation"
    else:
        try:
            result = subprocess.run(command, capture_output=True, text=True, shell=True)
            return result.stdout + result.stderr
        except(PermissionError, AttributeError) as e:
            return f"Error Occurred while parsing command: {e}"

TOOLS= {
        "Read": read,
        "Write": write,
        "Bash" : bash,
        }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages= [{"role": "user", "content": args.p}]
    tools = [{
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters":{
                        "type": "object",
                        "properties":{
                            "file_path": {
                                "type": "string",
                                "description": "The path of the file to read"
                            }
                        }, "required" : ["file_path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                        "type": "object",
                        "required": ["file_path", "content"],
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "The path of the file to write to"
                            },
                            "content": {
                                "type": "string",
                                "description": "The content to write to the file"
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                        "type": "object",
                        "required": ["command"],
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "The command to execute"
                            }
                        }
                    }
                }
            }
    ]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages= messages,
            tools=tools
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        assistant_message = chat.choices[0].message

        try:
            message = chat.choices[0].message
            messages.append(assistant_message)

            if hasattr(message, 'tool_calls') and message.tool_calls:
                for tool_call in message.tool_calls:
                    try:
                        function = tool_call.function
                        function_name = function.name
                        tool_args= json.loads(function.arguments)
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": TOOLS[function_name](**tool_args),
                            }
                        )
                    except (FileNotFoundError, PermissionError) as e:
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": f"Error: {e}"
                        })
            else:
                print(chat.choices[0].message.content)
                break
        except (FileNotFoundError, PermissionError) as e:
            print(f"{e}")
        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        # TODO: Uncomment the following line to pass the first stage

if __name__ == "__main__":
    main()
