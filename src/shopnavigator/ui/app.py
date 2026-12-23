"""Streamlit UI for ShopNavigator (v0.2).

    streamlit run app.py

Flow: connect the WebShop checkout → pick a goal → review / edit its constraint checklist → run the
agent → inspect the evidence → confirm the simulated purchase → replay the run.

A free-text goal box arrives with the constraint parser; until then a goal is chosen by its index in
the 6,910 WebShop goals, and its structured constraints are shown in the editable checklist.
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


def render() -> None:
    import streamlit as st

    from shopnavigator.agent.policy import ConstraintAwarePolicy, ReactivePolicy
    from shopnavigator.tracing import replay

    st.set_page_config(page_title="ShopNavigator", layout="wide")
    st.title("ShopNavigator")
    st.caption("Autonomous shopping agent in a simulated storefront — Topic 5, DSC 120C")

    state = st.session_state
    for key, value in {
        "store": None,
        "error": None,
        "goal_index": DEFAULT_GOAL_INDEX,
        "goal": None,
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

    store = state["store"]
    if store is None:
        st.info("1. Connect the WebShop environment from the sidebar.")
        return

    st.subheader("1 · Goal")
    col_index, col_text = st.columns([1, 3])
    with col_index:
        index = st.number_input(
            "Goal index (0–6,909)",
            min_value=0,
            max_value=6909,
            value=int(state["goal_index"]),
            step=1,
        )
        if st.button("Load goal"):
            with st.spinner("resetting the store …"):
                store.reset(goal_index=int(index))
                state["goal"] = store.goal()
            state["goal_index"] = int(index)
            state["result"] = state["final"] = None
    with col_text:
        if state["goal"]:
            st.markdown(f"**Instruction** — {state['goal'].get('instruction_text', '')}")
            st.caption(f"query: {state['goal'].get('query', '')}")
        else:
            st.caption("Pick a goal index and press **Load goal**.")

    goal = state["goal"]
    if not goal:
        return

    st.subheader("2 · Constraint checklist (editable)")
    st.caption("These are the hard constraints the agent verifies on every candidate page.")
    col_a, col_o, col_p = st.columns([2, 2, 1])
    with col_a:
        attributes = st.text_area(
            "Required attributes — one per line",
            value="\n".join(goal.get("attributes") or []),
            height=130,
        )
    with col_o:
        options = st.text_area(
            "Required options — key=value per line",
            value="\n".join(f"{k}={v}" for k, v in (goal.get("goal_options") or {}).items()),
            height=130,
        )
    with col_p:
        budget = st.number_input(
            "Budget (USD)",
            min_value=0.0,
            max_value=100000.0,
            value=float(goal.get("price_upper") or 0.0),
            step=1.0,
        )
    if st.button("Apply checklist"):
        parsed: dict[str, str] = {}
        for line in options.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                parsed[key.strip()] = value.strip()
        updated = dict(goal)
        updated["attributes"] = [item.strip() for item in attributes.splitlines() if item.strip()]
        updated["goal_options"] = parsed
        updated["price_upper"] = float(budget)
        state["goal"] = updated
        state["result"] = state["final"] = None
        st.success("checklist updated — the next run uses it")

    st.subheader("3 · Run")
    col_policy, col_confirm = st.columns([2, 3])
    with col_policy:
        policy_name = st.radio("Policy", ["constraint_aware", "reactive"], horizontal=True)
    with col_confirm:
        confirm = st.checkbox("Ask before the simulated purchase", value=True)

    if st.button("Run agent", type="primary"):
        with st.spinner("running …"):
            store.reset(goal_index=int(state["goal_index"]))
            policy = (
                ReactivePolicy()
                if policy_name == "reactive"
                else ConstraintAwarePolicy(confirm_before_buy=confirm)
            )
            result = policy.run(store, state["goal"])
        result["task"] = int(state["goal_index"])
        state["result"] = result
        state["final"] = None
        if not result.get("pending"):
            state["final"] = {
                "success": bool(result.get("success")),
                "reward": float(result.get("reward") or 0.0),
                "done": bool(result.get("done")),
                "reward_info": result.get("reward_info"),
                "product": result.get("product"),
            }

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
                final = {
                    "success": snap.reward >= 0.999,
                    "reward": float(snap.reward),
                    "done": bool(snap.done),
                    "reward_info": store.reward_info(),
                    "product": snap.asin,
                }
                steps = list(result.get("steps", [])) + [
                    {"action": "add_to_cart", "invalid": snap.invalid}
                ]
                state["final"] = final
                state["result"] = {**result, **final, "steps": steps, "pending": False}
        else:
            st.write(
                f"success={result.get('success')}  reward={result.get('reward')}  "
                f"stopped={result.get('stopped', '')}"
            )

        verdict = result.get("verdict") or {}
        checks = verdict.get("checks") or []
        if checks:
            st.markdown("**Constraint checks for the selected candidate**")
            st.dataframe(
                [
                    {"constraint": check.get("constraint"), "ok": bool(check.get("ok"))}
                    for check in checks
                ],
                width="stretch",
            )

        steps = result.get("steps", [])
        if steps:
            rows = [
                {
                    "#": position,
                    "action": step.get("action"),
                    "arg": step.get("arg", ""),
                    "invalid": bool(step.get("invalid")),
                    "candidate_ok": step.get("passes", ""),
                    "unmet": ", ".join(step.get("unmet") or []),
                }
                for position, step in enumerate(steps, 1)
            ]
            st.dataframe(rows, width="stretch")

        rejected = result.get("rejected") or []
        if rejected:
            st.markdown("**Rejected candidates**")
            st.dataframe(
                [
                    {
                        "#": number,
                        "asin": item.get("asin"),
                        "unmet": ", ".join(item.get("unmet") or []),
                        "query": item.get("query", ""),
                    }
                    for number, item in enumerate(rejected, 1)
                ],
                width="stretch",
            )

    final = state["final"]
    if final:
        st.subheader("5 · Result")
        st.success(
            f"success={final['success']}  "
            f"reward={final['reward']:.4f}  done={final['done']}"
        )
        if final.get("reward_info"):
            st.json(final["reward_info"])
        if st.button("Replay this run"):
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
