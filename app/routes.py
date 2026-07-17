from app import app
from flask import render_template, flash, redirect

from app.forms import LoginForm


@app.route('/')
@app.route('/index')
def index():

	return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():

	form = LoginForm()
	if form.validate_on_submit(): # checking if the form validate correctly = True
		flash('Login sucessful for user:  {}, remember_me={}'.format(form.email.data, form.remember_me.data))
		redirect('/index')

	return render_template('login.html', title='Sign in', form=form)


@app.route('/register', methods=['GET', 'POST'])
def register():

	return render_template('register.html')

@app.route('/dashboard')
def dashboard():

	return render_template('dashboard.html')
