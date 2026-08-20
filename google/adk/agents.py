"""Google ADK Agents Module.
Implements the core Agent hierarchy:
- Agent (Base single agent with tools & model)
- SequentialAgent (Deterministic pipeline)
- ParallelAgent (Concurrent multi-agent execution)
- LoopAgent (Iterative loop until exit_loop condition or max_iterations)
"""

from __future__ import annotations
import inspect
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional

from google.adk.models import Gemini
from google.adk.tools import ToolContext, exit_loop

logger = logging.getLogger("google.adk.agents")


class Agent:
    """Base Agent in Google ADK."""

    def __init__(
        self,
        name: str,
        model: Optional[Gemini] = None,
        instruction: Optional[str] = None,
        description: Optional[str] = None,
        tools: Optional[List[Callable[..., Any]]] = None,
        sub_agents: Optional[List[Agent]] = None,
    ):
        self.name = name
        self.model = model
        self.instruction = instruction
        self.description = description or f"Agent {name}"
        self.tools = tools or []
        self.sub_agents = sub_agents or []

    def run(self, tool_context: ToolContext, user_input: Optional[str] = None) -> Any:
        """Executes this agent's lifecycle: tools, sub_agents, and LLM reasoning."""
        logger.info(f"[{self.name}] Starting execution...")
        tool_context.add_trace(self.name, "START", f"Starting agent {self.name}")

        # 1. Execute attached tools
        for tool in self.tools:
            try:
                sig = inspect.signature(tool)
                params = {}
                for param_name, param in sig.parameters.items():
                    if param_name == "tool_context":
                        params["tool_context"] = tool_context
                    elif param_name == "patient_id":
                        params["patient_id"] = tool_context.state.get("patient_id", "PAT-101")
                    elif param_name == "query":
                        params["query"] = tool_context.state.get("gql_query", "MATCH (p:Patients) RETURN p")
                    elif param_name == "treatment_plan":
                        params["treatment_plan"] = tool_context.state.get(
                            "proposed_treatment", "Anticoagulación con Apixaban 5mg c/12h"
                        )
                    elif param_name in tool_context.state:
                        params[param_name] = tool_context.state[param_name]

                logger.info(f"[{self.name}] Invoking tool {tool.__name__} with params: {list(params.keys())}")
                result = tool(**params)
                tool_context.record_audit(
                    agent_name=self.name,
                    action=f"TOOL_CALL:{tool.__name__}",
                    input_data=params,
                    output_data=result,
                    status="SUCCESS",
                )
                tool_context.add_trace(self.name, "TOOL", f"Executed {tool.__name__}", result)
            except Exception as e:
                logger.error(f"[{self.name}] Error invoking tool {tool.__name__}: {e}", exc_info=True)
                tool_context.record_audit(
                    agent_name=self.name,
                    action=f"TOOL_CALL:{tool.__name__}",
                    input_data=str(params if "params" in locals() else {}),
                    output_data=str(e),
                    status="ERROR",
                )
                tool_context.add_trace(self.name, "ERROR", f"Error in {tool.__name__}: {e}")

        # 2. Execute any sub-agents
        for sub in self.sub_agents:
            sub.run(tool_context, user_input)

        # 3. Model reasoning / synthesis if instruction or model provided
        response_text = ""
        if self.model and (self.instruction or user_input):
            # Format instruction with available state variables (e.g. {lab_data?})
            formatted_instruction = self._format_instruction(self.instruction or "", tool_context.state)
            prompt = user_input or f"Procesa las tareas asignadas para el paciente {tool_context.state.get('patient_id', 'PAT-101')}."
            
            response_text = self.model.generate_content(
                prompt=prompt,
                instruction=formatted_instruction,
                context=tool_context.state,
                agent_name=self.name,
            )
            
            tool_context.record_audit(
                agent_name=self.name,
                action="LLM_GENERATION",
                input_data={"instruction": formatted_instruction, "prompt": prompt},
                output_data=response_text,
                status="SUCCESS",
            )
            tool_context.add_trace(self.name, "REASONING", f"Completed generation", response_text[:150])

            # Store result in state under key named after agent or default
            if "synthesizer" in self.name:
                tool_context.state["final_report"] = response_text
            elif "safety" in self.name:
                tool_context.state["therapeutic_analysis"] = response_text
            elif "gql_gen" in self.name or "gql_generator" in self.name:
                tool_context.state["gql_query"] = response_text

        tool_context.add_trace(self.name, "COMPLETE", f"Finished agent {self.name}")
        return response_text or tool_context.state

    def _format_instruction(self, template: str, state: Dict[str, Any]) -> str:
        res = template
        for k, v in state.items():
            res = res.replace(f"{{{k}?}}", str(v))
            res = res.replace(f"{{{k}}}", str(v))
        return res


class SequentialAgent(Agent):
    """Executes sub-agents deterministically in sequential order."""

    def __init__(
        self,
        name: str,
        description: Optional[str] = None,
        sub_agents: Optional[List[Agent]] = None,
    ):
        super().__init__(name=name, description=description, sub_agents=sub_agents)

    def run(self, tool_context: ToolContext, user_input: Optional[str] = None) -> Any:
        logger.info(f"[SequentialAgent:{self.name}] Beginning sequential pipeline ({len(self.sub_agents)} stages)")
        tool_context.add_trace(self.name, "PIPELINE_START", f"Starting {len(self.sub_agents)} sequential stages")

        for idx, sub in enumerate(self.sub_agents, 1):
            logger.info(f"[SequentialAgent:{self.name}] Running Stage {idx}/{len(self.sub_agents)}: {sub.name}")
            sub.run(tool_context, user_input)

        tool_context.add_trace(self.name, "PIPELINE_END", "Sequential pipeline finished")
        return tool_context.state


class ParallelAgent(Agent):
    """Executes sub-agents concurrently using a thread pool, aggregating their findings."""

    def __init__(
        self,
        name: str,
        description: Optional[str] = None,
        sub_agents: Optional[List[Agent]] = None,
    ):
        super().__init__(name=name, description=description, sub_agents=sub_agents)

    def run(self, tool_context: ToolContext, user_input: Optional[str] = None) -> Any:
        logger.info(f"[ParallelAgent:{self.name}] Starting concurrent execution of {len(self.sub_agents)} sub-agents")
        tool_context.add_trace(self.name, "PARALLEL_START", f"Concurrent launch of {len(self.sub_agents)} sub-agents")

        if not self.sub_agents:
            return tool_context.state

        # Run sub-agents concurrently
        with ThreadPoolExecutor(max_workers=min(len(self.sub_agents), 8)) as executor:
            futures = {
                executor.submit(sub.run, tool_context, user_input): sub.name
                for sub in self.sub_agents
            }
            for future in as_completed(futures):
                sub_name = futures[future]
                try:
                    future.result()
                    logger.info(f"[ParallelAgent:{self.name}] Sub-agent {sub_name} completed.")
                except Exception as e:
                    logger.error(f"[ParallelAgent:{self.name}] Sub-agent {sub_name} raised exception: {e}", exc_info=True)
                    tool_context.record_audit(
                        agent_name=sub_name,
                        action="PARALLEL_EXECUTION_ERROR",
                        output_data=str(e),
                        status="ERROR",
                    )

        tool_context.add_trace(self.name, "PARALLEL_END", "All concurrent sub-agents completed")
        return tool_context.state


class LoopAgent(Agent):
    """Iterates sub-agents in a loop until exit_loop(tool_context) is triggered or max_iterations is reached."""

    def __init__(
        self,
        name: str,
        sub_agents: Optional[List[Agent]] = None,
        max_iterations: int = 3,
        description: Optional[str] = None,
    ):
        super().__init__(name=name, description=description, sub_agents=sub_agents)
        self.max_iterations = max_iterations

    def run(self, tool_context: ToolContext, user_input: Optional[str] = None) -> Any:
        logger.info(f"[LoopAgent:{self.name}] Starting loop (max_iterations={self.max_iterations})")
        tool_context.add_trace(self.name, "LOOP_START", f"Starting loop (max {self.max_iterations} iterations)")
        tool_context.reset_loop_flag()

        for iteration in range(1, self.max_iterations + 1):
            logger.info(f"[LoopAgent:{self.name}] Loop iteration {iteration}/{self.max_iterations}")
            tool_context.add_trace(self.name, "LOOP_ITERATION", f"Iteration {iteration}/{self.max_iterations}")

            for sub in self.sub_agents:
                sub.run(tool_context, user_input)
                if tool_context.should_exit_loop():
                    logger.info(f"[LoopAgent:{self.name}] exit_loop triggered during iteration {iteration} by {sub.name}")
                    tool_context.add_trace(self.name, "LOOP_EXIT", f"Terminated early at iteration {iteration}")
                    break

            if tool_context.should_exit_loop():
                break

        tool_context.reset_loop_flag()
        tool_context.add_trace(self.name, "LOOP_COMPLETE", f"Loop completed")
        return tool_context.state
