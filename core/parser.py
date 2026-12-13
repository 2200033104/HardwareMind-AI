"""Normalize Linux command output into compact, predictable dictionaries."""
import json
import re

def parse_cpu(stdout):
    data = {}
    for line in stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip().lower().replace(" ", "_")] = value.strip()
    return {
        "model_name": data.get("model_name", data.get("model", "Unknown CPU")),
        "architecture": data.get("architecture", "Unknown"),
        "sockets": data.get("socket(s)", "Unknown"),
        "cores_per_socket": data.get("core(s)_per_socket", "Unknown"),
        "threads": data.get("cpu(s)", "Unknown"),
        "max_mhz": data.get("cpu_max_mhz", "Unknown"),
        "vendor": data.get("vendor_id", "Unknown"),
    }

def parse_memory(stdout):
    lines = [line.split() for line in stdout.splitlines() if line.strip()]
    mem = next((row for row in lines if row[0] == "Mem:"), None)
    if not mem or len(mem) < 3:
        return {"error": "Could not parse memory summary."}
    total = int(mem[1])
    used = int(mem[2])
    available = int(mem[6]) if len(mem) > 6 else max(total - used, 0)
    gib = 1024 ** 3
    return {
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": available,
        "total_human": f"{total / gib:.1f} GB",
        "used_human": f"{used / gib:.1f} GB",
        "available_human": f"{available / gib:.1f} GB",
        "source": "free -b",
    }

def parse_storage(stdout):
    try:
        raw = json.loads(stdout)
    except json.JSONDecodeError:
        return {"error": "lsblk returned invalid JSON."}
    devices = []
    def walk(items):
        for item in items or []:
            if item.get("type") == "disk":
                tran = (item.get("tran") or "").lower()
                name = (item.get("name") or "").lower()
                kind = "NVMe" if tran == "nvme" or name.startswith("nvme") else (
                    "SSD" if item.get("rota") == "0" else "HDD" if item.get("rota") == "1" else "Unknown"
                )
                devices.append({
                    "name": item.get("name"),
                    "size": item.get("size"),
                    "model": item.get("model"),
                    "transport": item.get("tran"),
                    "type_estimate": kind,
                    "mountpoint": item.get("mountpoint"),
                })
            walk(item.get("children"))
    walk(raw.get("blockdevices"))
    return {
        "devices": devices,
        "summary": ", ".join(f"{d.get('name')}: {d.get('size')} {d['type_estimate']}" for d in devices) or "No physical disks detected",
        "source": "lsblk JSON",
    }

def parse_gpu(stdout):
    found = []
    for line in stdout.splitlines():
        lower = line.lower()
        if any(token in lower for token in ("vga compatible controller", "3d controller", "display controller")):
            found.append(line.split(": ", 1)[-1].strip())
    return {"devices": found, "summary": "; ".join(found) if found else "No GPU controller found in lspci output", "source": "lspci"}

def parse_memory_topology(stdout):
    blocks = re.split(r"\n\s*Memory Device\s*\n", stdout)
    modules, total_slots, max_capacity = [], 0, None
    for block in blocks[1:]:
        total_slots += 1
        size = re.search(r"^\s*Size:\s*(.+)$", block, re.MULTILINE)
        locator = re.search(r"^\s*Locator:\s*(.+)$", block, re.MULTILINE)
        if size and "no module installed" not in size.group(1).lower() and "unknown" not in size.group(1).lower():
            modules.append({"size": size.group(1).strip(), "slot": locator.group(1).strip() if locator else "Unknown"})
        if max_capacity is None:
            match = re.search(r"^\s*Maximum Capacity:\s*(.+)$", block, re.MULTILINE)
            if match:
                max_capacity = match.group(1).strip()
    return {
        "total_slots_reported": total_slots,
        "used_slots_reported": len(modules),
        "free_slots_reported": max(total_slots - len(modules), 0),
        "installed_modules": modules,
        "maximum_capacity_reported": max_capacity or "Unavailable",
        "warning": "Firmware-reported values can be missing or inaccurate; confirm laptop upgrade limits with the manufacturer.",
    }

PARSERS = {
    "get_cpu_info": parse_cpu,
    "get_memory_summary": parse_memory,
    "get_storage_info": parse_storage,
    "get_gpu_info": parse_gpu,
    "get_memory_topology": parse_memory_topology,
}
