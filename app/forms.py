from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import BooleanField, PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Optional, ValidationError, EqualTo, Length, URL
from app import db
from app.models import User




class LoginForm(FlaskForm):
	email = StringField('Email', validators=[DataRequired(), Email()])
	password = PasswordField('Password', validators=[DataRequired()])
	remember_me = BooleanField('Remember me')
	submit = SubmitField('Sign in')



class RegistrationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()]) 
    surname = StringField('Surname', validators=[DataRequired()]) 
    email = StringField('Email', validators=[DataRequired(), Email()]) # validate the email correct structure
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')]) # check thatboth passwords matches
    submit = SubmitField('Register')

    '''  validate email address that do not existi in the database '''
        
    def validate_email(self, email):
        user_email = db.session.scalar(sa.select(User).where(User.email == email.data))
        if user_email is not None:
            raise ValidationError('This email address is registered. Please login to access the PCAP service.')




class ContactForm(FlaskForm):
    name = StringField(
        'Your name ',
        validators=[DataRequired(), Length(max=80)],
        render_kw={'maxlength': 80}
    )
    email = StringField(
        'Email address',
        validators=[DataRequired(), Email(), Length(max=120)],
        render_kw={'maxlength': 120}
    )
    subject = StringField(
        'Subject',
        validators=[DataRequired(), Length(max=140)],
        render_kw={'maxlength': 140}
    )
    message = TextAreaField(
        'Message',
        validators=[DataRequired(), Length(max=2000)],
        render_kw={'maxlength': 2000}
    )
    submit = SubmitField('Send message')



class AvatarForm(FlaskForm):
    profile_image = FileField(
        'Profile picture',
        validators=[FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Only PNG, JPG or WEB images are allowed.')]
    )
    submit = SubmitField('Upload profile picture')



class EngineerProfileForm(FlaskForm):
    job_title = StringField('Job title', validators=[Optional(), Length(max=120)])
    department = StringField('Job title', validators=[Optional(), Length(max=120)])
    company = StringField('Company / Organisation', validators=[Optional(), Length(max=120)])
    location = StringField('Location', validators=[Optional(), Length(max=120)])
    
    engineering_focus = StringField('Engineering focus', validators=[Optional(), Length(max=255)])
    bio = TextAreaField('Professional bio', validators=[Optional(), Length(max=1000)])

    current_project = StringField('Current project', validators=[Optional(), Length(max=160)])
    project_goal = StringField('Project goal', validators=[Optional(), Length(max=255)])
    analysis_tools = StringField('Analyses tools', validators=[Optional(), Length(max=255)])
    report_signature = TextAreaField('Report signature', validators=[Optional(), Length(max=500)])
    
    website = StringField('Website / blog', validators=[Optional(),URL(), Length(max=255)])
    github = StringField('Github profile', validators=[Optional(),URL(), Length(max=255)])

    show_profile_publicly = BooleanField('Allow this profile to be visible in shared cases.')
    submit = SubmitField('Save profile')