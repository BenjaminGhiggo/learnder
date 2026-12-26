def loud(fn):
    def wrapper(city):
        return fn(city).upper()
    return wrapper


@loud
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


print(get_weather("Lima"))
