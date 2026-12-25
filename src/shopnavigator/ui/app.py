"""Streamlit UI for ShopNavigator (v0.2).

    streamlit run app.py

Flow: connect the WebShop checkout → pick a goal (by index or by typing a sentence) → review / edit
its constraint checklist → run the agent → inspect the evidence → confirm the simulated purchase →
replay the run.

A custom sentence is parsed by ``parse_goal``: budget and labelled options are extracted; product
type and required attributes are still typed in the editable checklist (parser part 2 will fill
them automatically).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

DEFAULT_GOAL_INDEX = 327


def _src_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def _default_home() -> str:
    return os.environ.get("SHOPNAV_WEBSHOP_HOME", "~/webshop")


def connect(webshop_home: str):
    """Create a Store over a fresh WebShop text environment. Returns ``(store, error_message)``."""
    src = str(_src_dir())
    if src not in sys.path:
        sys.path.insert(0, src)

    from shopnavigator.simulator.store import Store
    from shopnavigator.simulator.webshop_compat import install, missing_runtime

    home = Path(webshop_home).expanduser().resolve()
    if not (home / "web_agent_site").is_dir():
        return None, f"{home} does not look like a WebShop checkout"
    if str(home) not in sys.path:
        sys.path.insert(0, str(home))
    install()
    missing = missing_runtime()
    if missing:
        return None, (
            "missing runtime modules: " + ", ".join(missing) + " — run inside the webshop conda env"
        )
    from web_agent_site.envs import WebAgentTextEnv

    env = WebAgentTextEnv(observation_mode="text", num_products=1000)
    return Store(env), None


def _attribute_items(text: str) -> list[str]:
    """Split the attributes box into clean items.

    One per line, but "a / b" on one line and a trailing " /" are tolerated so a copied list keeps
    working (the slash is only a separator in the docs, not part of the attribute).
    """
    items: list[str] = []
    for line in text.splitlines():
        for part in line.split(" / "):
            cleaned = part.strip().strip("/").strip()
            if cleaned:
                items.append(cleaned)
    return items


def _comparison_rows(result: dict, goal: dict) -> tuple[list[str], list[dict]]:
    """Build the candidate-comparison matrix (one row per candidate the agent checked)."""
    constraints = [f"attribute:{item}" for item in goal.get("attributes") or []]
    constraints += [
        f"option:{key}={value}" for key, value in (goal.get("goal_options") or {}).items()
    ]
    constraints.append("price")

    rows: list[dict] = []
    verdict = result.get("verdict") or {}
    if verdict and result.get("product"):
        status_by_name = {
            check.get("constraint"): bool(check.get("ok"))
            for check in verdict.get("checks") or []
        }
        row = {"candidate": result.get("product"), "title": result.get("title", "")}
        for name in constraints:
            row[name] = "✓" if status_by_name.get(name) else ("✗" if name in status_by_name else "")
        row["status"] = "pending" if result.get("pending") else "selected"
        rows.append(row)
    for item in result.get("rejected") or []:
        unmet = set(item.get("unmet") or [])
        row = {"candidate": item.get("asin"), "title": item.get("title", "")}
        for name in constraints:
            row[name] = "✗" if name in unmet else "✓"
        row["status"] = "rejected"
        rows.append(row)
    return constraints, rows


def _final_from(result: dict, goal: dict) -> dict:
    """Final UI judgement: upstream reward for a WebShop goal, checklist verdict for custom text."""
    reward = float(result.get("reward") or 0.0)
    custom = goal.get("source") == "text"
    verdict = result.get("verdict")
    success = bool((verdict or {}).get("ok")) if custom else reward >= 0.999
    return {
        "success": success,
        "reward": reward,
        "done": bool(result.get("done")),
        "reward_info": result.get("reward_info"),
        "product": result.get("product"),
        "custom": custom,
        "verified": bool(verdict),
    }


def render() -> None:
    import streamlit as st

    from shopnavigator.agent.goal_source import goal_from_text
    from shopnavigator.agent.policy import ConstraintAwarePolicy, ReactivePolicy
    from shopnavigator.config import load_settings
    from shopnavigator.tracing import replay

    settings = load_settings()

    st.set_page_config(page_title="ShopNavigator", layout="wide")
    st.title("ShopNavigator")
    st.caption("Autonomous shopping agent in a simulated storefront — Topic 5, DSC 120C")

    state = st.session_state
    for key, value in {
        "store": None,
        "error": None,
        "goal_index": DEFAULT_GOAL_INDEX,
        "goal": None,
        "goal_id": 0,
        "result": None,
        "final": None,
    }.items():
        if key not in state:
            state[key] = value

    with st.sidebar:
        st.header("Environment")
        home = st.text_input("WebShop checkout", value=_default_home())
        if st.button("Connect", type="primary"):
            with st.spinner("loading the 1,000-product store …"):
                store, error = connect(home)
            state["store"], state["error"] = store, error
            state["goal"] = state["result"] = state["final"] = None
        if state["store"] is not None:
            st.success("connected")
        if state["error"]:
            st.error(state["error"])
        st.divider()
        st.caption(
            "Set SHOPNAV_WEBSHOP_HOME once to skip the path field. "
            "The store runs upstream WebShop in text mode."
        )
        st.caption(
            f"Caps from configs/default.yaml: max_steps={settings.max_steps}, "
            f"timeout={settings.timeout_seconds:g}s"
        )

    store = state["store"]
    if store is None:
        st.info("1. Connect the WebShop environment from the sidebar.")
        return

    st.subheader("1 · Goal")
    source = st.radio(
        "Goal source",
        ["WebShop goal (index)", "Custom text"],
        horizontal=True,
        key="goal_source",
    )
    if source == "WebShop goal (index)":
        col_index, col_text = st.columns([1, 3])
        with col_index:
            current_index = state["goal_index"]
            index = st.number_input(
                "Goal index (0–6,909)",
                min_value=0,
                max_value=6909,
                value=int(current_index if current_index is not None else DEFAULT_GOAL_INDEX),
                step=1,
            )
            if st.button("Load goal"):
                with st.spinner("resetting the store …"):
                    store.reset(goal_index=int(index))
                    loaded = store.goal()
                loaded["source"] = "index"
                state["goal"] = loaded
                state["goal_index"] = int(index)
                state["goal_id"] = int(state.get("goal_id", 0)) + 1
                state["result"] = state["final"] = None
        with col_text:
            if state["goal"] and state["goal"].get("source") == "index":
                st.markdown(
                    f"**Instruction** — {state['goal'].get('instruction_text', '')}"
                )
                st.caption(f"query: {state['goal'].get('query', '')}")
            else:
                st.caption("Pick a goal index and press **Load goal**.")
    else:
        text = st.text_area(
            "Describe what you want to buy",
            height=90,
            key="custom_goal_text",
            placeholder="Find me ... with color: ... and price lower than 50.00 dollars",
        )
        if st.button("Parse goal"):
            if not text.strip():
                st.warning("Type a goal sentence first.")
            else:
                state["goal"] = goal_from_text(text)
                state["goal_index"] = None
                state["goal_id"] = int(state.get("goal_id", 0)) + 1
                state["result"] = state["final"] = None
        if state["goal"] and state["goal"].get("source") == "text":
            st.markdown(f"**Instruction** — {state['goal'].get('instruction_text', '')}")
            st.caption(
                "Parsed with `parse_goal`: budget and labelled options come from the sentence; "
                "product type and required attributes are entered in the checklist below."
            )
            if state["goal"].get("description"):
                st.caption(f"description: {state['goal']['description']}")
        else:
            st.caption("Type a goal sentence and press **Parse goal**.")

    expected_source = "text" if source == "Custom text" else "index"
    goal = state["goal"]
    if not goal or goal.get("source") != expected_source:
        goal = None
    if goal is None:
        return

    st.subheader("2 · Constraint checklist (editable)")
    st.caption("These are the hard constraints the agent verifies on every candidate page.")
    goal_id = int(state.get("goal_id", 0))
    query = None
    if goal.get("source") == "text":
        query = st.text_input(
            "Product type / search words",
            value=str(goal.get("query") or ""),
            key=f"query_{goal_id}",
        )
    col_a, col_o, col_p = st.columns([2, 2, 1])
    with col_a:
        attributes = st.text_area(
            "Required attributes — one per line",
            value="\n".join(goal.get("attributes") or []),
            height=130,
            key=f"attrs_{goal_id}",
        )
    with col_o:
        options = st.text_area(
            "Required options — key=value per line",
            value="\n".join(f"{k}={v}" for k, v in (goal.get("goal_options") or {}).items()),
            height=130,
            key=f"opts_{goal_id}",
        )
    with col_p:
        budget = st.number_input(
            "Budget (USD) — 0 = no cap",
            min_value=0.0,
            max_value=1000000.0,
            value=float(goal.get("price_upper") or 0.0),
            step=1.0,
            key=f"budget_{goal_id}",
        )
    if goal.get("source") == "text" and goal.get("missing"):
        st.caption("Parser could not find: " + ", ".join(goal["missing"]))
    st.caption("Edits take effect after you press **Apply checklist**.")
    if st.button("Apply checklist"):
        parsed: dict[str, str] = {}
        for line in options.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                parsed[key.strip()] = value.strip()
        updated = dict(goal)
        updated["attributes"] = _attribute_items(attributes)
        updated["goal_options"] = parsed
        updated["price_upper"] = float(budget)
        if query is not None:
            updated["query"] = query.strip()
        state["goal"] = updated
        state["result"] = state["final"] = None
        st.success("checklist updated — the next run uses it")

    st.subheader("3 · Run")
    col_policy, col_confirm = st.columns([2, 3])
    policies = ["constraint_aware", "reactive"]
    with col_policy:
        policy_name = st.radio(
            "Policy",
            policies,
            index=policies.index(settings.policy),
            horizontal=True,
        )
    with col_confirm:
        confirm = st.checkbox("Ask before the simulated purchase", value=True)

    if st.button("Run agent", type="primary"):
        custom = goal.get("source") == "text"
        if custom and not (str(goal.get("query") or "").strip() or goal.get("attributes")):
            st.warning(
                "For a custom goal, fill in a product type (search words) or at least "
                "one required attribute before running."
            )
        else:
            with st.spinner("running …"):
                if custom:
                    store.reset()
                else:
                    store.reset(goal_index=int(state["goal_index"]))
                policy = (
                    ReactivePolicy()
                    if policy_name == "reactive"
                    else ConstraintAwarePolicy(
                        max_steps=settings.max_steps,
                        timeout_seconds=settings.timeout_seconds,
                        confirm_before_buy=confirm,
                    )
                )
                result = policy.run(store, goal)
            result["task"] = None if custom else int(state["goal_index"])
            result["source"] = "text" if custom else "index"
            state["result"] = result
            state["final"] = None
            if not result.get("pending"):
                state["final"] = _final_from(result, goal)

    result = state["result"]
    if result:
        st.subheader("4 · Evidence")
        if result.get("pending"):
            st.info(
                "A candidate satisfies the checklist. "
                "Review it and confirm the simulated purchase."
            )
            product = store.snapshot().product or {}
            st.markdown(
                f"**Selected** `{result.get('product')}` — {product.get('Title', '')}  \n"
                f"price: {product.get('Price', '?')}"
            )
            if st.button("Confirm simulated purchase"):
                snap = store.add_to_cart()
                confirmed = {
                    **result,
                    "reward": snap.reward,
                    "done": snap.done,
                    "reward_info": store.reward_info(),
                    "product": snap.asin,
                }
                final = _final_from(confirmed, state["goal"])
                steps = list(result.get("steps", [])) + [
                    {"action": "add_to_cart", "invalid": snap.invalid}
                ]
                state["final"] = final
                state["result"] = {**confirmed, **final, "steps": steps, "pending": False}
        else:
            if result.get("source") == "text":
                stopped = result.get("stopped")
                st.write(f"custom goal · stopped={stopped}" if stopped else "custom goal")
            else:
                st.write(
                    f"success={result.get('success')}  reward={result.get('reward')}  "
                    f"stopped={result.get('stopped', '')}"
                )

        _, comparison = _comparison_rows(result, state["goal"])
        if comparison:
            st.markdown("**Candidate comparison**")
            st.dataframe(comparison, width="stretch")

        steps = result.get("steps", [])
        if steps:
            rows = [
                {
                    "#": position,
                    "action": step.get("action"),
                    "arg": step.get("arg", ""),
                    "invalid": bool(step.get("invalid")),
                    "candidate_ok": (
                        "yes"
                        if step.get("passes") is True
                        else "no" if step.get("passes") is False else ""
                    ),
                    "unmet": ", ".join(step.get("unmet") or []),
                }
                for position, step in enumerate(steps, 1)
            ]
            st.dataframe(rows, width="stretch")

    final = state["final"]
    if final:
        st.subheader("5 · Result")
        if final.get("custom"):
            if final.get("verified"):
                st.success(
                    f"checklist success={final['success']} — "
                    "every constraint was verified on the purchased product"
                )
                st.caption(
                    "Custom goal: the simulator's reward belongs to its own random session goal "
                    "and is not used here."
                )
            else:
                st.info(
                    "Custom goal with the reactive policy — constraints were not verified. "
                    "Use the constraint-aware policy for a checklist verdict."
                )
        else:
            st.success(
                f"success={final['success']}  "
                f"reward={final['reward']:.4f}  done={final['done']}"
            )
            if final.get("reward_info"):
                st.json(final["reward_info"])
        if final.get("custom"):
            st.caption("Replay needs a WebShop goal (it compares simulator rewards).")
        elif st.button("Replay this run"):
            run = dict(state["result"])
            run["task"] = int(state["goal_index"])
            with st.spinner("replaying …"):
                outcome = replay(store, run)
            recorded = float(run.get("reward", 0.0))
            if outcome["reward"] == recorded and outcome["done"] == bool(run.get("done")):
                st.success(
                    f"replay matches the trace — reward {outcome['reward']} "
                    f"on {outcome['steps']} steps"
                )
            else:
                st.error(f"replay mismatch: recorded {recorded}, replayed {outcome['reward']}")
