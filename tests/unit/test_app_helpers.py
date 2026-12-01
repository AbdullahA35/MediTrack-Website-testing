"""Unit tests for the `unique` Jinja filter and the template context processors."""
from datetime import date

import pytest

from app import unique_filter


class TestUniqueFilter:
    def test_removes_duplicates_and_keeps_first_seen_order(self):
        assert unique_filter(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]

    def test_empty_sequence(self):
        assert unique_filter([]) == []

    def test_single_item(self):
        assert unique_filter(["tablet"]) == ["tablet"]

    def test_all_identical(self):
        assert unique_filter(["x"] * 5) == ["x"]

    def test_is_case_sensitive(self):
        assert unique_filter(["Tablet", "tablet"]) == ["Tablet", "tablet"]

    def test_accepts_any_iterable(self):
        assert unique_filter(c for c in "aabbc") == ["a", "b", "c"]

    def test_unhashable_items_raise_type_error(self):
        with pytest.raises(TypeError):
            unique_filter([[1], [1]])

    def test_is_registered_in_jinja_environment(self, app):
        assert app.jinja_env.filters["unique"] is unique_filter

    def test_works_inside_a_template_expression(self, app):
        template = app.jinja_env.from_string("{{ items|unique|join(',') }}")
        assert template.render(items=["a", "b", "a"]) == "a,b"


class TestContextProcessors:
    @pytest.fixture
    def context(self, app):
        with app.test_request_context("/"):
            ctx = {}
            app.update_template_context(ctx)
            return ctx

    def test_current_date_is_today(self, context):
        assert context["current_date"] == date.today()

    def test_categories_list(self, context):
        assert context["categories"] == [
            "tablet", "syrup", "capsule", "ointment", "injection",
            "drops", "inhaler", "cream", "gel", "powder",
        ]

    def test_navigation_entries_and_order(self, context):
        assert [item["name"] for item in context["navigation"]] == [
            "Dashboard", "All Medicines", "Add Medicine",
            "Expired Medicines", "Sales", "Transactions",
        ]

    def test_navigation_urls(self, context):
        assert [item["url"] for item in context["navigation"]] == [
            "/dashboard", "/medicines", "/add_medicine",
            "/expired_medicines", "/sales", "/transactions",
        ]

    def test_every_navigation_item_has_an_icon(self, context):
        assert all(item["icon"].startswith("fas ") for item in context["navigation"])
