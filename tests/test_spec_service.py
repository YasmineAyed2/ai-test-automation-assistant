import pytest

from spec_generator.exceptions import ValidationError
from spec_generator.models import WorkItem
from spec_generator.services.spec_repository import SpecRepository
from spec_generator.services.spec_service import SpecService


class StubAdoClient:
    def fetch_work_item(self, test_case_id):
        return WorkItem(id=test_case_id, title="Pay invoice")

    def start(self): ...
    def stop(self): ...


class StubGenerator:
    def generate(self, work_item):
        return f"// spec for {work_item.id}"


@pytest.fixture
def service(tmp_path):
    return SpecService(StubAdoClient(), StubGenerator(), SpecRepository(tmp_path), project="Demo")


def test_generate_persists_and_returns_spec(service, tmp_path):
    spec = service.generate_from_test_case(12)
    assert spec.filename == "TC-12-pay-invoice.spec.ts"
    assert spec.project == "Demo"
    assert (tmp_path / spec.filename).read_text() == "// spec for 12\n"


def test_save_reviewed_spec_updates_file(service, tmp_path):
    spec = service.generate_from_test_case(12)
    service.save_reviewed_spec(spec.filename, "// reviewed")
    assert (tmp_path / spec.filename).read_text() == "// reviewed\n"


def test_save_reviewed_spec_rejects_blank_content(service):
    spec = service.generate_from_test_case(12)
    with pytest.raises(ValidationError):
        service.save_reviewed_spec(spec.filename, "   ")
