import argparse
import json
import os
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


TOOLS= {"Read": read}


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
                        }
                    }, "required" : ["file_path"]
                }
            }]

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages= messages,
            tools=tools
        )
        assistant_message = chat.choices[0].message

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        try:
            message = chat.choices[0].message
            messages.append(assistant_message)

            if hasattr(message, 'tool_calls') and message.tool_calls:
                for tool_call in message.tool_calls:
                    function = tool_call.function
                    function_name = function.name
                    args= json.loads(function.arguments)
                    filepath = args["file_path"]
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": TOOLS[function_name](filepath),
                        }
                    )
            if chat.choices[0].finish_reason == "stop":
                break
            print(chat.choices[0].message.content)
        except (FileNotFoundError, PermissionError) as e:
            print(f"Error Occurred: {e}")

        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        # TODO: Uncomment the following line to pass the first stage
        print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
