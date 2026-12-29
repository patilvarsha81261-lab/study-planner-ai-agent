"""Offline tests with a scripted fake LLM (no API key needed): python test_agent.py"""
import os
os.environ["AGENT_DB"] = ":memory:"
import agent

def call(name, args):
    return {"role": "assistant", "tool_calls": [{"id": "1", "type": "function",
            "function": {"name": name, "arguments": args}}]}

script = iter([call("add_task", '{"title":"Revise agents"}'), {"role": "assistant", "content": "Saved."}])
assert agent.run_agent("add it", lambda *a: True, llm=lambda m: next(script)) == "Saved."
assert agent.run_tool("list_tasks", "{}", None)["result"][0]["title"] == "Revise agents"
assert agent.run_tool("calculate", '{"expression":"(2+3)*4"}', None) == {"result": 20}
assert "error" in agent.run_tool("calculate", '{"expression":"__import__(\'os\')"}', None)
assert "error" in agent.run_tool("delete_all", "{}", None)
assert agent.run_tool("complete_task", '{"task_id":1}', lambda *a: False) == {"error": "user declined"}
loop = lambda m: call("list_tasks", "{}")
assert "step limit" in agent.run_agent("loop", None, llm=loop)
print("All tests passed")
