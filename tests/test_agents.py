"""Unit tests for Google ADK Agent abstractions: SequentialAgent, ParallelAgent, LoopAgent."""

import pytest
from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.models import Gemini
from google.adk.tools import ToolContext, exit_loop


def test_agent_tool_execution():
    def custom_tool(tool_context: ToolContext, patient_id: str):
        tool_context.state["custom_ran"] = True
        return f"Tool executed for {patient_id}"

    ctx = ToolContext()
    ctx.state["patient_id"] = "PAT-999"
    
    agent = Agent(name="test_agent", tools=[custom_tool])
    agent.run(ctx)

    assert ctx.state.get("custom_ran") is True
    assert len(ctx.audit_trail) >= 1
    assert ctx.audit_trail[0].agent_name == "test_agent"
    assert len(ctx.audit_trail[0].hash) == 64  # Valid SHA-256


def test_parallel_agent_execution():
    def tool_a(tool_context: ToolContext):
        tool_context.state["task_a"] = "DONE_A"
        return "A"

    def tool_b(tool_context: ToolContext):
        tool_context.state["task_b"] = "DONE_B"
        return "B"

    agent_a = Agent(name="agent_a", tools=[tool_a])
    agent_b = Agent(name="agent_b", tools=[tool_b])
    parallel = ParallelAgent(name="parallel_test", sub_agents=[agent_a, agent_b])

    ctx = ToolContext()
    parallel.run(ctx)

    assert ctx.state.get("task_a") == "DONE_A"
    assert ctx.state.get("task_b") == "DONE_B"


def test_loop_agent_early_exit():
    iterations = 0

    def step_counter(tool_context: ToolContext):
        nonlocal iterations
        iterations += 1
        if iterations >= 2:
            exit_loop(tool_context)
        return f"Iteration {iterations}"

    loop_sub = Agent(name="counter", tools=[step_counter])
    loop_agent = LoopAgent(name="loop_test", sub_agents=[loop_sub], max_iterations=5)

    ctx = ToolContext()
    loop_agent.run(ctx)

    assert iterations == 2  # Exited at iteration 2 before reaching 5
