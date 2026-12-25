import argparse

from langchain_core.messages import (
    AIMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_ollama import ChatOllama

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
)
from langgraph.prebuilt import (
    ToolNode,
    tools_condition,
)

from app.tools import get_service_status


tools = [get_service_status]

model = ChatOllama(
    model="qwen2.5:3b",
    base_url="http://localhost:11434",
    temperature=0,
    num_ctx=2048,
    num_predict=256,
)

model_with_tools = model.bind_tools(tools)


def call_model(state: MessagesState):
    instructions = SystemMessage(
        content=(
            "You are an IT operations assistant. "
            "Use get_service_status when asked about "
            "the status of a service. "
            "Report tool results accurately. "
            "Do not invent service status information."
        )
    )

    response = model_with_tools.invoke(
        [instructions] + state["messages"]
    )

    return {"messages": [response]}


workflow = StateGraph(MessagesState)

workflow.add_node("agent", call_model)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "agent")

workflow.add_conditional_edges(
    "agent",
    tools_condition
)

workflow.add_edge("tools", "agent")

agent = workflow.compile()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    args = parser.parse_args()

    result = agent.invoke(
        {
            "messages": [
                {"role": "user", "content": args.prompt}
            ]
        },
        config={"recursion_limit": 8},
    )

    for message in result["messages"]:
        if isinstance(message, AIMessage):
            if message.tool_calls:
                print("Tool requested:", message.tool_calls)
            elif message.content:
                print("Agent:", message.content)

        elif isinstance(message, ToolMessage):
            print("Tool result:", message.content)


if __name__ == "__main__":
    main()
