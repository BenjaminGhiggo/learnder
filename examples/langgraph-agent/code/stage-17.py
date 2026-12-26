from typing import TypedDict


class State(TypedDict):
    text: str


def shout(state: State):
    return {"text": state["text"].upper()}


print(shout({"text": "hola"}))
