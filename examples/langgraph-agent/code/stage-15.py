from langchain.chat_models import init_chat_model
from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


model = init_chat_model("anthropic:claude-sonnet-5-5").bind_tools([get_weather])
messages = [{"role": "user", "content": "What's the weather in Lima?"}]
response = model.invoke(messages)
while response.tool_calls:
    messages.append(response)
    for call in response.tool_calls:
        messages.append(get_weather.invoke(call))
    response = model.invoke(messages)
print(response.content)
