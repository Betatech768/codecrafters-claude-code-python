import argparse
import json
import os
import sys
import shlex

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[{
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
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")
    #      "arguments": "{\"file_path\": \"/path/to/file.txt\"}"
    try:
        message = chat.choices[0].message
        if hasattr(message, 'tool_calls') and message.tool_calls:
            first_tool_call_function = message.tool_calls[0].function
            function_name = first_tool_call_function.name
            # Parsing the function Arguments to the Read file
            arguments_dict = json.loads(first_tool_call_function.arguments)
            if function_name == "Read":
                path = arguments_dict.get('file_path')
                if path:
                    with open(path, 'r') as f:
                        for line in f:
                            clean_line = line.strip()
                            print(clean_line)
                else:
                    print("Error: the model didn't provide a file path.")
    except (FileNotFoundError, PermissionError) as e:
        print(f"Error Occurred: {e}")





    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    print(chat.choices[0].message.content)


if __name__ == "__main__":
    main()
