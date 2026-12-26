from langchain.chat_models import init_chat_model

model = init_chat_model("anthropic:claude-sonnet-5-5")
response = model.invoke("Hi")
print(response.content)
