import json
from types import SimpleNamespace

import pytest

from spec_generator.exceptions import WorkItemNotFoundError
from spec_generator.services.ado_client import extract_work_item_payload


def _result(*texts, is_error=False):
    return SimpleNamespace(
        isError=is_error,
        content=[SimpleNamespace(type="text", text=t) for t in texts],
    )


def test_returns_payload_and_fills_missing_id():
    payload = extract_work_item_payload(_result(json.dumps({"fields": {"System.Title": "T"}})), 9, "P")
    assert payload["id"] == 9
    assert payload["fields"]["System.Title"] == "T"


@pytest.mark.parametrize(
    "result",
    [
        _result("Work item does not exist", is_error=True),  # tool-level error
        _result(),  # no text content
        _result("not json"),  # undecodable
        _result("null"),  # not a dict
        _result(json.dumps({"error": "x"})),  # dict without fields
        _result(json.dumps({"fields": {}})),  # empty fields
    ],
)
def test_unusable_results_map_to_not_found(result):
    with pytest.raises(WorkItemNotFoundError, match="123"):
        extract_work_item_payload(result, 123, "P")
