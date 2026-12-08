from spec_generator.models import WorkItem, format_steps, strip_html

STEPS_XML = (
    '<steps id="0" last="3">'
    '<step id="2" type="ValidateStep">'
    '<parameterizedString isformatted="true">'
    "&lt;DIV&gt;&lt;P&gt;Open the login page&lt;/P&gt;&lt;/DIV&gt;</parameterizedString>"
    '<parameterizedString isformatted="true">&lt;P&gt;Form is displayed&lt;/P&gt;</parameterizedString>'
    "<description/></step>"
    '<step id="3" type="ActionStep">'
    '<parameterizedString isformatted="true">&lt;P&gt;Click Save&lt;/P&gt;</parameterizedString>'
    '<parameterizedString isformatted="true"></parameterizedString>'
    "<description/></step>"
    "</steps>"
)


def test_strip_html_removes_tags_entities_and_extra_whitespace():
    assert strip_html("<div>Hello&nbsp;<b>world</b></div>\n\n  again") == "Hello world again"


def test_strip_html_handles_entity_escaped_markup():
    assert strip_html("&lt;P&gt;escaped&lt;/P&gt;") == "escaped"


def test_strip_html_none_and_empty():
    assert strip_html(None) == ""
    assert strip_html("") == ""


def test_format_steps_renders_action_and_expected_result():
    assert format_steps(STEPS_XML) == (
        "1. Open the login page\n   Expected: Form is displayed\n2. Click Save"
    )


def test_format_steps_falls_back_to_plain_text_for_non_xml():
    assert format_steps("<p>Just <b>text</b></p>") == "Just text"


def test_work_item_from_payload():
    item = WorkItem.from_ado_payload(
        {
            "id": 42,
            "fields": {
                "System.Title": "Create intake",
                "System.Description": "<p>Desc</p>",
                "Microsoft.VSTS.TCM.Steps": STEPS_XML,
            },
        }
    )
    assert item.id == 42
    assert item.title == "Create intake"
    assert item.description == "Desc"
    assert item.acceptance_criteria == ""
    assert item.steps.startswith("1. Open the login page")


def test_work_item_defaults_title_when_missing():
    assert WorkItem.from_ado_payload({"id": 1, "fields": {}}).title == "Untitled test case"
