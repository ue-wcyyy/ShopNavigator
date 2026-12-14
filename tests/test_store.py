"""Tests for the Store adapter using a fake environment (no WebShop checkout needed)."""

from __future__ import annotations

from shopnavigator.simulator.store import Store, is_asin, page_name


class FakeServer:
    def __init__(self) -> None:
        self.goals = [
            {
                "instruction_text": "red shoes under $50",
                "attributes": ["red"],
                "goal_options": {},
                "price_upper": 50.0,
                "query": "red shoes",
            }
        ]
        self.product_item_dict = {
            "B000000001": {
                "asin": "B000000001",
                "Title": "Red Shoe",
                "Price": "$10.00",
                "options": {"color": ["red", "blue"]},
            }
        }
        self.user_sessions: dict[str, dict] = {}


class FakeEnv:
    def __init__(self) -> None:
        self.server = FakeServer()
        self.session = "s"
        self._url = "http://127.0.0.1:3000/s"
        self._clickables = ["search"]
        self._has_search = True

    @property
    def state(self) -> dict:
        return {"url": self._url, "html": "", "instruction_text": ""}

    @property
    def observation(self) -> str:
        return "page text"

    def get_available_actions(self) -> dict:
        return {"has_search_bar": self._has_search, "clickables": list(self._clickables)}

    def reset(self, session=None, instruction_text=None):
        self.session = str(session) if session is not None else "s"
        self.server.user_sessions[self.session] = {
            "goal": self.server.goals[0],
            "asin": None,
            "options": {},
        }
        self._url = f"http://127.0.0.1:3000/{self.session}"
        self._clickables = ["search"]
        self._has_search = True
        return "page text", None

    def step(self, action: str):
        name, _, arg = action.partition("[")
        arg = arg.rstrip("]")
        session = self.server.user_sessions[self.session]
        if name == "search":
            session["asin"] = None
            session["options"] = {}
            self._url = f"http://127.0.0.1:3000/search_results/{self.session}/red+shoes/1"
            self._clickables = ["b000000001", "b000000002", "next >"]
            return "results", 0.0, False, None
        if name == "click" and arg == "b000000001":
            session["asin"] = "B000000001"
            self._url = f"http://127.0.0.1:3000/item_page/{self.session}/B000000001/x/1/" + "{}"
            self._clickables = ["red", "blue", "buy now"]
            return "item", 0.0, False, None
        if name == "click" and arg in ("red", "blue"):
            session["options"]["color"] = arg
            return "item", 0.0, False, None
        if name == "click" and arg == "buy now":
            session["verbose_info"] = {"r_att": 1.0}
            return "done", 1.0, True, None
        return "same", 0.0, False, None


def make_store() -> Store:
    return Store(FakeEnv())


def test_reset_starts_on_the_start_page() -> None:
    store = make_store()
    snap = store.reset(seed=7)
    assert snap.page == "start"
    assert snap.has_search_bar
    assert store.goal()["instruction_text"] == "red shoes under $50"


def test_search_returns_asin_links_only() -> None:
    store = make_store()
    store.reset(seed=7)
    snap = store.search("red shoes")
    assert snap.results == ["b000000001", "b000000002"]
    assert snap.page == "search_results"


def test_open_product_sets_asin_and_product() -> None:
    store = make_store()
    store.reset(seed=7)
    store.search("red shoes")
    snap = store.open_product("b000000001")
    assert snap.asin == "B000000001"
    assert snap.product is not None and snap.product["Title"] == "Red Shoe"
    assert snap.page == "item_page"


def test_select_option_then_buy() -> None:
    store = make_store()
    store.reset(seed=7)
    store.search("red shoes")
    store.open_product("b000000001")

    snap = store.select_option("blue")
    assert snap.options == {"color": "blue"}

    snap = store.add_to_cart()
    assert snap.done and snap.reward == 1.0
    assert store.reward_info() == {"r_att": 1.0}


def test_invalid_action_does_not_step() -> None:
    store = make_store()
    store.reset(seed=7)
    snap = store.open_product("zzzz")
    assert snap.invalid
    assert store.steps == 0


def test_helpers() -> None:
    assert page_name("http://x/item_page/s/B000000001/red/1") == "item_page"
    assert page_name("http://x/search_results/s/red/1") == "search_results"
    assert page_name("http://x/done/s/B1/{}") == "done"
    assert page_name("http://x/s") == "start"
    assert is_asin("b06y52t6kc")
    assert not is_asin("2")
    assert not is_asin("next")
