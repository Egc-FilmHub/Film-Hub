"""Boundary and equivalence-class tests for the profile forms (no DB writes)."""

import pytest
from werkzeug.datastructures import MultiDict

from app.features.profile.forms import ChangePasswordForm, DisableTwoFactorForm, EnableTwoFactorForm, UserProfileForm

pytestmark = pytest.mark.integration


def _validate(test_app, form_cls, data):
    with test_app.test_request_context():
        form = form_cls(formdata=MultiDict(data), meta={"csrf": False})
        return form.validate(), form.errors


@pytest.mark.parametrize(
    ("orcid", "is_valid"),
    [
        ("", True),
        ("0000-0002-1825-0097", True),
        ("0000-0002-1825-009", False),
        ("0000-0002-1825-00977", False),
        ("0000000218250097000", False),
        ("0000-0002-1825-009X", False),
    ],
    ids=["empty-optional", "valid", "too-short-18", "too-long-20", "no-dashes-19", "letter-in-block"],
)
def test_user_profile_form_orcid_equivalence_classes(test_app, orcid, is_valid):
    ok, errors = _validate(test_app, UserProfileForm, {"name": "Ada", "surname": "Lovelace", "orcid": orcid})
    assert ok is is_valid, errors


@pytest.mark.parametrize(
    ("length", "is_valid"),
    [(0, True), (4, False), (5, True), (100, True), (101, False)],
    ids=["empty-optional", "below-min-4", "min-5", "max-100", "above-max-101"],
)
def test_user_profile_form_affiliation_length_boundaries(test_app, length, is_valid):
    ok, errors = _validate(
        test_app,
        UserProfileForm,
        {"name": "Ada", "surname": "Lovelace", "affiliation": "a" * length},
    )
    assert ok is is_valid, errors


@pytest.mark.parametrize(
    ("length", "is_valid"),
    [(0, False), (1, True), (100, True), (101, False)],
    ids=["empty-required", "min-1", "max-100", "above-max-101"],
)
def test_user_profile_form_name_length_boundaries(test_app, length, is_valid):
    ok, errors = _validate(test_app, UserProfileForm, {"name": "n" * length, "surname": "Lovelace"})
    assert ok is is_valid, errors


@pytest.mark.parametrize("form_cls", [EnableTwoFactorForm, DisableTwoFactorForm], ids=["enable", "disable"])
@pytest.mark.parametrize(
    ("code", "is_valid"),
    [("123456", True), ("000000", True), ("12345", False), ("1234567", False), ("12345a", False), ("", False)],
    ids=["valid", "all-zeros", "5-digits", "7-digits", "alphanumeric", "empty"],
)
def test_two_factor_forms_accept_only_six_digit_codes(test_app, form_cls, code, is_valid):
    ok, errors = _validate(test_app, form_cls, {"code": code})
    assert ok is is_valid, errors


@pytest.mark.parametrize(
    ("new_password", "confirm_password", "is_valid"),
    [
        ("abcd", "abcd", True),
        ("abc", "abc", False),
        ("abcd", "abce", False),
        ("", "", False),
    ],
    ids=["min-4-matching", "below-min-3", "mismatch", "empty"],
)
def test_change_password_form_length_and_confirmation(test_app, new_password, confirm_password, is_valid):
    ok, errors = _validate(
        test_app,
        ChangePasswordForm,
        {"current_password": "old", "new_password": new_password, "confirm_password": confirm_password},
    )
    assert ok is is_valid, errors
