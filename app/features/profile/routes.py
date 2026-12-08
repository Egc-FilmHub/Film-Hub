from flask import abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, logout_user
from splent_framework.utils.form_helpers import form_error, form_success

from app.features.auth.services import AuthenticationService
from app.features.profile import profile_bp
from app.features.profile.forms import ChangePasswordForm, SessionActionForm, UserProfileForm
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
