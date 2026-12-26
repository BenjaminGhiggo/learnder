from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode


@tool
def get_weather(city: str) -> str:
    """Return the weather for a city."""
    return f"It is sunny in {city}"


tools = [get_weather]
model = init_chat_model("anthropic:claude-sonnet-5-5").bind_tools(tools)


def call_model(state: MessagesState):
    return {"messages": [model.invoke(state["messages"])]}


def route(state: MessagesState):
    if state["messages"][-1].tool_calls:
        return "tools"
    return END


builder = StateGraph(MessagesState)
builder.add_node("model", call_model)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "model")
builder.add_conditional_edges("model", route)
builder.add_edge("tools", "model")
graph = builder.compile()

result = graph.invoke({"messages": [{"role": "user", "content": "What's the weather in Lima?"}]})
for m in result["messages"]:
    print(type(m).__name__)
