from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from splent_framework.utils.form_helpers import form_error, form_success

from app.features.auth.services import AuthenticationService
from app.features.profile import profile_bp
from app.features.profile.forms import DisableTwoFactorForm, EnableTwoFactorForm, UserProfileForm
from app.features.profile.services import UserProfileService

authentication_service = AuthenticationService()
user_profile_service = UserProfileService()


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    profile = authentication_service.get_authenticated_user_profile()
    if not profile:
        return redirect(url_for("public.index"))

    # obj=profile prefills the form on GET; on POST it backfills any field
    # absent from the submitted data, so a partial edit keeps stored values.
    form = UserProfileForm(obj=profile)
    if request.method == "POST":
        result, errors = user_profile_service.update_profile(profile.id, form)
        if errors:
            return form_error("profile/edit.html", form, errors)
        return form_success("profile.edit_profile", "Profile updated successfully")

    return render_template("profile/edit.html", form=form)


@profile_bp.route("/profile/summary")
@login_required
def my_profile():
    page = request.args.get("page", 1, type=int)
    summary = user_profile_service.summary_for_user(current_user.id, page)
    return render_template(
        "profile/summary.html",
        user_profile=current_user.profile,
        user=current_user,
        **summary,
    )


def _get_or_create_pending_2fa_secret() -> str:
    pending = session.get("pending_2fa_secret")
    pending_uid = session.get("pending_2fa_user_id")
    if not pending or pending_uid != current_user.id:
        pending = authentication_service.generate_totp_secret()
        session["pending_2fa_secret"] = pending
        session["pending_2fa_user_id"] = current_user.id
    return pending


@profile_bp.route("/profile/2fa", methods=["GET", "POST"])
@login_required
def two_factor_settings():
    """Configure, activate or disable TOTP two-factor authentication (WI-200)."""
    if current_user.two_factor_enabled:
        disable_form = DisableTwoFactorForm()
        remaining_codes = authentication_service.get_remaining_recovery_codes_count(current_user.id)
        if request.method == "POST":
            if not disable_form.validate_on_submit():
                return render_template(
                    "profile/two_factor.html",
                    two_factor_enabled=True,
                    disable_form=disable_form,
                    remaining_codes=remaining_codes,
                )

            ok, error_msg = authentication_service.disable_two_factor(current_user, disable_form.code.data)
            if ok:
                flash("Two-factor authentication has been disabled.", "success")
                return redirect(url_for("profile.two_factor_settings"))

            disable_form.code.errors.append(error_msg)
            return render_template(
                "profile/two_factor.html",
                two_factor_enabled=True,
                disable_form=disable_form,
                remaining_codes=remaining_codes,
                error=error_msg,
            )

        return render_template(
            "profile/two_factor.html",
            two_factor_enabled=True,
            disable_form=disable_form,
            remaining_codes=remaining_codes,
        )

    secret = _get_or_create_pending_2fa_secret()
    otpauth_uri, qr_data_uri = authentication_service.build_totp_qr_data_uri(current_user.email, secret)
    enable_form = EnableTwoFactorForm()

    if request.method == "POST":
        if not enable_form.validate_on_submit():
            return render_template(
                "profile/two_factor.html",
                two_factor_enabled=False,
                enable_form=enable_form,
                secret=secret,
                otpauth_uri=otpauth_uri,
                qr_data_uri=qr_data_uri,
            )

        ok, recovery_codes, error_msg = authentication_service.enable_two_factor(
            current_user,
            secret,
            enable_form.code.data,
        )
        if ok:
            session.pop("pending_2fa_secret", None)
            session.pop("pending_2fa_user_id", None)
            flash("Two-factor authentication is now enabled. Save your recovery codes safely.", "success")
            return render_template(
                "profile/two_factor.html",
                two_factor_enabled=True,
                disable_form=DisableTwoFactorForm(),
                recovery_codes=recovery_codes,
                remaining_codes=len(recovery_codes),
            )

        enable_form.code.errors.append(error_msg)
        return render_template(
            "profile/two_factor.html",
            two_factor_enabled=False,
            enable_form=enable_form,
            secret=secret,
            otpauth_uri=otpauth_uri,
            qr_data_uri=qr_data_uri,
            error=error_msg,
        )

    return render_template(
        "profile/two_factor.html",
        two_factor_enabled=False,
        enable_form=enable_form,
        secret=secret,
        otpauth_uri=otpauth_uri,
        qr_data_uri=qr_data_uri,
    )
