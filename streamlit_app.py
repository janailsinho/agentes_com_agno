import json
import os
from urllib.parse import quote
from uuid import uuid4

import httpx
import streamlit as st

DEFAULT_API_URL = os.getenv("AGENT_OS_URL", "https://agentes-com-agno.onrender.com").rstrip("/")

FALLBACK_AGENTS = [
    {"id": "especialista-em-carros-elétricos-(rag)", "name": "Especialista em Carros Elétricos (RAG)"},
    {"id": "pesquisador-web", "name": "Pesquisador Web"},
    {"id": "analista-financeiro", "name": "Analista Financeiro"},
    {"id": "pesquisador-clima-(tools-próprias)", "name": "Pesquisador Clima (Tools Próprias)"},
    {"id": "assistente-com-memória", "name": "Assistente com Memória"},
]

st.set_page_config(
    page_title="Agentes com Agno — Chat",
    page_icon="🤖",
    layout="centered",
)


@st.cache_data(ttl=60, show_spinner=False)
def fetch_agents(api_url: str, security_key: str) -> tuple[list[dict], bool]:
    headers = {"Authorization": f"Bearer {security_key}"} if security_key else {}
    try:
        resp = httpx.get(f"{api_url}/config", headers=headers, timeout=15)
        resp.raise_for_status()
        agents = resp.json().get("agents", [])
        if agents:
            return agents, True
    except Exception:
        pass
    return FALLBACK_AGENTS, False


def init_state() -> None:
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "selected_agent_id" not in st.session_state:
        st.session_state.selected_agent_id = None


init_state()

# Sidebar de configurações
with st.sidebar:
    st.header("Configurações")
    api_url = st.text_input("URL da API (Render / Local)", value=DEFAULT_API_URL).rstrip("/")
    security_key = st.text_input(
        "OS Security Key (opcional)",
        value=os.getenv("OS_SECURITY_KEY", ""),
        type="password",
    )

    agents, is_online = fetch_agents(api_url, security_key)
    status_label = "🟢 Online" if is_online else "🟡 Reconectando (Render Free pode estar acordando)"
    st.caption(f"Status da API: {status_label}")

    agent_names = [a["name"] for a in agents]
    default_idx = 0
    for idx, a in enumerate(agents):
        if "rag" in a["id"].lower() or "carros" in a["id"].lower():
            default_idx = idx
            break

    selected_name = st.selectbox("Agente", options=agent_names, index=default_idx)
    selected_agent = next(a for a in agents if a["name"] == selected_name)

    # Limpa histórico visual ao trocar de agente
    if st.session_state.selected_agent_id != selected_agent["id"]:
        st.session_state.selected_agent_id = selected_agent["id"]
        st.session_state.session_id = str(uuid4())
        st.session_state.messages = []

    user_id = st.text_input("User ID (para Memória)", value="janailson")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("+ Nova conversa", use_container_width=True):
            st.session_state.session_id = str(uuid4())
            st.session_state.messages = []
            st.rerun()
    with col2:
        if st.button("Atualizar API", use_container_width=True):
            fetch_agents.clear()
            st.rerun()

    st.divider()
    st.caption(f"Sessão: `{st.session_state.session_id[:8]}...`")

# Cabeçalho principal
st.title(f"Agent Chat — {selected_agent['name']}")

# Renderiza histórico da conversa atual
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        for tc in msg.get("tool_calls", []):
            with st.expander(f"Ferramenta: {tc['name']}", expanded=False):
                st.json(tc["args"])
        if msg.get("content"):
            st.markdown(msg["content"])

# Input do chat
if prompt := st.chat_input("Digite sua mensagem..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        tools_container = st.container()
        text_placeholder = st.empty()

        full_response = ""
        recorded_tools: list[dict] = []
        active_statuses: dict[str, object] = {}

        encoded_id = quote(selected_agent["id"], safe="")
        run_url = f"{api_url}/agents/{encoded_id}/runs"
        headers = {"Authorization": f"Bearer {security_key}"} if security_key else {}
        form_data = {
            "message": prompt,
            "stream": "true",
            "session_id": st.session_state.session_id,
        }
        if user_id.strip():
            form_data["user_id"] = user_id.strip()

        try:
            with httpx.stream("POST", run_url, data=form_data, headers=headers, timeout=120) as response:
                if response.status_code != 200:
                    error_body = response.read().decode("utf-8", errors="replace")
                    st.error(f"Erro {response.status_code} na API: {error_body}")
                else:
                    current_event = None
                    for line in response.iter_lines():
                        if not line:
                            continue
                        if line.startswith("event:"):
                            current_event = line.split(":", 1)[1].strip()
                            continue
                        if not line.startswith("data:"):
                            continue

                        raw_data = line.split(":", 1)[1].strip()
                        try:
                            payload = json.loads(raw_data)
                        except json.JSONDecodeError:
                            continue

                        event_type = payload.get("event") or current_event

                        if event_type == "ToolCallStarted":
                            tool = payload.get("tool") or {}
                            tool_name = tool.get("tool_name", "ferramenta")
                            tool_args = tool.get("tool_args", {})
                            call_id = tool.get("tool_call_id") or f"{tool_name}-{len(recorded_tools)}"

                            recorded_tools.append({"name": tool_name, "args": tool_args})
                            with tools_container:
                                status_box = st.status(f"Executando {tool_name}...", expanded=True)
                                with status_box:
                                    st.json(tool_args)
                                active_statuses[call_id] = (status_box, tool_name)

                        elif event_type == "ToolCallCompleted":
                            tool = payload.get("tool") or {}
                            call_id = tool.get("tool_call_id")
                            if call_id and call_id in active_statuses:
                                status_box, tool_name = active_statuses[call_id]
                                status_box.update(label=f"{tool_name} concluída", state="complete", expanded=False)

                        elif event_type == "RunContent":
                            chunk = payload.get("content")
                            if isinstance(chunk, str):
                                full_response += chunk
                                text_placeholder.markdown(full_response + "▌")

                        elif event_type == "RunError":
                            err = payload.get("content") or payload.get("error") or str(payload)
                            st.error(f"Erro do agente: {err}")

                    # Fecha eventuais status ainda abertos
                    for status_box, tool_name in active_statuses.values():
                        status_box.update(label=f"{tool_name} concluída", state="complete", expanded=False)

                    text_placeholder.markdown(full_response)
        except Exception as exc:
            st.error(f"Não foi possível conectar à API ({run_url}): {exc}")

        if full_response or recorded_tools:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": full_response,
                    "tool_calls": recorded_tools,
                }
            )
