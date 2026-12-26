from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


print(get_weather.name)
print(get_weather.description)
print(get_weather.args)
