import os
import csv
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge

app = Flask(__name__)
app.secret_key = 'supersecretkey'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024  # 20 KB
# Ensure the upload folder exists
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# Mock user database
USERS = {
    "admin": "rootroot",
    "user": "Pass1234"
}

@app.errorhandler(413)
@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    """Handles the error for files that are too large."""
    flash('File is too large. Only files up to 20 KB are allowed.', 'danger')
    # Redirect back to the dashboard if the user is logged in
    if 'username' in session:
        return redirect(url_for('dashboard'))
    # Otherwise, redirect to login (in case they somehow trigger this without being logged in)
    return redirect(url_for('login'))

def allowed_file(filename):
    """Checks if the file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in {'csv'}

@app.route('/', methods=['GET', 'POST'])
def login():
    """Handles the login page and authentication."""
    if 'username' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Validation
        if not username:
            flash('Username is required.', 'danger')
            return redirect(url_for('login'))
        if not password:
            flash('Password is required.', 'danger')
            return redirect(url_for('login'))
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'danger')
            return redirect(url_for('login'))

        # Check user credentials
        if username in USERS and USERS[username] == password:
            session['username'] = username
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        elif username not in USERS:
            flash('User does not exist.', 'danger')
        else:
            flash('Incorrect password.', 'danger')

    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    """Handles file uploading and CSV data display."""
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        # Check if the post request has the file part
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['file']
        # If the user does not select a file, the browser submits an
        # empty file without a filename.
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            session['filepath'] = filepath
            flash('File successfully uploaded', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Only CSV files are allowed', 'danger')
            return redirect(request.url)

    data = []
    headers = []
    if 'filepath' in session and os.path.exists(session['filepath']):
        try:
            with open(session['filepath'], 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                data = list(reader)
        except Exception as e:
            flash(f'Error reading CSV file: {e}', 'danger')


    return render_template('dashboard.html', headers=headers, data=data)


@app.route('/logout')
def logout():
    """Logs the user out."""
    session.pop('username', None)
    session.pop('filepath', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, port=5001)
