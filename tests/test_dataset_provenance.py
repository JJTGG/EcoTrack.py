"""Tests for immutable dataset manifests and calculation snapshots."""

from dataclasses import FrozenInstanceError
from datetime import date, datetime, timezone
from decimal import Decimal
from dataclasses import replace

import pytest

from ecotrack.datasets import DatasetStatus, FactorDataset
from ecotrack.factors import EmissionFactor, FactorStatus
from ecotrack.provenance import CalculationSnapshot


def make_factor(**overrides):
    values = {
        "factor_id": "ng-electricity-2026",
        "dataset_id": "ng-grid",
        "dataset_version": "2026.1",
        "category": "energy",
        "activity_key": "grid_electricity",
        "value": Decimal("0.452"),
        "input_unit": "kWh",
        "output_unit": "kg_co2e",
        "geography": "NG",
        "effective_from": date(2026, 1, 1),
        "effective_until": date(2027, 1, 1),
        "scope": "Scope 2",
        "boundary": "generation-based location average",
        "source_title": "Example national electricity dataset",
        "source_publisher": "Example publisher",
        "source_url": "https://example.org/factors",
        "retrieved_on": date(2026, 12, 14),
        "license_id": "CC-BY-4.0",
        "attribution": "Example attribution",
        "redistribution_approved": True,
        "status": FactorStatus.APPROVED,
    }
    values.update(overrides)
    return EmissionFactor(**values)


def make_dataset(factors=None, **overrides):
    values = {
        "dataset_id": "ng-grid",
        "version": "2026.1",
        "title": "Example national electricity dataset",
        "publisher": "Example publisher",
        "source_url": "https://example.org/factors",
        "published_on": date(2026, 1, 1),
        "retrieved_on": date(2026, 12, 14),
        "license_id": "CC-BY-4.0",
        "attribution": "Example attribution",
        "redistribution_approved": True,
        "factors": (make_factor(),) if factors is None else factors,
        "status": DatasetStatus.APPROVED,
        "methodology": "Illustrative test fixture only.",
    }
    values.update(overrides)
    return FactorDataset(**values)


def test_dataset_manifest_has_stable_content_digest():
    first = make_dataset()
    second = make_dataset()

    assert first.content_sha256 == second.content_sha256
    assert len(first.content_sha256) == 64
    assert first.verify_digest(second.content_sha256)


def test_dataset_digest_changes_when_factor_content_changes():
    first = make_dataset()
    changed_factor = make_factor(value=Decimal("0.453"))
    second = make_dataset(factors=(changed_factor,))

    assert first.content_sha256 != second.content_sha256


def test_dataset_rejects_factor_from_another_version():
    wrong_version = make_factor(dataset_version="2025.1")

    with pytest.raises(ValueError, match="reference this dataset"):
        make_dataset(factors=(wrong_version,))


def test_dataset_rejects_duplicate_factor_ids():
    with pytest.raises(ValueError, match="unique"):
        make_dataset(factors=(make_factor(), make_factor(dataset_id="ng-grid")))


def test_approved_dataset_requires_approved_factors():
    draft = make_factor(status=FactorStatus.DRAFT)

    with pytest.raises(ValueError, match="Every factor"):
        make_dataset(factors=(draft,))


def test_approved_dataset_requires_redistribution_permission():
    with pytest.raises(ValueError, match="redistribution approval"):
        make_dataset(redistribution_approved=False)


def test_dataset_and_factor_collections_are_immutable():
    dataset = make_dataset()

    with pytest.raises(FrozenInstanceError):
        dataset.version = "2027.1"


def test_snapshot_preserves_canonical_input_and_provenance():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))
    snapshot = CalculationSnapshot.create(
        snapshot_id="calc-001",
        activity_id="activity-001",
        calculation_version="1.0.0",
        input_payload={"consumption": {"unit": "kWh", "value": "10"}},
        factor=factor,
        dataset=dataset,
        result_value=Decimal("4.520"),
        result_unit="kg_co2e",
        rounding_policy="decimal-half-even-3",
        calculated_at=datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc),
    )

    assert snapshot.input_payload == {
        "consumption": {"unit": "kWh", "value": "10"}
    }
    assert snapshot.factor_id == factor.factor_id
    assert snapshot.dataset_id == dataset.dataset_id
    assert snapshot.dataset_version == dataset.version
    assert snapshot.dataset_sha256 == dataset.content_sha256
    assert snapshot.verify_input_integrity()


def test_snapshot_input_hash_is_independent_of_dictionary_order():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))
    common = {
        "snapshot_id": "calc-001",
        "activity_id": "activity-001",
        "calculation_version": "1.0.0",
        "factor": factor,
        "dataset": dataset,
        "result_value": Decimal("4.520"),
        "result_unit": "kg_co2e",
        "rounding_policy": "decimal-half-even-3",
        "calculated_at": datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc),
    }
    first = CalculationSnapshot.create(
        input_payload={"a": 1, "b": 2}, **common
    )
    second = CalculationSnapshot.create(
        input_payload={"b": 2, "a": 1}, **common
    )

    assert first.input_json == second.input_json
    assert first.input_sha256 == second.input_sha256


def test_snapshot_rejects_non_json_or_non_finite_input():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))

    with pytest.raises(ValueError, match="finite JSON"):
        CalculationSnapshot.create(
            snapshot_id="calc-001",
            activity_id="activity-001",
            calculation_version="1.0.0",
            input_payload={"quantity": float("nan")},
            factor=factor,
            dataset=dataset,
            result_value=Decimal("1"),
            result_unit="kg_co2e",
            rounding_policy="none",
        )


def test_snapshot_rejects_naive_calculation_timestamp():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))

    with pytest.raises(ValueError, match="timezone offset"):
        CalculationSnapshot.create(
            snapshot_id="calc-001",
            activity_id="activity-001",
            calculation_version="1.0.0",
            input_payload={"quantity": "1"},
            factor=factor,
            dataset=dataset,
            result_value=Decimal("1"),
            result_unit="kg_co2e",
            rounding_policy="none",
            calculated_at=datetime(2026, 12, 14, 10, 0),
        )


def test_snapshot_is_immutable():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))
    snapshot = CalculationSnapshot.create(
        snapshot_id="calc-001",
        activity_id="activity-001",
        calculation_version="1.0.0",
        input_payload={"quantity": "1"},
        factor=factor,
        dataset=dataset,
        result_value=Decimal("1"),
        result_unit="kg_co2e",
        rounding_policy="none",
    )

    with pytest.raises(FrozenInstanceError):
        snapshot.result_value = Decimal("2")


def test_snapshot_rejects_tampered_input_hash():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))
    snapshot = CalculationSnapshot.create(
        snapshot_id="calc-001",
        activity_id="activity-001",
        calculation_version="1.0.0",
        input_payload={"quantity": "1"},
        factor=factor,
        dataset=dataset,
        result_value=Decimal("1"),
        result_unit="kg_co2e",
        rounding_policy="none",
    )

    with pytest.raises(ValueError, match="does not match"):
        CalculationSnapshot(
            replace(snapshot, input_sha256="0" * 64)
        )



def test_snapshot_rejects_unapproved_dataset():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,), status=DatasetStatus.REVIEWED)

    with pytest.raises(ValueError, match="approved dataset"):
        CalculationSnapshot.create(
            snapshot_id="calc-001",
            activity_id="activity-001",
            calculation_version="1.0.0",
            input_payload={"quantity": "1"},
            factor=factor,
            dataset=dataset,
            result_value=Decimal("1"),
            result_unit="kg_co2e",
            rounding_policy="none",
        )


def test_snapshot_rejects_factor_from_another_dataset():
    factor = make_factor(dataset_id="other-dataset")
    dataset = make_dataset()

    with pytest.raises(ValueError, match="belong to the supplied dataset"):
        CalculationSnapshot.create(
            snapshot_id="calc-001",
            activity_id="activity-001",
            calculation_version="1.0.0",
            input_payload={"quantity": "1"},
            factor=factor,
            dataset=dataset,
            result_value=Decimal("1"),
            result_unit="kg_co2e",
            rounding_policy="none",
        )


def test_snapshot_rejects_mismatched_result_unit():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))

    with pytest.raises(ValueError, match="result_unit"):
        CalculationSnapshot.create(
            snapshot_id="calc-001",
            activity_id="activity-001",
            calculation_version="1.0.0",
            input_payload={"quantity": "1"},
            factor=factor,
            dataset=dataset,
            result_value=Decimal("1"),
            result_unit="tonnes_co2e",
            rounding_policy="none",
        )


def test_dataset_review_status_does_not_change_content_digest():
    approved = make_dataset()
    reviewed = make_dataset(status=DatasetStatus.REVIEWED)

    assert approved.content_sha256 == reviewed.content_sha256


def test_snapshot_rejects_non_object_input_json():
    factor = make_factor()
    dataset = make_dataset(factors=(factor,))
    snapshot = CalculationSnapshot.create(
        snapshot_id="calc-001",
        activity_id="activity-001",
        calculation_version="1.0.0",
        input_payload={"quantity": "1"},
        factor=factor,
        dataset=dataset,
        result_value=Decimal("1"),
        result_unit="kg_co2e",
        rounding_policy="none",
    )

    with pytest.raises(ValueError, match="JSON object"):
        replace(snapshot, input_json='["not", "an", "object"]')
