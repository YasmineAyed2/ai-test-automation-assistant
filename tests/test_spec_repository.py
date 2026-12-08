import pytest

from spec_generator.exceptions import InvalidSpecFilenameError, SpecNotFoundError
from spec_generator.services.spec_repository import SpecRepository, build_filename, slugify


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Create draft intake", "create-draft-intake"),
        ("  Summary: health & travel!  ", "summary-health-travel"),
        ("", "test-case"),
        ("???", "test-case"),
        ("Ünïcode only", "n-code-only"),
    ],
)
def test_slugify(title, expected):
    assert slugify(title) == expected


def test_slugify_truncates_without_trailing_hyphen():
    slug = slugify("a" * 59 + " b")  # the cut would land right after a hyphen
    assert len(slug) <= 60
    assert not slug.endswith("-")


def test_build_filename():
    assert build_filename(183444, "Create draft") == "TC-183444-create-draft.spec.ts"


def test_save_new_creates_directory_and_file(tmp_path):
    repo = SpecRepository(tmp_path / "out")
    path = repo.save_new(7, "My test", "const a = 1;")
    assert path.name == "TC-7-my-test.spec.ts"
    assert path.read_text() == "const a = 1;\n"
    assert not list(path.parent.glob("*.tmp"))  # atomic write leaves no temp file


def test_overwrite_replaces_existing_spec(tmp_path):
    repo = SpecRepository(tmp_path)
    path = repo.save_new(7, "My test", "old")
    repo.overwrite(path.name, "new\n\n")
    assert path.read_text() == "new\n"


@pytest.mark.parametrize(
    "filename",
    ["../secret.spec.ts", "sub/TC-1-x.spec.ts", "TC-1-x.txt", "TC-x-y.spec.ts", "notes.spec.ts", ""],
)
def test_overwrite_rejects_invalid_filenames(tmp_path, filename):
    with pytest.raises(InvalidSpecFilenameError):
        SpecRepository(tmp_path).overwrite(filename, "x")


def test_overwrite_requires_existing_file(tmp_path):
    with pytest.raises(SpecNotFoundError):
        SpecRepository(tmp_path).overwrite("TC-1-missing.spec.ts", "x")
