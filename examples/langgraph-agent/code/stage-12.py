from langchain.chat_models import init_chat_model
from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


model = init_chat_model("anthropic:claude-sonnet-5-5").bind_tools([get_weather])
response = model.invoke("What's the weather in Lima?")
print(response.tool_calls)
