import platform
import streamlit as st

from core.agent import answer_question
from core.hardware import collect_hardware, get_system_status

st.set_page_config(
    page_title="HardwareMind AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0b1020; color: #e8edf8; }
[data-testid="stSidebar"] { background: #111a2e; border-right: 1px solid #263451; }
.hero {
  padding: 28px 30px; border-radius: 20px; margin-bottom: 20px;
  background: linear-gradient(115deg,#172c4b 0%,#16203a 55%,#25204b 100%);
  border: 1px solid #34486d;
}
.hero h1 { font-family:'Space Grotesk',sans-serif; font-size:2.25rem; margin:0; color:#f4f7ff; }
.hero p { color:#b8c6df; margin:8px 0 0 0; font-size:1.02rem; }
.kpi { background:#121d33; border:1px solid #263957; border-radius:14px; padding:15px 17px; min-height:104px; }
.kpi-label { color:#93a7c7; font-size:.82rem; }
.kpi-value { color:#f5f8ff; font-family:'Space Grotesk',sans-serif; font-size:1.55rem; font-weight:700; margin-top:5px; }
.kpi-note { color:#92a4c0; font-size:.76rem; margin-top:3px; }
div[data-testid="stChatMessage"] { background:#121d33; border:1px solid #263957; border-radius:14px; padding:12px; }
div.stButton > button { border-radius:10px; border:1px solid #3d5b89; }
.small-muted { color:#91a4c2; font-size:.84rem; }
.pill { display:inline-block; border:1px solid #35547e; background:#142a43; color:#a8d9ff; border-radius:99px; padding:4px 10px; font-size:.78rem; margin-right:6px; }
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "hardware_cache" not in st.session_state:
    st.session_state.hardware_cache = {}

is_linux = platform.system() == "Linux"
ollama_url = st.sidebar.text_input("Ollama URL", value="http://localhost:11434", help="Local Ollama server address.")
model = st.sidebar.text_input("Ollama model", value="qwen2.5:3b", help="Pull this model with: ollama pull qwen2.5:3b")
use_ollama = st.sidebar.toggle("Use local Ollama AI", value=True)
demo_mode = st.sidebar.toggle("Preview with sample hardware", value=True,
                              help="ON = illustrative sample data. Turn OFF only when running this app locally on the Linux laptop you want to inspect.")
if st.sidebar.button("Refresh hardware data", use_container_width=True):
    st.session_state.hardware_cache = {}
    st.session_state.messages = []
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("**Privacy & safety**")
st.sidebar.caption("Hardware commands are fixed and allow-listed. No arbitrary shell commands are accepted. Ollama runs locally; prompts are sent to your configured local Ollama server.")
st.sidebar.markdown("[Project documentation](https://github.com/) · [Ollama](https://ollama.com/)")

st.markdown("""
<div class="hero">
  <div class="pill">LOCAL-FIRST AI</div><div class="pill">READ-ONLY INSPECTION</div><div class="pill">TOOL-CALLING</div>
  <h1>🧠 HardwareMind AI</h1>
  <p>Your laptop's hardware, explained in plain language — using verified system data, not guesses.</p>
</div>
""", unsafe_allow_html=True)

status = get_system_status()
if demo_mode:
    st.info("Preview mode is ON. The displayed specifications are illustrative sample data, not measurements from this device.")
elif not is_linux:
    st.warning("Live hardware inspection requires Linux. Switch on Preview with sample hardware to explore the interface, or run this project on your Linux laptop/WSL with the required utilities.")
else:
    st.success(f"Linux host detected · {platform.release()} · Live inspection is available.")

# Summary cards
if demo_mode:
    cards = [
        ("CPU", "Intel Core i7", "Illustrative sample"),
        ("MEMORY", "16 GB", "Illustrative sample"),
        ("STORAGE", "NVMe SSD", "Illustrative sample"),
        ("GPU", "Intel Graphics", "Illustrative sample"),
    ]
elif is_linux:
    data = collect_hardware(["get_cpu_info", "get_memory_summary", "get_storage_info", "get_gpu_info"],
                            cache=st.session_state.hardware_cache)
    cpu = data.get("get_cpu_info", {}).get("model_name", "Not detected")
    mem = data.get("get_memory_summary", {}).get("total_human", "Unavailable")
    disks = data.get("get_storage_info", {}).get("summary", "Not detected")
    gpus = data.get("get_gpu_info", {}).get("summary", "Not detected")
    cards = [("CPU", cpu, "Live system data"), ("MEMORY", mem, "Live system data"),
             ("STORAGE", disks, "Live system data"), ("GPU", gpus, "Live system data")]
else:
    cards = [("CPU", "Linux required", "Live inspection unavailable"),
             ("MEMORY", "Linux required", "Live inspection unavailable"),
             ("STORAGE", "Linux required", "Live inspection unavailable"),
             ("GPU", "Linux required", "Live inspection unavailable")]

cols = st.columns(4)
for col, (label, value, note) in zip(cols, cards):
    with col:
        st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

st.markdown("### Ask your hardware assistant")
st.markdown('<div class="small-muted">Try a suggested question or type your own. The assistant selects only approved inspection tools.</div>', unsafe_allow_html=True)

suggestions = [
    "How much RAM do I have?",
    "Tell me about my CPU",
    "Is my SSD NVMe?",
    "What graphics hardware do I have?",
    "Can I upgrade my RAM?",
]
suggest_cols = st.columns(len(suggestions))
for i, (col, question) in enumerate(zip(suggest_cols, suggestions)):
    with col:
        if st.button(question, key=f"suggest_{i}", use_container_width=True):
            st.session_state.pending_question = question

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("tools"):
            with st.expander("Inspection details"):
                for tool_name, result in msg["tools"].items():
                    st.markdown(f"**{tool_name}**")
                    st.json(result)

prompt = st.chat_input("Ask about your RAM, CPU, GPU, storage or upgrade options…")
if not prompt and st.session_state.get("pending_question"):
    prompt = st.session_state.pop("pending_question")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Inspecting verified hardware information…"):
            result = answer_question(
                question=prompt,
                history=st.session_state.messages[:-1],
                use_ollama=use_ollama,
                ollama_url=ollama_url,
                model=model,
                demo_mode=demo_mode,
                cache=st.session_state.hardware_cache,
            )
        st.markdown(result["answer"])
        if result.get("tools"):
            with st.expander("See what the assistant inspected"):
                for tool_name, tool_result in result["tools"].items():
                    st.markdown(f"**{tool_name}**")
                    st.json(tool_result)
        if result.get("notice"):
            st.caption(result["notice"])
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "tools": result.get("tools", {}),
    })

st.markdown("---")
st.markdown('<div class="small-muted">HardwareMind AI · Built with Python, Streamlit and optional local Ollama · No arbitrary command execution</div>', unsafe_allow_html=True)
