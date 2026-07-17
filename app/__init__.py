from flask import Flask
from flask_login import LoginManager
from config import Config
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate



# create a flask application from the class
app = Flask(__name__)
app.config.from_object(Config)
# SQL database settings , instance
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# initiate flask login manager
login = LoginManager(app)
# force user to be logged when accessing restricted pages
login.login_view = 'login'



# intentionally at the end
from app import routes, models

