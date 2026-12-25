from __future__ import annotations

import dataclasses

import pytest

from monthasdevmind.specs._markdown import FenceTracker, atx_heading, fence_open
from monthasdevmind.specs.models import (
    InvalidImportOptionsError,
    NoSpecificationsFoundError,
    RejectedSource,
    SourceRef,
    SpecificationDocument,
    SpecificationError,
    SpecificationSet,
    SpecSection,
    normalize_statement,
)


def _ref(start: int = 1, end: int = 2) -> SourceRef:
    return SourceRef("DOC-000000000000", ("Titolo", "Sotto"), start, end)


def _section() -> SpecSection:
    return SpecSection(("Titolo", "Sotto"), 2, "corpo", _ref())


def _document() -> SpecificationDocument:
    return SpecificationDocument(
        document_id="DOC-000000000000",
        relative_path="specs/a.md",
        format="markdown",
        sha256="0" * 64,
        title="Titolo",
        sections=(_section(),),
    )


def test_source_ref_json_roundtrip_restores_equal_value():
    ref = _ref()

    assert SourceRef.from_json(ref.to_json()) == ref


def test_spec_section_json_roundtrip_restores_equal_value():
    section = _section()

    assert SpecSection.from_json(section.to_json()) == section


def test_specification_document_json_roundtrip_restores_equal_value():
    document = _document()

    assert SpecificationDocument.from_json(document.to_json()) == document


def test_rejected_source_json_roundtrip_restores_equal_value():
    rejected = RejectedSource("a.bin", "unsupported_format")

    assert RejectedSource.from_json(rejected.to_json()) == rejected


def test_specification_set_json_roundtrip_restores_equal_value():
    original = SpecificationSet(
        documents=(_document(),),
        rejected=(RejectedSource("a.bin", "unsupported_format"),),
        complete=False,
    )

    assert SpecificationSet.from_json(original.to_json()) == original


def test_specification_document_schema_version_defaults_to_one():
    assert _document().schema_version == 1


def test_specification_set_schema_version_defaults_to_one():
    assert SpecificationSet(documents=(), rejected=(), complete=True).schema_version == 1


def test_specification_error_keeps_reason_code_as_default_message():
    error = SpecificationError("invalid_json")

    assert error.reason_code == "invalid_json"
    assert str(error) == "invalid_json"


def test_specification_error_uses_explicit_message_and_keeps_reason_code():
    error = SpecificationError("invalid_json", "JSON non valido")

    assert error.reason_code == "invalid_json"
    assert str(error) == "JSON non valido"


def test_invalid_import_options_error_is_specification_and_value_error():
    assert issubclass(InvalidImportOptionsError, SpecificationError)
    assert issubclass(InvalidImportOptionsError, ValueError)


def test_no_specifications_found_error_rejected_defaults_to_empty():
    assert NoSpecificationsFoundError().rejected == ()


def test_no_specifications_found_error_exposes_rejected_sources():
    rejected = (RejectedSource("a.bin", "unsupported_format"),)

    error = NoSpecificationsFoundError(rejected)

    assert isinstance(error, SpecificationError)
    assert error.rejected[0].reason_code == "unsupported_format"


@pytest.mark.parametrize(
    "instance",
    [
        _ref(),
        _section(),
        _document(),
        RejectedSource("a.bin", "unsupported_format"),
        SpecificationSet(documents=(), rejected=(), complete=True),
    ],
    ids=["source_ref", "spec_section", "document", "rejected_source", "set"],
)
def test_models_frozen_rejects_attribute_assignment(instance):
    first_field = dataclasses.fields(instance)[0].name

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, first_field, "modificato")


def test_normalize_statement_composes_nfc_and_collapses_whitespace():
    assert normalize_statement("e\u0301  x \t y\n") == "\u00e9 x y"


def test_normalize_statement_strips_leading_and_trailing_whitespace():
    assert normalize_statement("  a  ") == "a"


@pytest.mark.parametrize(
    ("line", "level", "title"),
    [
        ("# a", 1, "a"),
        ("## titolo ##", 2, "titolo"),
        ("###### f", 6, "f"),
        ("   ## x", 2, "x"),
        ("### titolo", 3, "titolo"),
        ("#### titolo", 4, "titolo"),
        ("##### titolo", 5, "titolo"),
    ],
)
def test_atx_heading_levels_one_to_six_return_level_and_title(line, level, title):
    assert atx_heading(line) == (level, title)


@pytest.mark.parametrize(
    "line",
    ["####### x", "#tag", "    # x", "testo semplice"],
    ids=["seven_hashes", "no_space", "four_spaces", "plain_text"],
)
def test_atx_heading_invalid_lines_return_none(line):
    assert atx_heading(line) is None


def test_fence_open_accepts_backticks_and_tildes_with_length():
    assert fence_open("```python") == ("`", 3)
    assert fence_open("~~~~") == ("~", 4)


def test_fence_open_rejects_backtick_inside_info_string():
    assert fence_open("```a`b") is None


def test_fence_open_rejects_fence_shorter_than_three():
    assert fence_open("``") is None


def test_fence_tracker_open_content_close_marks_only_fence_lines_inside():
    tracker = FenceTracker()

    marks = [tracker.inside(line) for line in ["```", "code", "```", "after"]]

    assert marks == [True, True, True, False]


def test_fence_tracker_other_character_does_not_close_fence():
    tracker = FenceTracker()

    marks = [tracker.inside(line) for line in ["```", "~~~", "# dentro", "```", "fuori"]]

    assert marks == [True, True, True, True, False]


def test_fence_tracker_shorter_closing_run_does_not_close_fence():
    tracker = FenceTracker()

    marks = [tracker.inside(line) for line in ["````", "```", "x", "````", "y"]]

    assert marks == [True, True, True, True, False]
