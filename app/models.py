from datetime import datetime, timezone
from token import OP
from typing import Optional
import sqlalchemy as sa
import sqlalchemy.orm as so
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import login


# user login session
@login.user_loader
def load_user(id):
    return db.session.get(User, int(id))

''' define initial database structure '''

class User(UserMixin, db.Model):
    ''' Added UserMixin as Flask-Login Module  '''

    # __tablename__ = 'user' if name not defined different that class , the class name will taken for table name 

    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    name: so.Mapped[str] = so.mapped_column(sa.String(64), index=True, unique=True)
    surname: so.Mapped[str] = so.mapped_column(sa.String(64), index=True, unique=True)
    email: so.Mapped[str] = so.mapped_column(sa.String(120), index=True, unique=True)
    password_hash: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256))

    last_visit_time: so.Mapped[Optional[datetime]] = so.mapped_column(sa.DateTime(timezone=True))
    profile_image: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))

    job_title: so.Mapped[Optional[str]] = so.mapped_column(sa.String(120))
    department: so.Mapped[Optional[str]] = so.mapped_column(sa.String(120))
    company: so.Mapped[Optional[str]] = so.mapped_column(sa.String(120))
    location: so.Mapped[Optional[str]] = so.mapped_column(sa.String(120))

    engineering_focus: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))
    bio: so.Mapped[Optional[str]] = so.mapped_column(sa.Text())

    current_project: so.Mapped[Optional[str]] = so.mapped_column(sa.String(160))
    project_goal: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))
    analysis_tools: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))
    report_signature: so.Mapped[Optional[str]] = so.mapped_column(sa.Text())

    website: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))
    github: so.Mapped[Optional[str]] = so.mapped_column(sa.String(255))
    
    show_profile_publicly: so.Mapped[bool] = so.mapped_column(sa.Boolean(), default=False)



    def __repr__(self):
        return '<User {} >'.format(self.name, self.email)
    

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)



class ContactMessage(db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    name: so.Mapped[str] = so.mapped_column(sa.String(80))
    email: so.Mapped[str] = so.mapped_column(sa.String(120))
    subject: so.Mapped[str] = so.mapped_column(sa.String(140))
    message: so.Mapped[str] = so.mapped_column(sa.Text())
    created_at: so.Mapped[datetime] = so.mapped_column(index=True, default=lambda:datetime.now(timezone.utc))
    email_sent: so.Mapped[bool] = so.mapped_column(sa.Boolean(), default=False)
    email_error: so.Mapped[Optional[str]] = so.mapped_column(sa.Text())


    def __repr__(self):
        return f'<ContactMessage {self.subject}>'