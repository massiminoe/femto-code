import json

from openai import OpenAI
from openai.types.chat import (
    ChatCompletionMessage,
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
)

from tools import try_execute_tool

client = OpenAI(base_url="http://127.0.0.1:1234/v1", api_key="lm-studio")
MODEL = "openai/gpt-oss-20b"
MAX_TOOL_FAILS = 2

SYSTEM_PROMPT = """You are a coding agent. You seek to help the user in understanding and writing code."""

TOOLS = [
    {
        "function": {
            "name": "list_files",
            "description": "Lists all files in the current directory. Returns a list of strings.",
        },
        "type": "function",
    },
    {
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file at the given path. Returns the file content as a string.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The path to the file to read",
                    }
                },
                "required": ["path"],
            },
        },
        "type": "function",
    },
]


class Agent:

    def __init__(self, log_tool_results: bool = False):
        self.system_message = {"role": "system", "content": SYSTEM_PROMPT}
        self.messages: list[dict] = [self.system_message]
        self.log_tool_results = log_tool_results

    def _log_message(self, message: ChatCompletionMessage | dict):
        """Log messages to stdout for the user's sake."""
        if not isinstance(message, dict):
            message = message.to_dict()

        if message["role"] == "assistant":
            message: ChatCompletionMessage = message
            print(f"[Femto]: {message["content"]}")
            for tool_call in message["tool_calls"] or []:
                print(
                    f"\t {tool_call["function"]["name"]}({tool_call["function"]["arguments"]})"
                )
        elif message["role"] == "tool" and self.log_tool_results:
            message: ChatCompletionToolMessageParam = message
            print(f"[Tool]: {message["content"]}")

    def _generate(self) -> ChatCompletionMessage:

        response = client.chat.completions.create(
            messages=self.messages,
            model=MODEL,
            tools=TOOLS,
        )
        message: ChatCompletionMessage = response.choices[0].message
        return message

    def invoke(self, user_content: str):
        user_message = {"role": "user", "content": user_content}
        self.messages.append(user_message)

        tool_fail_count = 0
        while True:
            message = self._generate()
            self.messages.append(message)
            self._log_message(message)

            # We iterate until the agent is done calling tools.
            if not message.tool_calls:
                break

            for tool_call in message.tool_calls:
                args = json.loads(tool_call.function.arguments)

                failed, tool_response = try_execute_tool(
                    name=tool_call.function.name, args=args
                )
                tool_message = {
                    "role": "tool",
                    "content": tool_response,
                    "tool_call_id": tool_call.id,
                }
                self.messages.append(tool_message)
                self._log_message(tool_message)
                if failed:
                    tool_fail_count += 1

            # If agent keeps failing tool calls, yield back to user to correct
            if tool_fail_count > MAX_TOOL_FAILS:
                fail_message = {
                    "role": "system",
                    "content": f"Yielding control to the user as more than {MAX_TOOL_FAILS} tool calls failing.",
                }
                self.messages.append(fail_message)
                break
