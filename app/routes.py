import os
import select
from zoneinfo import available_timezones
from werkzeug.utils import secure_filename


from flask import render_template, flash, redirect, request, url_for, send_from_directory
from flask_login import login_user,logout_user, login_required, current_user
import sqlalchemy as sa

from app import app, db
from app.forms import LoginForm, RegistrationForm, ECRForm, ECRCommentForm
from app.models import User, EngineeringChangeRequest, ECRAttachment, ECRComment, ECRAuditLog

ECR_STATUS_LABELS = {
    'draft': 'Draft',
    'submitted': 'Submitted',
    'under_review': 'Under Review',
    'approved': 'Approved',
    'rejected': 'Rejected',
    'implemented': 'Implemented',
    'verification_pending': 'Verification Pending',
    'closed': 'Closed',
}


ECR_REVIEW_TRANSITIONS = {
    'submitted': [('under_review', 'Start review', 'btn-primary')],
    'under_review': [
        ('approved', 'Approve', 'btn-success'),
        ('rejected', 'Reject', 'btn-outline-danger'),
    ],
    'approved': [('implemented', 'Mark implemented', 'btn-primary')],
    'implemented': [('verification_pending', 'Start verification', 'btn-primary')],
    'verification_pending': [('closed', 'Close ECR', 'btn-success')],
}


ECR_STATUS_DETAILS = {
    'under_review': 'Review started by governance reviewer.',
    'approved': 'ECR approved for implementation.',
    'rejected': 'ECR rejected during review.',
    'implemented': 'Change marked as implemented.',
    'verification_pending': 'Change sent for verification evidence review.',
    'closed': 'ECR closed with completed governance record.',
}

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


def reports_required():

	if current_user.role not in ['manager', 'admin', 'super_user']:
		flash('Report access required.')
		return False
	return True


def user_can_view_ecr(ecr):

	return ecr.user_id == current_user.id or ecr.created_by_user_id == current_user.id or current_user.role in ['admin', 'super_user']

def get_accessible_ecr_or_redirect(ecr_id):
	ecr = db.session.get(EngineeringChangeRequest, ecr_id)

	if ecr is None or not user_can_view_ecr(ecr):
		flash('Engineering Change Request not found.')
		return None
	return ecr


def status_label(status):
	return ECR_STATUS_LABELS.get(status, status.replace('_', ' ').title())


def add_ecr_audit(ecr, action, detail=None, old_status=None, new_status=None):
	audit = ECRAuditLog(
		action=action,
		detail=detail,
		old_status=old_status,
		new_status=new_status,
		ecr_id=ecr.id,
		user_id=current_user.id
	)

	db.session.add(audit)


@app.context_processor
def inject_ecr_helpers():
	return dict(status_label=status_label)


@app.before_request
def restrict_manager_to_reports():

	if not current_user.is_authenticated:
		return None

	if current_user.role != 'manager':
		return None

	allowed_endpoints = ['reports', 'logout', 'static']

	if request.endpoint not in allowed_endpoints:
		flash('Manager access is limited to the reports page.')
		return redirect(url_for('reports'))

	return None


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

        if new_role not in ['user', 'manager', 'admin', 'super_user']:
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

		if user.role == 'manager':
			flash('Login successful. Welcome to your reports page.')
			return redirect(url_for('reports'))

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

	if current_user.role == 'manager':
		return redirect(url_for('reports'))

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

	attachment_counts = dict(attachment_count_rows) #type: ignore






	# everything what is not closed
	open_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.user_id == current_user.id,
			EngineeringChangeRequest.status != 'closed'
		)
	)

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


@app.route('/reports')
@login_required
def reports():

	if not reports_required():
		return redirect(url_for('dashboard'))

	total_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest)
	) or 0

	open_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.status != 'closed'
		)
	) or 0

	closed_ecr_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(EngineeringChangeRequest).where(
			EngineeringChangeRequest.status == 'closed'
		)
	) or 0

	attachment_count = db.session.scalar(
		sa.select(sa.func.count()).select_from(ECRAttachment)
	) or 0

	status_counts = dict(db.session.execute(
		sa.select(
			EngineeringChangeRequest.status,
			sa.func.count(EngineeringChangeRequest.id)
		)
		.group_by(EngineeringChangeRequest.status)
	).all())

	priority_counts = dict(db.session.execute(
		sa.select(
			EngineeringChangeRequest.priority,
			sa.func.count(EngineeringChangeRequest.id)
		)
		.group_by(EngineeringChangeRequest.priority)
	).all())

	max_status_count = max(status_counts.values(), default=0)
	status_chart = []

	for status, label in ECR_STATUS_LABELS.items():
		count = status_counts.get(status, 0)
		status_chart.append({
			'key': status,
			'label': label,
			'count': count,
			'percent': round((count / max_status_count) * 100) if max_status_count else 0
		})

	priority_labels = {
		'low': 'Low',
		'medium': 'Medium',
		'high': 'High',
		'critical': 'Critical'
	}

	max_priority_count = max(priority_counts.values(), default=0)
	priority_chart = []

	for priority, label in priority_labels.items():
		count = priority_counts.get(priority, 0) # pyright: ignore
		priority_chart.append({
			'key': priority,
			'label': label,
			'count': count,
			'percent': round((count / max_priority_count) * 100) if max_priority_count else 0
		})

	recent_ecrs = db.session.scalars(
		sa.select(EngineeringChangeRequest)
		.order_by(EngineeringChangeRequest.created_at.desc())
		.limit(8)
	).all()


	closed_duration_rows = db.session.execute(
		sa.select(EngineeringChangeRequest.created_at, ECRAuditLog.created_at)
	.join(ECRAuditLog, ECRAuditLog.ecr_id == EngineeringChangeRequest.id)
	.where(
		ECRAuditLog.action == 'status_changed',
		ECRAuditLog.new_status == 'closed'
	)).all()


	closed_duration_days = [
		(closed_at - created_at).total_seconds() / 86400
		for created_at, closed_at in closed_duration_rows
	]

	average_time_to_close_days = None

	if closed_duration_days:
		average_time_to_close_days = round(sum(closed_duration_days) / len(closed_duration_days),1)



	return render_template(
		'reports.html',
		title='Reports',
		total_ecr_count=total_ecr_count,
		open_ecr_count=open_ecr_count,
		closed_ecr_count=closed_ecr_count,
		attachment_count=attachment_count,
		status_chart=status_chart,
		priority_chart=priority_chart,
		recent_ecrs=recent_ecrs,
		average_time_to_close_days=average_time_to_close_days,
		closed_duration_count=len(closed_duration_days)
	)



@app.route('/ecr/review')
@login_required
def review_queue():

	if not review_required():
		return redirect(url_for('dashboard'))

	review_statuses = [
		'submitted',
		'under_review',
		'approved',
		'implemented',
		'verification_pending'
	]

	filter_statuses = review_statuses + ['closed']

	selected_status = request.args.get('status', '')
	selected_limit = request.args.get('limit', '')

	query = sa.select(EngineeringChangeRequest)

	if selected_status in filter_statuses:
		query = query.where(EngineeringChangeRequest.status == selected_status)
	else:
		query = query.where(EngineeringChangeRequest.status.in_(review_statuses))

	query = query.order_by(EngineeringChangeRequest.created_at.desc())

	if selected_limit in ['20', '50', '100']:
		query = query.limit(int(selected_limit))

	submitted_ecrs = db.session.scalars(query).all()


	return render_template(
		'review_queue.html', 
		title='Review Queue', 
		submitted_ecrs=submitted_ecrs,
		selected_status=selected_status,
		selected_limit=selected_limit
		)



@app.route('/ecr/new', methods=['GET', 'POST'])
@login_required
def create_ecr():

	form = ECRForm()

	if form.validate_on_submit():
		ecr = EngineeringChangeRequest(
			title=form.title.data,
			reason = form.reason.data,
			status = 'draft',
			priority=form.priority.data,
			user_id=current_user.id,
			created_by_user_id=current_user.id
		)

		db.session.add(ecr)
		db.session.flush()
		add_ecr_audit(ecr, 'created', 'ECR draft created.')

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
				stage_at_upload=ecr.status,
				ecr_id=ecr.id,
				user_id=current_user.id
			)

			db.session.add(attachment)
			add_ecr_audit(ecr, 'attachment_uploaded', f'Attachment uploaded: {original_filename}' )
		db.session.commit()



		if uploaded_file:
			flash('Engineering Change Request created successfully with attachment.')
		else:
			flash('Engineering Change Request created successfully.')

		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	return render_template('create_ecr.html', title='Create ECR', form=form)



@app.route('/ecr/<int:ecr_id>')
@login_required
def ecr_detail(ecr_id):

	ecr = get_accessible_ecr_or_redirect(ecr_id)
	if ecr is None:
		return redirect(url_for('dashboard'))

	attachments = db.session.scalars(
		sa.select(ECRAttachment).where(ECRAttachment.ecr_id == ecr.id)
		.order_by(ECRAttachment.upload_at.desc())
	).all()


	comments = db.session.scalars(
		sa.select(ECRComment).where(ECRComment.ecr_id == ecr.id)
		.order_by(ECRComment.created_at.asc())
	).all()


	audit_logs = db.session.scalars(
		sa.select(ECRAuditLog).where(ECRAuditLog.ecr_id == ecr.id)
		.order_by(ECRAuditLog.created_at.desc())
	).all()

	available_transitions = []

	if current_user.role in ['admin', 'super_user']:
		available_transitions = ECR_REVIEW_TRANSITIONS.get(ecr.status, [])

	transfer_owner_candidates = []
	if current_user.role in ['admin', 'super_user'] and ecr.status != 'closed':
		transfer_owner_candidates = db.session.scalars(
			sa.select(User)
			.where(
				User.active == True,
				User.role.in_(['admin', 'user']),
				User.id != ecr.user_id
			)
			.order_by(User.surname, User.name)
		).all()


	return render_template(
        'ecr_detail.html',
        title='ECR Detail',
        ecr=ecr,
        attachments=attachments,
		comments=comments,
		audit_logs=audit_logs,
		comment_form=ECRCommentForm(),
		available_transitions=available_transitions,
		transfer_owner_candidates=transfer_owner_candidates
    )

@app.route('/ecr/<int:ecr_id>/attachment/<int:attachment_id>/open')
@login_required
def open_ecr_attachment(ecr_id, attachment_id):

	ecr = get_accessible_ecr_or_redirect(ecr_id)
	if ecr is None:
		return redirect(url_for('dashboard'))

	attachment = db.session.get(ECRAttachment, attachment_id)

	if attachment is None or attachment.ecr_id != ecr.id:
		flash('Attachment not found for this Engineering Change Request.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	return send_from_directory(
		app.config['UPLOAD_FOLDER'],
		attachment.stored_filename,
		download_name=attachment.original_filename,
		as_attachment=False
	)

@app.route('/ecr/<int:ecr_id>/attachment/add', methods=['POST'])
@login_required
def add_ecr_attachment(ecr_id):

	ecr = get_accessible_ecr_or_redirect(ecr_id)
	if ecr is None:
		return redirect(url_for('dashboard'))

	uploaded_file = request.files.get('attachment')

	if uploaded_file is None or uploaded_file.filename == '':
		flash('Please choose a file before uploading evidence.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	original_filename = uploaded_file.filename
	safe_filename = secure_filename(original_filename)

	if '.' not in safe_filename:
		flash('Attachment must have a valid file extension.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	allowed_extensions = [
		'jpg', 'jpeg', 'png', 'webp',
		'pdf',
		'doc', 'docx',
		'xls', 'xlsx',
		'csv',
		'txt'
	]

	file_type = safe_filename.rsplit('.',1)[-1].lower()

	if file_type not in allowed_extensions:
		flash('Only images, PDF, Word, Excel, CSV, or text files are allowed.')
		return redirect(url_for('ecr_detail',ecr_id=ecr.id))

	stored_filename = f'ecr_{ecr.id}_{safe_filename}'
	uploaded_path = os.path.join(app.config['UPLOAD_FOLDER'], stored_filename)

	os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
	uploaded_file.save(uploaded_path)

	attachment = ECRAttachment(
		original_filename=original_filename,
		stored_filename=stored_filename,
		file_type=file_type,
		stage_at_upload=ecr.status,
		ecr_id=ecr.id,
		user_id=current_user.id
	)

	db.session.add(attachment)
	add_ecr_audit(ecr, 'evidence_uploaded', f'Evidence uploaded: {original_filename}')
	db.session.commit()

	flash('Evidence file uploaded successfully.')
	return redirect(url_for('ecr_detail', ecr_id=ecr.id))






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
		ecr.priority = form.priority.data
		add_ecr_audit(ecr,'updated', 'Draft ECR details updated.')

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
				stage_at_upload=ecr.status,
				ecr_id=ecr.id,
				user_id=current_user.id
			)

			db.session.add(attachment)
			add_ecr_audit(ecr, 'attachment_uploaded', f'Attachment uploaded: {original_filename}')

		db.session.commit()

		if uploaded_file:
			flash('Engineering Change Request updated successfully with attachment.')
		else:
			flash('Engineering Change Request updated successfully.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	form.title.data = ecr.title
	form.reason.data = ecr.reason
	form.priority.data = ecr.priority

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

	old_status = ecr.status
	ecr.status = 'submitted'

	add_ecr_audit(ecr, 'status_changed', 'ECR submitted for review.', old_status=old_status, new_status=ecr.status)

	db.session.commit()

	flash('Engineering Change Request submitted for review.')
	return redirect(url_for('ecr_detail', ecr_id=ecr.id))


@app.route('/ecr/<int:ecr_id>/comment>', methods=['Post'])
@login_required
def add_ecr_comment(ecr_id):

	ecr = get_accessible_ecr_or_redirect(ecr_id)

	if ecr is None:
		return redirect(url_for('dashboard'))

	form = ECRCommentForm()

	if form.validate_on_submit():
		comment = ECRComment(
			body=form.body.data,
			ecr_id=ecr.id,
			user_id=current_user.id
		)

		db.session.add(comment)
		add_ecr_audit(ecr, 'comment_added', 'Comment added to ECR discussion.')
		db.session.commit()
		flash('Comment added to ECR discussion.')
	else:
		flash('Comment cannot be empty and must be less than 1200 characters.')

	return redirect(url_for('ecr_detail', ecr_id=ecr.id))

@app.route('/ecr/<int:ecr_id>/status/<new_status>', methods=['POST'])
@login_required
def update_ecr_status(ecr_id, new_status):

	if not review_required():
		return redirect(url_for('dashboard'))

	ecr = get_accessible_ecr_or_redirect(ecr_id)

	if ecr is None:
		return redirect(url_for('review_queue'))

	allowed_statuses = [
		transition[0] for transition in ECR_REVIEW_TRANSITIONS.get(ecr.status, [])
	]

	if new_status not in allowed_statuses:
		flash('This status change is not allowed from the current ECR status.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	old_status = ecr.status
	ecr.status = new_status

	add_ecr_audit(ecr, 'status_changed',
			    ECR_STATUS_DETAILS.get(new_status, f'Status changed to {status_label(new_status)}.'),
				old_status=old_status,
				new_status=new_status
				)

	db.session.commit()
	flash(f'ECR status updated to {status_label(new_status)}.')

	return redirect(url_for('ecr_detail', ecr_id=ecr.id))


@app.route('/ecr/<int:ecr_id>/priority', methods=['POST'])
@login_required
def update_ecr_priority(ecr_id):

	if not review_required():
		return redirect(url_for('dashboard'))

	ecr = get_accessible_ecr_or_redirect(ecr_id)

	if ecr is None:
		return redirect(url_for('review_queue'))

	if ecr.status == 'closed':
		flash('Priority cannot be changed after the ECR is closed.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	allowed_priorities = ['low', 'medium', 'high', 'critical']
	new_priority = request.form.get('priority', '')

	if new_priority not in allowed_priorities:
		flash('Selected priority is not valid.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	old_priority = ecr.priority
	ecr.priority = new_priority

	add_ecr_audit(
		ecr,
		'priority_changed',
		f'Priority changed from {old_priority.title()} to {new_priority.title()}.'
	)

	db.session.commit()
	flash(f'Priority updated to {new_priority.title()}')
	return redirect(url_for('ecr_detail', ecr_id=ecr.id))


@app.route('/ecr/<int:ecr_id>/transfer-owner', methods=['POST'])
@login_required
def transfer_ecr_owner(ecr_id):

	if current_user.role not in ['admin', 'super_user']:
		flash('Only admin or super user can transfer ECR ownership.')
		return redirect(url_for('dashboard'))
		
	ecr = get_accessible_ecr_or_redirect(ecr_id)

	if ecr is None:
		return redirect(url_for('review_queue'))
  
	if ecr.status == 'closed':
		flash('Closed ECR status cannot be changed.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	new_owner_id = request.form.get('new_owner_id', type=int)
	if new_owner_id is None:
		flash('Please select a new owner.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))
	
	new_owner = db.session.get(User, new_owner_id)

	if new_owner is None:
		flash('Selected owner was not found.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	if not new_owner.active:
		flash('Selected owner is not active.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	if new_owner.role in ['manager', 'super_user']:
		flash('ECR ownership can only be transferred to an active user or admin.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	if new_owner.id == ecr.user_id:
		flash('Selected user is already the current owner.')
		return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	old_owner = ecr.owner
	ecr.user_id = new_owner.id

	add_ecr_audit(
		ecr,
		'ownership_transferred', 
		f'Ownership transferred from {old_owner.name} {old_owner.surname} to {new_owner.name} {new_owner.surname}.'
	)

	db.session.commit()
	flash(f'ECR ownership transferred to {new_owner.name} {new_owner.surname}.')
	return redirect(url_for('ecr_detail', ecr_id=ecr.id))

	



@app.route('/logout')
def logout():

	logout_user()
	flash('You have been signed out.')
	return redirect(url_for('index'))
