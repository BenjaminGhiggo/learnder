from langchain.chat_models import init_chat_model

model = init_chat_model("anthropic:claude-sonnet-5-5")
messages = [
    {"role": "user", "content": "My name is Ana"},
    {"role": "assistant", "content": "Nice to meet you, Ana"},
    {"role": "user", "content": "What is my name?"},
]
response = model.invoke(messages)
print(response.content)
