"""Safe, fixed-command execution. The model can select tool IDs, never shell strings."""
import shutil
import subprocess
from typing import Dict, Any

# Each entry is a fixed executable plus fixed arguments. No user/model input is interpolated.
COMMANDS = {
    "get_cpu_info": ("lscpu", []),
    "get_memory_summary": ("free", ["-b"]),
    "get_storage_info": ("lsblk", ["-J", "-o", "NAME,SIZE,TYPE,MOUNTPOINT,MODEL,ROTA,TRAN,FSTYPE"]),
    "get_gpu_info": ("lspci", ["-nn"]),
    # Optional, unprivileged attempt only. No sudo invocation and no password prompt.
    "get_memory_topology": ("dmidecode", ["-t", "memory"]),
}

def available_tools():
    return {name: shutil.which(binary) is not None for name, (binary, _) in COMMANDS.items()}

def run_tool(tool_name: str) -> Dict[str, Any]:
    if tool_name not in COMMANDS:
        return {"ok": False, "error": "Tool is not allow-listed."}

    binary, args = COMMANDS[tool_name]
    executable = shutil.which(binary)
    if not executable:
        return {"ok": False, "error": f"Required utility '{binary}' is not installed."}

    try:
        completed = subprocess.run(
            [executable, *args],
            shell=False,
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C"},
        )
        if completed.returncode != 0:
            message = (completed.stderr or "Command returned a non-zero exit status.").strip()
            if tool_name == "get_memory_topology" and ("permission" in message.lower() or "root" in message.lower()):
                message = "Firmware memory details require elevated permission; this assistant does not request root access."
            return {"ok": False, "error": message[:400]}
        return {"ok": True, "stdout": completed.stdout[:20000]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Inspection timed out after 6 seconds."}
    except OSError as exc:
        return {"ok": False, "error": f"Could not execute utility: {exc}"}
