"""D007 (request input removed), D008 (response field no longer required), D009 (enum values changed).

Each rule has positive and negative cases, plus a systematic mutation: the same edit applied to
every eligible place of a fixture must be reported there, and only there.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from openapi_sentinel.core import load  # noqa: E402
from openapi_sentinel.diff import compare  # noqa: E402

FIX = ROOT / "fixtures"


def found(old, new, rule):
    return [(c.where, c.detail) for c in compare(old, new) if c.rule == rule]


def oas3(request=None, response=None, parameters=None):
    op = {"responses": {"200": {"description": "ok", "content": {"application/json": {"schema": response or {"type": "object"}}}}}}
    if request is not None:
        op["requestBody"] = {"content": {"application/json": {"schema": request}}}
    if parameters is not None:
        op["parameters"] = parameters
    return {"openapi": "3.0.3", "paths": {"/x": {"post": op}}}


class RequestInputRemovedTests(unittest.TestCase):
    def test_removed_body_field_is_reported(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        del new["definitions"]["OfferCreate"]["properties"]["credits"]
        self.assertEqual(compare(old, new)[0].rule, "D007")
        self.assertEqual(found(old, new, "D007"), [("POST /offer", "body.credits")])

    def test_removed_query_parameter_is_reported(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        new["paths"]["/offer"]["get"]["parameters"] = [p for p in new["paths"]["/offer"]["get"]["parameters"] if p["name"] != "fields"]
        self.assertEqual(found(old, new, "D007"), [("GET /offer", "query.fields")])

    def test_removed_object_is_reported_once_not_per_child(self):
        old = oas3(request={"type": "object", "properties": {"contact": {"type": "object", "properties": {
            "mail": {"type": "string"}, "phones": {"type": "array", "items": {"type": "string"}}}}}})
        new = oas3(request={"type": "object", "properties": {}})
        self.assertEqual(found(old, new, "D007"), [("POST /x", "body.contact")])

    def test_removed_request_body_is_reported_once(self):
        old = oas3(request={"type": "object", "properties": {"a": {"type": "string"}}})
        new = oas3()
        self.assertEqual(found(old, new, "D007"), [("POST /x", "body")])

    def test_field_moved_into_allof_is_not_removed(self):
        old = oas3(request={"type": "object", "properties": {"a": {"type": "string"}}})
        new = oas3(request={"allOf": [{"type": "object", "properties": {"a": {"type": "string"}}}]})
        self.assertEqual(found(old, new, "D007"), [])

    def test_added_or_renamed_response_field_is_not_a_request_removal(self):
        old = oas3(request={"type": "object", "properties": {"a": {"type": "string"}}})
        new = copy.deepcopy(old)
        new["paths"]["/x"]["post"]["responses"]["200"]["content"]["application/json"]["schema"] = {
            "type": "object", "properties": {"b": {"type": "string"}}}
        self.assertEqual(found(old, new, "D007"), [])

    def test_mutation_every_request_field_of_the_fixture(self):
        old = load(FIX / "offer-api.json")
        names = list(old["definitions"]["OfferCreate"]["properties"])
        self.assertTrue(names)
        for name in names:
            with self.subTest(field=name):
                new = copy.deepcopy(old)
                del new["definitions"]["OfferCreate"]["properties"][name]
                new["definitions"]["OfferCreate"]["required"] = [r for r in new["definitions"]["OfferCreate"]["required"] if r != name]
                self.assertEqual(found(old, new, "D007"), [("POST /offer", f"body.{name}")])


class ResponseFieldOptionalTests(unittest.TestCase):
    def test_required_response_field_turning_optional_is_reported(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        new["definitions"]["Offer"]["required"] = ["id"]
        self.assertEqual(found(old, new, "D008"), [
            ("GET /offer", "200 [].name"), ("GET /offer/{id}", "200 name"), ("POST /offer", "201 name")])

    def test_request_field_turning_optional_is_not_reported(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        new["definitions"]["OfferCreate"]["required"] = []
        self.assertEqual(compare(old, new), [])

    def test_response_field_turning_required_is_not_reported(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        new["definitions"]["Offer"]["required"].append("credits")
        self.assertEqual(compare(old, new), [])

    def test_removed_field_is_d005_not_d008(self):
        old = load(FIX / "offer-api.json")
        new = copy.deepcopy(old)
        del new["definitions"]["Offer"]["properties"]["name"]
        new["definitions"]["Offer"]["required"] = ["id"]
        self.assertEqual(found(old, new, "D008"), [])
        self.assertIn(("GET /offer/{id}", "200 name"), found(old, new, "D005"))

    def test_mutation_every_required_response_field_of_the_fixture(self):
        old = load(FIX / "offer-api.json")
        for name in old["definitions"]["Offer"]["required"]:
            with self.subTest(field=name):
                new = copy.deepcopy(old)
                new["definitions"]["Offer"]["required"].remove(name)
                self.assertEqual({d for _, d in found(old, new, "D008")}, {f"200 [].{name}", f"200 {name}", f"201 {name}"})


class EnumChangeTests(unittest.TestCase):
    def test_request_enum_losing_a_value_is_reported(self):
        old = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": ["active", "retired"]}}})
        new = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": ["active"]}}})
        self.assertEqual(found(old, new, "D009"), [("POST /x", 'body.state: -["retired"]')])

    def test_request_field_gaining_an_enum_is_reported(self):
        old = oas3(parameters=[{"name": "q", "in": "query", "schema": {"type": "string"}}])
        new = oas3(parameters=[{"name": "q", "in": "query", "schema": {"type": "string", "enum": ["b", "a"]}}])
        self.assertEqual(found(old, new, "D009"), [("POST /x", 'query.q: * -> ["a", "b"]')])

    def test_swagger2_parameter_enum_is_read(self):
        old = {"swagger": "2.0", "paths": {"/x": {"get": {"parameters": [{"name": "q", "in": "query", "type": "string", "enum": ["a", "b"]}], "responses": {}}}}}
        new = copy.deepcopy(old)
        new["paths"]["/x"]["get"]["parameters"][0]["enum"] = ["a"]
        self.assertEqual(found(old, new, "D009"), [("GET /x", 'query.q: -["b"]')])

    def test_request_enum_gaining_a_value_or_lifted_is_not_reported(self):
        old = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": ["active"]}}})
        wider = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": ["active", "retired"]}}})
        lifted = oas3(request={"type": "object", "properties": {"state": {"type": "string"}}})
        self.assertEqual(found(old, wider, "D009"), [])
        self.assertEqual(found(old, lifted, "D009"), [])

    def test_response_enum_gaining_a_value_is_reported(self):
        old = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["active"]}}})
        new = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["active", "paused"]}}})
        self.assertEqual(found(old, new, "D009"), [("POST /x", '200 state: +["paused"]')])

    def test_response_enum_lifted_is_reported(self):
        old = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["active"]}}})
        new = oas3(response={"type": "object", "properties": {"state": {"type": "string"}}})
        self.assertEqual(found(old, new, "D009"), [("POST /x", '200 state: ["active"] -> *')])

    def test_response_enum_losing_a_value_or_reordered_is_not_reported(self):
        old = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["a", "b"]}}})
        fewer = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["a"]}}})
        reordered = oas3(response={"type": "object", "properties": {"state": {"type": "string", "enum": ["b", "a"]}}})
        self.assertEqual(found(old, fewer, "D009"), [])
        self.assertEqual(found(old, reordered, "D009"), [])

    def test_enum_on_array_items_and_referenced_schemas(self):
        old = {"openapi": "3.0.3", "components": {"schemas": {"State": {"type": "string", "enum": ["a"]}}},
               "paths": {"/x": {"get": {"responses": {"200": {"description": "ok", "content": {"application/json": {"schema": {
                   "type": "array", "items": {"$ref": "#/components/schemas/State"}}}}}}}}}}
        new = copy.deepcopy(old)
        new["components"]["schemas"]["State"]["enum"] = ["a", "b"]
        self.assertEqual(found(old, new, "D009"), [("GET /x", '200 []: +["b"]')])

    def test_malformed_enum_is_ignored(self):
        old = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": ["a"]}}})
        new = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": "a"}}})
        self.assertEqual(found(old, new, "D009"), [])

    def test_mutation_each_value_removed_from_a_request_enum(self):
        values = ["draft", "active", "retired"]
        old = oas3(request={"type": "object", "properties": {"state": {"type": "string", "enum": values}}})
        for value in values:
            with self.subTest(value=value):
                new = copy.deepcopy(old)
                new["paths"]["/x"]["post"]["requestBody"]["content"]["application/json"]["schema"]["properties"]["state"]["enum"].remove(value)
                self.assertEqual(found(old, new, "D009"), [("POST /x", f'body.state: -["{value}"]')])


class VariantTests(unittest.TestCase):
    """oneOf/anyOf variants are not compared; these tests pin the documented behaviour."""

    def test_change_inside_oneof_variant_is_not_reported(self):
        old = oas3(response={"oneOf": [{"type": "object", "properties": {"a": {"type": "string"}}},
                                       {"type": "object", "properties": {"b": {"type": "string"}}}]})
        new = oas3(response={"oneOf": [{"type": "object", "properties": {"a": {"type": "integer"}}}]})
        self.assertEqual(compare(old, new), [])

    def test_field_moved_into_anyof_variant_reads_as_removed(self):
        old = oas3(response={"type": "object", "properties": {"a": {"type": "string"}}})
        new = oas3(response={"anyOf": [{"type": "object", "properties": {"a": {"type": "string"}}}]})
        self.assertEqual(found(old, new, "D005"), [("POST /x", "200 a")])


if __name__ == "__main__":
    unittest.main()
