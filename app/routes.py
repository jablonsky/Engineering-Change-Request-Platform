from app import app


@app.route('/')
@app.route('/index')
def index():

	return 'Engineering Change Request App'

	