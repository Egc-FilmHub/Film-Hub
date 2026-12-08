from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, Regexp


class UserProfileForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=100)])
    surname = StringField("Surname", validators=[DataRequired(), Length(max=100)])
    orcid = StringField(
        "ORCID",
        validators=[
            Optional(),
            Length(min=19, max=19, message="ORCID must have 16 numbers separated by dashes"),
            Regexp(r"^\d{4}-\d{4}-\d{4}-\d{4}$", message="Invalid ORCID format"),
        ],
    )
    affiliation = StringField("Affiliation", validators=[Optional(), Length(min=5, max=100)])
    submit = SubmitField("Save profile")


class EnableTwoFactorForm(FlaskForm):
    code = StringField(
        "Verification code",
        validators=[
            DataRequired(),
            Regexp(r"^\d{6}$", message="Enter a valid 6-digit verification code."),
        ],
    )
    submit = SubmitField("Activate 2FA")


class DisableTwoFactorForm(FlaskForm):
    code = StringField(
        "Current verification code",
        validators=[
            DataRequired(),
            Regexp(r"^\d{6}$", message="Enter a valid 6-digit verification code."),
        ],
    )
    submit = SubmitField("Disable 2FA")
