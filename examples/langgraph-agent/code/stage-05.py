def loud(fn):
    def wrapper(city):
        return fn(city).upper()
    return wrapper


def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


get_weather = loud(get_weather)
print(get_weather("Lima"))
