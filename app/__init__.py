from flask import Flask

# create a flask application from the class
app = Flask(__name__)

# intentionally at the end
from app import routes

