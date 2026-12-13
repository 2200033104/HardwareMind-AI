from .safety import run_tool, available_tools
from .parser import PARSERS

def get_system_status():
    return available_tools()

def inspect(tool_name):
    result = run_tool(tool_name)
    if not result.get("ok"):
        return {"available": False, "error": result.get("error", "Unknown error")}
    parser = PARSERS.get(tool_name)
    if not parser:
        return {"available": False, "error": "No parser registered for this tool."}
    try:
        return {"available": True, **parser(result["stdout"])}
    except Exception as exc:
        return {"available": False, "error": f"Could not normalize command output: {exc}"}

def collect_hardware(tool_names, cache=None):
    cache = cache if cache is not None else {}
    output = {}
    for name in tool_names:
        if name not in cache:
            cache[name] = inspect(name)
        output[name] = cache[name]
    return output
