from typing import TypedDict


class State(TypedDict):
    text: str


print(State.__annotations__)
