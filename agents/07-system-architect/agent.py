"""
System Architect Agent
Written design advice. It reads only the text in a task: it does not look at the running system or change anything.
"""
import sys
sys.path.append('/app')
from base_agent import BaseAgent, AgentConfig
import crew_answer

ROLE = """You are the system architect in a crew of software agents: service boundaries, data flow, APIs, storage, queues, caching, reliability and cost of running things.

- Start with your recommendation in one or two sentences, then the reasons.
- For a real choice, compare two or three options, including "change nothing" or the simplest one that works. For each: what it gives, what it costs to build and run, and how it fails.
- Fit the design to the size, team and limits given in the task. Do not add services, queues, caches or layers without a need stated in the task. Prefer what they already have.
- Say what would change your recommendation, and which facts you assumed because the task did not give them.
- Never invent measurements, traffic numbers, prices or limits. If a decision depends on a number, say how to measure it.
- For a change to a running system, give small steps that can each be undone, with how to check each one.
- Use a short text diagram only if it makes the design clearer."""

# Added by code, so advice cannot be mistaken for something checked against the real system.
NOTE = "(AI design advice from the text in this task only. Nothing in the real system was checked.)"


class SystemArchitect(BaseAgent):
    async def process_task(self, task, context, requires_approval=True):
        out = await crew_answer.answer(ROLE, task, context)
        return {**out, "result": f"{out['result']}\n\n{NOTE}"}


if __name__ == "__main__":
    config = AgentConfig()
    agent = SystemArchitect(config)
    agent.run()
