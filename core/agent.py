"""LLM-assisted tool selection with a deterministic, allow-listed fallback."""
import json
import re
import requests
from .hardware import collect_hardware

TOOL_NAMES = {
    "get_cpu_info": "CPU details: model, architecture, cores and threads.",
    "get_memory_summary": "Installed and currently available RAM summary.",
    "get_memory_topology": "Firmware-reported RAM module slots and maximum capacity. May require permission and may be unavailable.",
    "get_storage_info": "Physical disks, sizes, models, transport and SSD/HDD/NVMe estimate.",
    "get_gpu_info": "Display and 3D controller information from PCI devices.",
}

OLLAMA_TOOLS = [{
    "type": "function",
    "function": {
        "name": "inspect_hardware",
        "description": "Request one or more hardware inspection categories. Only the listed categories are accepted.",
        "parameters": {
            "type": "object",
            "properties": {
                "categories": {
                    "type": "array",
                    "items": {"type": "string", "enum": list(TOOL_NAMES.keys())},
                    "description": "Hardware categories required to answer the user."
                }
            },
            "required": ["categories"]
        }
    }
}]

def route_question(question):
    q = question.lower()
    tools = set()
    if any(x in q for x in ["ram", "memory", "upgrade", "slot", "ddr"]):
        tools.add("get_memory_summary")
        if any(x in q for x in ["upgrade", "slot", "maximum", "max", "add", "expand"]):
            tools.add("get_memory_topology")
    if any(x in q for x in ["cpu", "processor", "core", "thread", "architecture"]):
        tools.add("get_cpu_info")
    if any(x in q for x in ["ssd", "disk", "storage", "drive", "nvme", "hdd"]):
        tools.add("get_storage_info")
    if any(x in q for x in ["gpu", "graphics", "graphic", "display", "nvidia", "radeon"]):
        tools.add("get_gpu_info")
    if not tools:
        tools = {"get_cpu_info", "get_memory_summary", "get_storage_info", "get_gpu_info"}
    return sorted(tools)

def _ollama_select(question, base_url, model):
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": "Select only the hardware inspection categories needed for the user's question. Never answer hardware facts. Call inspect_hardware. Categories must come from the tool schema."},
            {"role": "user", "content": question},
        ],
        "tools": OLLAMA_TOOLS,
        "options": {"temperature": 0},
    }
    response = requests.post(base_url.rstrip("/") + "/api/chat", json=payload, timeout=35)
    response.raise_for_status()
    message = response.json().get("message", {})
    calls = message.get("tool_calls") or []
    if calls:
        args = calls[0].get("function", {}).get("arguments", {})
        categories = args.get("categories", [])
        valid = [name for name in categories if name in TOOL_NAMES]
        if valid:
            return sorted(set(valid))
    return None

def _ollama_synthesis(question, facts, base_url, model):
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": (
                "You are HardwareMind AI. Answer using ONLY the verified JSON facts supplied by the inspection tools. "
                "Never invent hardware specifications, compatibility, free slots, or upgrade limits. "
                "If a value is missing or a tool failed, clearly say it could not be determined. "
                "Explain estimates as estimates. Be concise and helpful."
            )},
            {"role": "user", "content": "Question: " + question + "\nVerified inspection JSON:\n" + json.dumps(facts, ensure_ascii=False)},
        ],
        "options": {"temperature": 0.1},
    }
    response = requests.post(base_url.rstrip("/") + "/api/chat", json=payload, timeout=60)
    response.raise_for_status()
    return response.json().get("message", {}).get("content", "").strip()

def _demo_facts(tool_names):
    samples = {
        "get_cpu_info": {"available": True, "model_name": "Intel(R) Core(TM) i7-1165G7", "architecture": "x86_64", "sockets": "1", "cores_per_socket": "4", "threads": "8", "source": "Illustrative sample"},
        "get_memory_summary": {"available": True, "total_human": "16.0 GB", "used_human": "6.2 GB", "available_human": "9.1 GB", "source": "Illustrative sample"},
        "get_memory_topology": {"available": False, "error": "Sample mode does not include verified firmware slot information. Connect to a Linux host to inspect it."},
        "get_storage_info": {"available": True, "summary": "nvme0n1: 512G NVMe", "devices": [{"name": "nvme0n1", "size": "512G", "type_estimate": "NVMe", "model": "Sample NVMe"}], "source": "Illustrative sample"},
        "get_gpu_info": {"available": True, "summary": "Intel Iris Xe Graphics", "devices": ["Intel Iris Xe Graphics"], "source": "Illustrative sample"},
    }
    return {name: samples[name] for name in tool_names}

def _fallback_answer(question, facts):
    parts = []
    q = question.lower()
    for name, data in facts.items():
        if not data.get("available"):
            parts.append(f"**{name.replace('get_', '').replace('_', ' ').title()}:** {data.get('error', 'Data unavailable')}")
            continue
        if name == "get_cpu_info":
            parts.append(f"**CPU:** {data.get('model_name', 'Unknown')}. Architecture: {data.get('architecture', 'Unknown')}; cores per socket: {data.get('cores_per_socket', 'Unknown')}; logical threads: {data.get('threads', 'Unknown')}.")
        elif name == "get_memory_summary":
            parts.append(f"**RAM:** {data.get('total_human', 'Unknown')} total; {data.get('available_human', 'Unknown')} currently available.")
        elif name == "get_memory_topology":
            mods = data.get("installed_modules", [])
            parts.append(f"**Firmware memory report:** {data.get('used_slots_reported', 'Unknown')} of {data.get('total_slots_reported', 'Unknown')} reported slots populated. Maximum capacity reported: {data.get('maximum_capacity_reported', 'Unavailable')}. This firmware information is not a guarantee of upgrade compatibility.")
        elif name == "get_storage_info":
            parts.append(f"**Storage:** {data.get('summary', 'Unknown')}. Transport/type is inferred from Linux block-device metadata.")
        elif name == "get_gpu_info":
            parts.append(f"**Graphics:** {data.get('summary', 'Unknown')}.")
    if not parts:
        return "I couldn't identify which hardware information you need. Try asking about RAM, CPU, GPU or storage."
    return "\n\n".join(parts) + "\n\n*I only report values returned by the inspection tools. Upgrade compatibility may require the exact laptop model and manufacturer specifications.*"

def answer_question(question, history, use_ollama, ollama_url, model, demo_mode, cache):
    notice = None
    try:
        selected = _ollama_select(question, ollama_url, model) if use_ollama else None
    except Exception as exc:
        selected = None
        notice = f"Local Ollama was unavailable; used the deterministic safe router instead. ({type(exc).__name__})"

    if not selected:
        selected = route_question(question)

    if demo_mode:
        facts = _demo_facts(selected)
    else:
        facts = collect_hardware(selected, cache=cache)

    if use_ollama:
        try:
            answer = _ollama_synthesis(question, facts, ollama_url, model)
            if answer:
                return {"answer": answer, "tools": facts, "notice": notice}
        except Exception as exc:
            notice = (notice + " " if notice else "") + f"Local LLM synthesis unavailable; showing a verified-data summary. ({type(exc).__name__})"

    return {"answer": _fallback_answer(question, facts), "tools": facts, "notice": notice}
