from shopnavigator.constraints.parser import parse_goal


def test_price_only():
    result = parse_goal("Find me candles with soy wax, and price lower than 50.00 dollars")
    assert result.budget == 50.0
    assert result.required == {}
    assert result.description == "candles with soy wax"
    assert result.missing == []


def test_several_options():
    result = parse_goal(
        "Find me furniture sets for living room with color: brown | beige, "
        "and item shape: rectangular, and size: 21 in x 35 in, "
        "and price lower than 60.00 dollars"
    )
    assert result.budget == 60.0
    assert result.required == {
        "color": "brown | beige",
        "item shape": "rectangular",
        "size": "21 in x 35 in",
    }


def test_with_in_description():
    result = parse_goal(
        "Find me pendants with glass shade, clear glass with color: funnel-black, "
        "and price lower than 110.00 dollars"
    )
    assert result.required == {"color": "funnel-black"}
    assert result.description == "pendants with glass shade, clear glass"


def test_missing_budget_is_not_guessed():
    result = parse_goal("Find me women's pumps with color: nude, and size: 8.5")
    assert result.budget is None
    assert result.missing == ["budget"]
    assert result.required == {"color": "nude", "size": "8.5"}
