import os
from werkzeug.utils import secure_filename


from flask import render_template, flash, redirect, request, url_for
from flask_login import login_user,logout_user, login_required, current_user
import sqlalchemy as sa

from app import app, db
from app.forms import LoginForm, RegistrationForm, ECRForm
from app.models import User, EngineeringChangeRequest, ECRAttachment


def super_user_required():

	if current_user.role != 'super_user':
		flash('Super user access required.')
		return False
	return True



def admin_required():

	if current_user.role != 'admin':
		flash('Admin access required.')
		return False
	return True


def review_required():

	if current_user.role not in ['admin', 'super_user']:
		flash('Review access required.')
		return False
	return True



@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
def manage_users():

    if not super_user_required():
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        user_id = request.form.get('user_id', type=int)
        new_role = request.form.get('role')

        user = db.session.get(User, user_id)

        if user is None:
            flash('User not found.')
            return redirect(url_for('manage_users'))

        if user.id == current_user.id:
            flash('You cannot change your own super user role from this page.')
            return redirect(url_for('manage_users'))

        if new_role not in ['user', 'admin', 'super_user']:
            flash('Invalid role selected.')
            return redirect(url_for('manage_users'))

        user.role = new_role
        db.session.commit()

        flash(f'Role updated for {user.name} {user.surname}.')
        return redirect(url_for('manage_users'))

    users = db.session.scalars(
        sa.select(User).order_by(User.surname, User.name)
    ).all()

    return render_template(
        'manage_users.html',
        title='Manage Users',
        users=users
    )




@app.route('/')
@app.route('/index')
def index():

	return render_template('index.html')

@app.route('/workflow')
def workflow():

	return render_template('workflow.html', title='Workflow Strategy')


@app.route('/roadmap')
def roadmap():

	return render_template('roadmap.html', title='Project Roadmap')



@app.route('/login', methods=['GET', 'POST'])
def login():

	form = LoginForm()

	if form.validate_on_submit(): # checking if the form validate correctly = True

		user = db.session.scalar(sa.select(User).where(User.email==form.email.data.lower()))

		if user is None:
			flash('Invalid email or password')
			return redirect(url_for('login'))

		if not user.check_password(form.password.data):
			flash('Invalid email or password')
			return redirect(url_for('login'))

		login_user(user, remember=form.remember_me.data)
		flash('Login successful. Welcome to your dashboard.')
		return redirect(url_for('dashboard'))

	return render_template('login.html', title='Sign in', form=form)



@app.route('/register', methods=['GET', 'POST'])
def register():

	form = RegistrationForm()

	if form.validate_on_submit():

		user = User(
			name = form.name.data,
			surname = form.surname.data,
			email = form.email.data.lower(),
			role = 'user',
			active = True)

		user.set_password(form.password.data)

		db.session.add(user)
		db.session.commit()

		flash(' Your account has been created. You can now sign in.')
		return redirect(url_for('login'))

	return render_template('register.html', title='Register', form=form)


@app.route('/dashboard')
@login_required # protects the dashboard so only logged-in users can open it !
def dashboard():

	# count total ecrs for user and display in the dashboard page
	total_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.user_id == current_user.id
		)
	)

	# count all ecr-drafts and display on dashboard page
	draft_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.user_id==current_user.id,
			EngineeringChangeRequest.status=='draft'
			)
	)

	submitted_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.user_id == current_user.id,
			EngineeringChangeRequest.status == 'submitted'
		)
	)

	my_ecrs = db.session.scalars(
		sa.select(EngineeringChangeRequest)
		.where(EngineeringChangeRequest.user_id==current_user.id)
		.order_by(EngineeringChangeRequest.created_at.desc())
	).all()

	attachment_count_rows = db.session.execute(
		sa.select(
			ECRAttachment.ecr_id,
			sa.func.count(ECRAttachment.id)
		)
		.where(ECRAttachment.user_id == current_user.id)
		.group_by(ECRAttachment.ecr_id)
	).all()

	attachment_counts = dict(attachment_count_rows)




	# draft ecr is treated as open ecr 
	open_ecr_count = draft_ecr_count

	return render_template(
		'dashboard.html',
		title='Dashboard',
		total_ecr_count=total_ecr_count,
		draft_ecr_count=draft_ecr_count,
		open_ecr_count=open_ecr_count,
		my_ecrs=my_ecrs,
		attachment_counts=attachment_counts,
		submitted_ecr_count=submitted_ecr_count
		)



@app.route('/ecr/review')
@login_required
def review_queue():

	if not review_required():
		return redirect(url_for('dashboard'))

	submitted_ecrs = db.session.scalars(
		sa.select(EngineeringChangeRequest)
		.where(EngineeringChangeRequest.status == 'submitted')
		.order_by(EngineeringChangeRequest.created_at.desc())
	).all()

	return render_template('review_queue.html', title='Review Queue', submitted_ecrs=submitted_ecrs)






@app.route('/ecr/new', methods=['GET', 'POST'])
@login_required
def create_ecr():

	form = ECRForm()

	if form.validate_on_submit():
		ecr = EngineeringChangeRequest(
			title=form.title.data,
			reason = form.reason.data,
			status = 'draft',
			user_id=current_user.id
		)
		db.session.add(ecr)
		db.session.commit()

		uploaded_file = form.attachment.data

		if uploaded_file:
			original_filename = uploaded_file.filename
			safe_filename = secure_filename(original_filename)

			stored_filename = f'ecr_{ecr.id}_{safe_filename}'
			uploaded_path = os.path.join(app.config['UPLOAD_FOLDER'], stored_filename)
			os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
			uploaded_file.save(uploaded_path)

			attachment = ECRAttachment(
				original_filename=original_filename,
				stored_filename=stored_filename,
				file_type=safe_filename.rsplit('.',1)[-1].lower(),
				ecr_id=ecr.id,
				user_id=current_user.id
			)

			db.session.add(attachment)
			db.session.commit()



		if uploaded_file:
			flash('Engineering Change Request created successfully with attachment.')
		else:
			flash('Engineering Change Request created successfuly.')

		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	return render_template('create_ecr.html', title='Create ECR', form=form)



@app.route('/ecr/<int:ecr_id>')
@login_required
def ecr_detail(ecr_id):

    ecr = db.session.scalar(
        sa.select(EngineeringChangeRequest).where(
            EngineeringChangeRequest.id == ecr_id,
            EngineeringChangeRequest.user_id == current_user.id
        )
    )

    if ecr is None:
        flash('Engineering Change Request not found.')
        return redirect(url_for('dashboard'))

    attachments = db.session.scalars(
        sa.select(ECRAttachment).where(
            ECRAttachment.ecr_id == ecr.id,
            ECRAttachment.user_id == current_user.id
        )
    ).all()

    return render_template(
        'ecr_detail.html',
        title='ECR Detail',
        ecr=ecr,
        attachments=attachments
    )


@app.route('/ecr/<int:ecr_id>/edit', methods=['POST', 'GET'])
@login_required
def edit_ecr(ecr_id):

	ecr = db.session.scalar(
		sa.select(EngineeringChangeRequest).where(
			EngineeringChangeRequest.id == ecr_id,
			EngineeringChangeRequest.user_id == current_user.id
		)
	)

	if ecr is None:
			flash('Engineering Change Request not found.')
			return redirect(url_for('dashboard'))
	
	if ecr.status != 'draft':
		flash('Only draft ECRs can be edited.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	form = ECRForm()

	if form.validate_on_submit():
		ecr.title = form.title.data
		ecr.reason = form.reason.data

		uploaded_file = form.attachment.data

		if uploaded_file:
			original_filename = uploaded_file.filename
			safe_filename = secure_filename(original_filename)

			stored_filename = f'ecr_{ecr.id}_{safe_filename}'
			uploaded_path = os.path.join(app.config['UPLOAD_FOLDER'], stored_filename)

			os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
			uploaded_file.save(uploaded_file)

			attachment = ECRAttachment(
				original_filename=original_filename,
				stored_filename=stored_filename,
				file_type=safe_filename.rsplit('.',1)[-1].lower(),
				ecr_id=ecr.id,
				user_id=current_user.id
			)

			db.session.add(attachment)

		db.session.commit()

		if uploaded_file:
			flash('Engineering Change Request updated successfully with attachment.')
		else:
			flash('Engineering Change Request updated successfully.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	form.title.data = ecr.title
	form.reason.data = ecr.reason

	return render_template('edit_ecr.html', title='Edit ECR', form=form, ecr=ecr)




@app.route('/ecr/<int:ecr_id>/submit', methods=['POST'])
@login_required
def submit_ecr(ecr_id):

	ecr = db.session.scalar(
		sa.select(EngineeringChangeRequest).where(
			EngineeringChangeRequest.id == ecr_id,
			EngineeringChangeRequest.user_id == current_user.id
		)
	)

	if ecr is None:
		flash('Engineering Change Request not found.')
		return redirect(url_for('dashboard'))

	if ecr.status != 'draft':
		flash('Only draft ECRs can be submitted for review.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	ecr.status = 'submitted'
	db.session.commit()

	flash('Engineering Change Request submitted for review.')
	return redirect(url_for('ecr_detail', ecr_id=ecr.id))




@app.route('/logout')
def logout():

	logout_user()
	flash('You have been signed out.')
	return redirect(url_for('index'))
