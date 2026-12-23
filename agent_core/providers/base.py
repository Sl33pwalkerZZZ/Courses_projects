"""Small provider contract. No provider headers, raw payloads or reasoning in results."""
from dataclasses import dataclass
from typing import Protocol


class ProviderError(Exception):
    def __init__(self, code, *, http_status=None, retry_after=None):
        self.code = code
        self.http_status = http_status
        self.retry_after = retry_after  # Suggested delay in seconds for a transient failure.
        super().__init__(code)


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class Completion:
    content: str | None
    calls: tuple[ToolCall, ...]
    finish_reason: str
    input_tokens: int
    output_tokens: int

    def assistant_message(self):
        message = {'role': 'assistant', 'content': self.content}
        if self.calls:
            import json
            message['tool_calls'] = [
                {'id': c.id, 'type': 'function', 'function': {
                    'name': c.name, 'arguments': json.dumps(c.arguments, ensure_ascii=False),
                }} for c in self.calls
            ]
        return message


class Provider(Protocol):
    def complete(self, messages: list, tools: list, *, max_output: int) -> Completion: ...
