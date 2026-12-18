import json
import urllib.request

from minionprobe.mockllm import MockLLM, Script, _fill_schema


def _post(url, body):
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())


def test_fill_schema_required_enum_and_refs():
    schema = {
        "$defs": {"Mode": {"enum": ["a", "b"]}},
        "properties": {"mode": {"$ref": "#/$defs/Mode"}, "n": {"type": "integer", "minimum": 2},
                       "opt": {"type": "string"}},
        "required": ["mode", "n"],
        "type": "object",
    }
    assert _fill_schema(schema, schema["$defs"]) == {"mode": "a", "n": 2}


def test_scripted_tool_call_then_final_answer():
    tools = [{"type": "function", "function": {"name": "lookup", "parameters": {}}}]
    with MockLLM() as mock:
        mock.reset(Script([("lookup", {"key": "k"})]))
        first = _post(mock.base_url, {"messages": [{"role": "user", "content": "hi"}], "tools": tools})
        call = first["choices"][0]["message"]["tool_calls"][0]["function"]
        assert call["name"] == "lookup" and json.loads(call["arguments"]) == {"key": "k"}
        second = _post(mock.base_url, {"messages": [
            {"role": "user", "content": "hi"},
            {"role": "assistant", "tool_calls": [{"function": {"name": "lookup"}}]},
            {"role": "tool", "content": "value"}], "tools": tools})
        assert second["choices"][0]["message"]["content"].startswith("DONE value")
        assert len(mock.requests) == 2
