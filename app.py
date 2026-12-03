"""The Streamlit page for choosing parts and checking a build."""

from __future__ import annotations

from html import escape
import os

import streamlit as st

from backend.lm_studio_client import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    LMStudioClient,
    LMStudioError,
)
from backend.prolog_service import PrologConnectionError, PrologService


st.set_page_config(page_title="PC Build Advisor", layout="wide")

# Same list for the sidebar and build map.
# Storage can be skipped for now, everything else needs a selection.
CATEGORIES = [
    ("cpu", "Processor (CPU)", True),
    ("motherboard", "Motherboard", True),
    ("memory", "Memory (RAM)", True),
    ("gpu", "Graphics card (GPU)", True),
    ("cooler", "CPU cooler", True),
    ("case", "Case", True),
    ("psu", "Power supply (PSU)", True),
    ("storage", "Storage (optional)", False),
]

# Match Prolog's check names to the labels and parts shown on the page.
CHECK_DETAILS = {
    "cpu_board": ("CPU ↔ motherboard", ["cpu", "motherboard"], "Socket compatibility"),
    "memory_board": ("Memory ↔ motherboard", ["memory", "motherboard"], "Memory generation"),
    "board_case": ("Motherboard ↔ case", ["motherboard", "case"], "Form factor fit"),
    "gpu_case": ("GPU ↔ case", ["gpu", "case"], "Graphics card clearance"),
    "cooler_cpu": ("Cooler ↔ CPU", ["cooler", "cpu"], "Socket support"),
    "cooler_case": ("Cooler ↔ case", ["cooler", "case"], "Cooler clearance"),
    "psu_wattage": ("PSU ↔ system", ["psu", "cpu", "gpu"], "Estimated power"),
    "storage_board": ("Storage ↔ motherboard", ["storage", "motherboard"], "Connection availability"),
}

STATUS_LABELS = {
    "compatible": "Pass",
    "sufficient": "Sufficient",
    "incompatible": "Conflict",
    "insufficient": "Insufficient",
    "unknown": "Unknown",
    "needs_verification": "Needs verification",
    "missing": "Missing selection",
    "invalid": "Invalid selection",
}


@st.cache_resource(show_spinner="Connecting to SWI-Prolog…")
def get_service() -> PrologService:
    """Keep one Prolog connection around."""
    # Streamlit reruns on widget changes, so don't reload the whole KB each time.
    return PrologService()


def component_options(service: PrologService, category: str) -> list[dict[str, str]]:
    """Sort the parts by name for the dropdown."""
    return sorted(service.list_components(category), key=lambda part: part["name"].casefold())


def result_status(result: dict) -> str:
    """Use unknown if the result has no status."""
    return str(result.get("status", "unknown"))


def status_label(result: dict) -> str:
    """Make the result readable on the page."""
    status = result_status(result)
    label = STATUS_LABELS.get(status, status.replace("_", " ").title())
    if "required_w" in result:
        label += f" · {result['required_w']} W required"
    if "component_id" in result:
        label += f" · {result['component_id']}"
    return label


def render_build_map(selection: dict[str, str | None], labels: dict, result: dict) -> None:
    """Show the parts and their check results."""
    # Quick overview here; the longer explanations go below it.
    checks_by_name = {check["name"]: check["result"] for check in result["checks"]}
    cards = []
    for category, label, _required in CATEGORIES:
        selected = selection.get(category)
        display = escape(labels.get(category, {}).get(selected, "Not selected"))
        cards.append(
            f'<div class="part"><span class="part-type">{escape(label)}</span>'
            f'<strong>{display}</strong></div>'
        )

    links = []
    for check_name, (label, categories, rule) in CHECK_DETAILS.items():
        check = checks_by_name.get(check_name)
        if check is None:
            continue
        status = result_status(check)
        css = "pass" if status in ("compatible", "sufficient") else (
            "fail" if status in ("incompatible", "insufficient", "invalid") else "unknown"
        )
        parts = " + ".join(CATEGORIES[[item[0] for item in CATEGORIES].index(cat)][1] for cat in categories)
        links.append(
            f'<div class="link {css}"><span class="link-title">{escape(label)}</span>'
            f'<span class="link-rule">{escape(rule)} · {escape(parts)}</span>'
            f'<span class="link-result">{escape(status_label(check))}</span></div>'
        )

    html = """
    <style>
      * { box-sizing: border-box; }
      body { margin: 0; font-family: Inter, ui-sans-serif, system-ui, sans-serif; color: #e8edf7; background: transparent; }
      .map { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
      .part, .link { border: 1px solid #34415a; border-radius: 10px; background: #151e2d; padding: 12px; min-height: 73px; }
      .part { display: flex; flex-direction: column; gap: 7px; }
      .part-type, .link-rule { color: #a5b3cb; font-size: 12px; }
      .part strong { font-size: 13px; line-height: 1.35; overflow-wrap: anywhere; }
      .link { position: relative; padding-left: 16px; }
      .link:before { content: ''; position: absolute; left: 0; top: 10px; bottom: 10px; width: 3px; border-radius: 4px; background: #718096; }
      .link.pass:before { background: #41c99b; } .link.fail:before { background: #fa6b75; } .link.unknown:before { background: #e8b95c; }
      .link-title, .link-rule, .link-result { display: block; }
      .link-title { font-size: 13px; font-weight: 650; }
      .link-rule { margin-top: 4px; }
      .link-result { margin-top: 7px; font-size: 12px; font-weight: 600; }
      .section { grid-column: 1 / -1; margin: 8px 0 0; color: #d4deef; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; }
      @media (max-width: 750px) { .map { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    </style>
    <div class="map"><div class="section">Selected components</div>
    """ + "".join(cards) + '<div class="section">Prolog compatibility relationships</div>' + "".join(links) + "</div>"
    st.html(html)


def find_replacements(
    service: PrologService, selection: dict[str, str | None], result: dict
) -> dict[str, list[dict]]:
    """Try other parts that fix a check without breaking the passing ones."""
    passing = {"compatible", "sufficient"}
    conflicts = {"incompatible", "insufficient", "invalid"}
    original = {check["name"]: result_status(check["result"]) for check in result["checks"]}
    originally_passing = {name for name, status in original.items() if status in passing}
    affected_categories = {
        category
        for name, status in original.items()
        if status not in passing and name in CHECK_DETAILS
        for category in CHECK_DETAILS[name][1]
    }

    suggestions: dict[str, list[dict]] = {}
    for category, _, _ in CATEGORIES:
        current = selection.get(category)
        if category not in affected_categories or not current:
            continue
        options = []
        for candidate in component_options(service, category):
            if candidate["id"] == current:
                continue
            trial = {**selection, category: candidate["id"]}
            trial_result = service.check_build(**trial)
            trial_checks = {
                check["name"]: result_status(check["result"])
                for check in trial_result["checks"]
            }
            if any(trial_checks.get(name) not in passing for name in originally_passing):
                continue
            if any(
                status in conflicts and original.get(name) not in conflicts
                for name, status in trial_checks.items()
            ):
                continue
            resolved = [
                CHECK_DETAILS[name][0]
                for name, status in original.items()
                if name in CHECK_DETAILS and status not in passing and trial_checks.get(name) in passing
            ]
            if resolved:
                options.append({
                    **candidate,
                    "resolved": resolved,
                    "full_build_passes": trial_result["verdict"] == "compatible",
                })
        if options:
            # Ties stay in name order since the list was already sorted.
            options.sort(
                key=lambda part: (part["full_build_passes"], len(part["resolved"])),
                reverse=True,
            )
            suggestions[category] = options
    return suggestions


def make_chat_context(selection: dict[str, str | None], labels: dict, result: dict) -> dict:
    """Give chat the build that was actually checked."""
    return {
        "verdict": result["verdict"],
        "selected_components": {
            category: labels.get(category, {}).get(component_id)
            if component_id
            else None
            for category, component_id in selection.items()
        },
        "checks": [
            {
                "name": check["name"],
                "description": CHECK_DETAILS.get(
                    check["name"], (check["name"].replace("_", " "), [], "")
                )[0],
                "result": check["result"],
            }
            for check in result["checks"]
        ],
    }


st.title("PC Build Advisor")
st.caption("Choose parts, then let the Prolog knowledge base check whether they work together.")

# Show setup help if Prolog won't load.
try:
    service = get_service()
    catalog = {category: component_options(service, category) for category, _, _ in CATEGORIES}
except (PrologConnectionError, OSError, RuntimeError) as exc:
    st.error("Could not start the Prolog knowledge base. Install SWI-Prolog and the Python requirements, then restart the app.")
    with st.expander("Connection details"):
        st.code(str(exc))
    st.stop()

with st.sidebar:
    # Prolog gets the IDs, the dropdowns show the product names.
    st.header("Build components")
    st.caption("Required components are marked with *.")
    selected: dict[str, str | None] = {}
    labels = {}
    for category, label, required in CATEGORIES:
        options = catalog[category]
        labels[category] = {part["id"]: part["name"] for part in options}
        chosen = st.selectbox(
            f"{label}{' *' if required else ''}",
            options=[None] + [part["id"] for part in options],
            format_func=lambda part_id, names=labels[category]: "— Select —" if part_id is None else names[part_id],
            key=f"component_{category}",
        )
        selected[category] = chosen
    check_clicked = st.button("Check build", type="primary", use_container_width=True)

build_check_error = None
if check_clicked:
    try:
        with st.spinner("Checking compatibility rules…"):
            checked_result = service.check_build(**selected)
            st.session_state["build_result"] = checked_result
            st.session_state["build_selection"] = selected.copy()
            st.session_state.pop("replacement_suggestions", None)
            # New checked build, so clear the chat about the old one.
            st.session_state["qwen_chat_history"] = []
    except (PrologConnectionError, ValueError, RuntimeError) as exc:
        build_check_error = f"The build could not be checked: {exc}"

result = st.session_state.get("build_result")
selection = st.session_state.get("build_selection")
build_tab, chat_tab = st.tabs(["Build checker", "AI chat"])

with build_tab:
    if build_check_error:
        st.error(build_check_error)

    if result is None:
        # Nothing checked yet, just show the starting instructions.
        st.info("Select your components in the sidebar and choose **Check build** to see compatibility results.")
        st.markdown("### What the advisor checks")
        st.markdown("CPU and motherboard sockets · memory type · motherboard and case fit · GPU and cooler clearances · cooler socket support · PSU capacity · storage connection")
        st.caption("Compatibility is decided by explicit Prolog rules. Missing catalog specifications are reported as unresolved.")
    else:
        verdict = result["verdict"]
        verdict_config = {
            "compatible": ("Build is compatible", "success"),
            "incompatible": ("Compatibility issues found", "error"),
            "incomplete": ("Build is incomplete", "warning"),
            "needs_verification": ("Some checks need verification", "warning"),
        }
        title, level = verdict_config.get(verdict, (verdict.replace("_", " ").title(), "info"))
        getattr(st, level)(title)

        st.subheader("Build map")
        render_build_map(selection, labels, result)

        st.subheader("Check results")
        for check in result["checks"]:
            name = check["name"]
            detail = CHECK_DETAILS.get(name, (name.replace("_", " ").title(), [], "Prolog rule"))
            result_value = check["result"]
            status = result_status(result_value)
            icon = "✅" if status in ("compatible", "sufficient") else "❌" if status in ("incompatible", "insufficient", "invalid") else "⚠️"
            with st.expander(f"{icon} {detail[0]} — {status_label(result_value)}", expanded=status in {"incompatible", "unknown", "needs_verification", "missing"}):
                st.write(f"**Rule:** {detail[2]}")
                if detail[1]:
                    related = [f"{category}: {labels.get(category, {}).get(selection.get(category), 'not selected')}" for category in detail[1]]
                    st.write("**Parts considered:** " + " · ".join(related))
                if status in {"unknown", "needs_verification"}:
                    st.write("The catalog does not contain enough verified specifications to decide this check.")
                elif status == "missing":
                    st.write("Select this required component to run the corresponding compatibility checks.")
                elif status == "compatible":
                    st.write("The selected parts satisfy the recorded Prolog rule.")
                elif status == "sufficient":
                    st.write("The selected power supply meets the estimated system requirement.")
                elif status in {"incompatible", "insufficient"}:
                    st.write("The selected parts do not satisfy this Prolog rule. See the rule and selected parts above.")
                st.json(result_value)

        if verdict not in {"compatible", "incomplete"}:
            # Only search on click since this rechecks a bunch of full builds.
            if st.button("Find replacement options", key="find_replacements"):
                try:
                    with st.spinner("Checking catalog alternatives against the full build…"):
                        st.session_state["replacement_suggestions"] = find_replacements(service, selection, result)
                except (PrologConnectionError, ValueError, RuntimeError) as exc:
                    st.error(f"Could not check replacements: {exc}")
            suggestions = st.session_state.get("replacement_suggestions")
            if suggestions is not None:
                st.subheader("Replacement options")
                if not suggestions:
                    st.info("No single swap in the catalog resolves a check while preserving the checks that pass.")
                for category, parts in suggestions.items():
                    label = category.replace("_", " ").title()
                    with st.expander(f"{label} ({len(parts)})", expanded=True):
                        for part in parts:
                            fixed = ", ".join(part["resolved"])
                            outcome = (
                                "Full build passes."
                                if part["full_build_passes"]
                                else "Other checks still need attention."
                            )
                            st.write(f"**{part['name']}** · Resolves {fixed}. {outcome}")

        with st.expander("How this check ran"):
            st.markdown(
                "1. The UI sends selected component IDs to the Python `PrologService`.\n"
                "2. Python validates IDs and calls `full_build_check` in `knowledge_base.pl`.\n"
                "3. Prolog returns one result per compatibility rule and an overall verdict.\n"
                "4. The AI chat can explain these results but cannot alter them."
            )
            st.code("Streamlit UI  →  Python PrologService  →  SWI-Prolog rules + catalog", language="text")

with chat_tab:
    st.subheader("Ask about your checked build")
    st.caption("Qwen explains Prolog results; the compatibility verdict always comes from Prolog.")

    with st.expander("LM Studio connection settings"):
        base_url = st.text_input(
            "LM Studio API base URL",
            value=os.getenv("LM_STUDIO_BASE_URL", DEFAULT_BASE_URL),
            key="lm_studio_base_url",
        )
        model_id = st.text_input(
            "Model ID",
            value=os.getenv("LM_STUDIO_MODEL", DEFAULT_MODEL),
            key="lm_studio_model",
            help="Use the model ID shown by LM Studio. Your loaded model is qwen/qwen3.5-9b.",
        )
        if st.button("Test LM Studio connection", key="test_lm_studio"):
            try:
                with st.spinner("Checking LM Studio and its available models…"):
                    available_models = LMStudioClient(
                        base_url=base_url,
                        model=model_id,
                    ).list_models()
                if model_id in available_models:
                    st.success(f"Connected. LM Studio reports model `{model_id}`.")
                elif available_models:
                    st.warning(
                        "Connected, but that model ID was not returned. Models from "
                        "LM Studio: " + ", ".join(available_models)
                    )
                else:
                    st.warning("Connected to LM Studio, but it returned no available models.")
            except LMStudioError as exc:
                st.error(str(exc))

    if result is None:
        st.info("Check a build first. The AI chat will use that build's Prolog results as context.")
    else:
        chat_history = st.session_state.setdefault("qwen_chat_history", [])
        chat_feedback = None
        if st.button("Clear conversation", key="clear_qwen_chat"):
            chat_history = []
            st.session_state["qwen_chat_history"] = chat_history
            chat_feedback = "Conversation cleared."

        message_container = st.container()
        with st.form("qwen_chat_form", clear_on_submit=True):
            prompt = st.text_input(
                "Your question",
                placeholder="Why did this build fail the memory check?",
                key="chat_prompt",
            )
            submitted = st.form_submit_button("Send", type="primary")

        chat_error = None
        if submitted:
            if not prompt.strip():
                chat_error = "Type a question before choosing Send."
            else:
                chat_history.append({"role": "user", "content": prompt.strip()})
                try:
                    client = LMStudioClient(base_url=base_url, model=model_id)
                    context = make_chat_context(selection, labels, result)
                    with st.spinner("Qwen is responding…"):
                        answer = client.reply(context, chat_history)
                    chat_history.append({"role": "assistant", "content": answer})
                    st.session_state["qwen_chat_history"] = chat_history
                except LMStudioError as exc:
                    st.session_state["qwen_chat_history"] = chat_history
                    chat_error = str(exc)

        if chat_feedback:
            st.success(chat_feedback)
        if chat_error:
            st.error(chat_error)
            st.caption("Check the connection settings and confirm the configured model is loaded in LM Studio.")

        with message_container:
            if not chat_history:
                st.caption("Ask a question about the latest checked build to start the conversation.")
            for message in chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
