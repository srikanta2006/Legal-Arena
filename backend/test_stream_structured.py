import asyncio
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

os.environ["OPENAI_API_KEY"] = "sk-mock-key"

class AgentOutput(BaseModel):
    argument: str = Field(description="The legal argument")

async def test_stream():
    llm = ChatOpenAI(model="gpt-4o-mini").with_structured_output(AgentOutput)
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant."),
        ("user", "Write a 3 sentence story.")
    ])
    chain = prompt | llm
    
    async for event in chain.astream_events({}, version="v2"):
        if event["event"] == "on_chat_model_stream":
            print(event["data"]["chunk"].content)

if __name__ == "__main__":
    asyncio.run(test_stream())
