"""Agent plumbing that needs no AI call: tool schemas match the functions, and the grounding check works."""
import inspect

from agent import tools
from agent.agent import TOOLS, ungrounded_numbers


def test_every_tool_schema_matches_its_python_function():
    for t in TOOLS:
        fn = getattr(tools, t["function"]["name"])
        params = set(inspect.signature(fn).parameters)
        assert set(t["function"]["parameters"]["properties"]) == params, fn.__name__


def test_numbers_the_tools_never_returned_are_flagged():
    evidence = '{"value": 40, "printed": "7–15 W"} {"value": 67}'
    assert ungrounded_numbers("40 TOPS at 15 W; 67 TOPS in Super mode (x_datasheet.pdf p.1 row 16)", evidence) == []
    assert ungrounded_numbers("It gives 100 TOPS", evidence) == ["100"]
