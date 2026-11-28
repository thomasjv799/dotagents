"""Minimal LangGraph agent that uses the repo's skills on AWS Bedrock.

    pip install -r adapters/langgraph/requirements.txt
    export AWS_REGION=us-east-1   # plus your usual AWS credentials
    python adapters/langgraph/example_agent.py "Make this paragraph sound less like AI: ..."

Swap ChatBedrockConverse for any LangChain chat model.
"""
import sys
from pathlib import Path

from langchain_aws import ChatBedrockConverse
from langgraph.prebuilt import create_react_agent

from skill_loader import discover_skills, make_skill_tools, skills_index_prompt

SKILLS_DIR = Path(__file__).resolve().parents[2] / "skills"
MODEL_ID = "us.anthropic.claude-sonnet-4-20250514-v1:0"  # any Bedrock model with tool use


def build_agent(extra_tools=()):
    skills = discover_skills(SKILLS_DIR)
    return create_react_agent(
        ChatBedrockConverse(model=MODEL_ID),
        tools=[*make_skill_tools(skills), *extra_tools],
        prompt=skills_index_prompt(skills),
    )


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Give me 5 interview questions for a mid-level GenAI engineer."
    result = build_agent().invoke({"messages": [("user", question)]})
    print(result["messages"][-1].content)
