from flask import abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, logout_user
from splent_framework.utils.form_helpers import form_error, form_success

from app.features.auth.services import AuthenticationService
from app.features.profile import profile_bp
from app.features.profile.forms import (
    ChangePasswordForm,
    DisableTwoFactorForm,
    EnableTwoFactorForm,
    SessionActionForm,
    UserProfileForm,
)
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


@profile_bp.route("/profile/sessions", methods=["GET"])
@login_required
def active_sessions():
    current_token = session.get("session_token")
    sessions_list = authentication_service.get_active_sessions(current_user.id, current_token)
    other_sessions_count = sum(1 for s in sessions_list if s.session_token != current_token)
    return render_template(
        "profile/sessions.html",
        sessions=sessions_list,
        current_token=current_token,
        other_sessions_count=other_sessions_count,
        action_form=SessionActionForm(),
    )


@profile_bp.route("/profile/sessions/<int:session_id>/revoke", methods=["POST"])
@login_required
def revoke_session(session_id: int):
    form = SessionActionForm()
    if not form.validate_on_submit():
        flash("Invalid request.", "danger")
        return redirect(url_for("profile.active_sessions"))

    current_token = session.get("session_token")
    revoked, was_current = authentication_service.revoke_session_for_user(
        current_user.id,
        session_id,
        current_token,
    )
    if not revoked:
        abort(404)

    if was_current:
        session.pop("session_token", None)
        logout_user()
        flash("Your current session has been closed.", "info")
        return redirect(url_for("auth.login"))

    flash("Session revoked successfully.", "success")
    return redirect(url_for("profile.active_sessions"))


@profile_bp.route("/profile/sessions/revoke-others", methods=["POST"])
@login_required
def revoke_other_sessions():
    form = SessionActionForm()
    if not form.validate_on_submit():
        flash("Invalid request.", "danger")
        return redirect(url_for("profile.active_sessions"))

    current_token = session.get("session_token")
    revoked_count = authentication_service.revoke_other_sessions_for_user(current_user.id, current_token)
    flash(f"Closed {revoked_count} other active session(s).", "success")
    return redirect(url_for("profile.active_sessions"))


@profile_bp.route("/profile/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if request.method == "POST":
        if not form.validate_on_submit():
            return form_error("profile/change_password.html", form, form.errors)

        current_token = session.get("session_token")
        ok, error_msg, revoked_count = authentication_service.change_password(
            current_user,
            form.current_password.data,
            form.new_password.data,
            current_token,
        )
        if not ok:
            return form_error("profile/change_password.html", form, {"current_password": [error_msg]})

        msg = "Password updated successfully."
        if revoked_count > 0:
            msg += f" Closed {revoked_count} other active session(s)."
        flash(msg, "success")
        return redirect(url_for("profile.change_password"))

    return render_template("profile/change_password.html", form=form)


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
