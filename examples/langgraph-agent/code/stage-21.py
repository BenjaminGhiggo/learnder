from langgraph.graph import StateGraph, MessagesState, START, END


def greet(state: MessagesState):
    return {"messages": [{"role": "assistant", "content": "Hi!"}]}


builder = StateGraph(MessagesState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
graph = builder.compile()

result = graph.invoke({"messages": [{"role": "user", "content": "Hello"}]})
for m in result["messages"]:
    print(type(m).__name__, m.content)
