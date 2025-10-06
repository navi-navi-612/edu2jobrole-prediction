from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-super-secret-key-change-this'
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///edu2job.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# USER MODEL
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    profile_completed = db.Column(db.Boolean, default=False)
    name = db.Column(db.String(100))
    mobile_number = db.Column(db.String(20))
    institute_university = db.Column(db.String(120))
    degree = db.Column(db.String(50))
    branch = db.Column(db.String(50))

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

# HISTORY MODEL
class PredictionHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.String(32))
    degree = db.Column(db.String(50))
    major = db.Column(db.String(100))
    cgpa = db.Column(db.Float)
    skills = db.Column(db.String(256))
    predicted_role = db.Column(db.String(100))
    confidence = db.Column(db.Float)

# DB INIT ONLY ONCE
with app.app_context():
    db.create_all()

# ROUTES FOR PAGES
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/profile-setup')
def profile_setup():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user = User.query.get(session['user_id'])
    return render_template('profile_setup.html', user=user)

@app.route('/profile')
def profile_view():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('profile_view.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    user = User.query.get(session['user_id'])
    if not user.profile_completed:
        return redirect(url_for('profile_setup'))
    return render_template('dashboard.html', user=user)

@app.route('/new-prediction')
def new_prediction_page():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('new_prediction.html')

@app.route('/prediction_result')
def prediction_result():
    return render_template('prediction_result.html')

@app.route('/delete_prediction/<int:id>', methods=['POST'])
def delete_prediction(id):
    prediction = PredictionHistory.query.get(id)
    if prediction:
        db.session.delete(prediction)
        db.session.commit()
        return '', 204
    return 'Not found', 404

@app.route('/history')
def show_history():
    return render_template('history.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# API ROUTES
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'message': 'Email already registered'})
        user = User(email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Registration successful'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['logged_in'] = True
            redirect_url = '/profile-setup' if not user.profile_completed else '/dashboard'
            return jsonify({'success': True, 'redirect': redirect_url})
        else:
            return jsonify({'success': False, 'message': 'Invalid credentials'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/profile-setup', methods=['POST'])
def save_profile():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    try:
        data = request.get_json()
        user = User.query.get(session['user_id'])
        first_name = data.get('firstName', '').strip()
        last_name = data.get('lastName', '').strip()
        user.name = f"{first_name} {last_name}".strip()
        user.email = data.get('email', user.email)
        user.mobile_number = data.get('mobile', '')
        user.institute_university = data.get('institute', '')
        user.degree = data.get('degree', '')
        user.branch = data.get('branch', '')
        user.profile_completed = True
        db.session.commit()
        return jsonify({'success': True, 'message': 'Profile updated successfully!'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/profile', methods=['GET'])
def get_profile():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'success': False, 'message': 'User not found'}), 404
    name_parts = user.name.split(' ') if user.name else ['', '']
    first_name = name_parts[0] if len(name_parts) > 0 else ''
    last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
    return jsonify({
        'success': True,
        'user': {
            'firstName': first_name,
            'lastName': last_name,
            'email': user.email or '',
            'mobile': user.mobile_number or '',
            'institute': user.institute_university or '',
            'degree': user.degree or '',
            'branch': user.branch or ''
        }
    })

@app.route('/api/predict-career', methods=['POST'])
def predict_career():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    try:
        data = request.get_json()
        degree = data.get('degree', '').lower()
        major = data.get('major', '').lower()
        cgpa = float(data.get('cgpa', 0))
        skills = data.get('skills', '').lower()

        # Job roles candidates and reasons
        candidates = []
        
        # Data Scientist
        ds_score = 65
        ds_reason = []
        if 'data science' in major or 'machine learning' in skills:
            ds_score += 20
            ds_reason.append("Your major or skills include Data Science or Machine Learning.")
        if cgpa >= 9.0:
            ds_score += 5
            ds_reason.append("A high CGPA increases suitability.")
        elif cgpa >= 8.0:
            ds_score += 3
        elif cgpa < 6.0:
            ds_score -= 10
            ds_reason.append("A lower CGPA reduces suitability.")
        candidates.append({'role': 'Data Scientist', 'confidence': ds_score, 'explanation': " ".join(ds_reason)})

        # Full Stack Developer
        fs_score = 65
        fs_reason = []
        if 'web' in skills or 'javascript' in skills:
            fs_score += 18
            fs_reason.append("Skills in web development/JavaScript match this job.")
        if cgpa >= 9.0:
            fs_score += 5
        elif cgpa >= 8.0:
            fs_score += 3
        elif cgpa < 6.0:
            fs_score -= 10
            fs_reason.append("A lower CGPA reduces suitability.")
        candidates.append({'role': 'Full Stack Developer', 'confidence': fs_score, 'explanation': " ".join(fs_reason)})

        # Project Manager
        pm_score = 65
        pm_reason = []
        if 'project' in skills and 'management' in skills:
            pm_score += 20
            pm_reason.append("Project and management skills are a strong fit.")
        if cgpa >= 9.0:
            pm_score += 5
        elif cgpa >= 8.0:
            pm_score += 3
        elif cgpa < 6.0:
            pm_score -= 10
            pm_reason.append("A lower CGPA reduces suitability.")
        candidates.append({'role': 'Project Manager', 'confidence': pm_score, 'explanation': " ".join(pm_reason)})

        # Cloud Engineer
        ce_score = 65
        ce_reason = []
        if 'aws' in skills or 'cloud' in skills:
            ce_score += 15
            ce_reason.append("Skills in AWS/cloud are a strong match for this job.")
        if cgpa >= 9.0:
            ce_score += 5
        elif cgpa >= 8.0:
            ce_score += 3
        elif cgpa < 6.0:
            ce_score -= 10
            ce_reason.append("A lower CGPA reduces suitability.")
        candidates.append({'role': 'Cloud Engineer', 'confidence': ce_score, 'explanation': " ".join(ce_reason)})

        # Software Developer (default)
        sd_score = 70
        sd_reason = ["Your background matches well for developer roles."]
        if cgpa >= 9.0:
            sd_score += 5
        elif cgpa >= 8.0:
            sd_score += 3
        elif cgpa < 6.0:
            sd_score -= 10
            sd_reason.append("A lower CGPA reduces suitability.")
        candidates.append({'role': 'Software Developer', 'confidence': sd_score, 'explanation': " ".join(sd_reason)})

        # Sort and select top 3
        top3 = sorted(candidates, key=lambda x: x['confidence'], reverse=True)[:3]
        # Save best prediction to history as before
        best = top3[0]
        hist = PredictionHistory(
            user_id=session['user_id'],
            date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            degree=degree, major=major, cgpa=cgpa, skills=skills,
            predicted_role=best['role'], confidence=best['confidence']
        )
        db.session.add(hist)
        db.session.commit()

        return jsonify({
            'success': True,
            'top_roles': top3,
            'message': 'Top 3 career suggestions generated successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/history')
def get_history():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    user_history = PredictionHistory.query.filter_by(user_id=session['user_id']).order_by(PredictionHistory.date.desc()).all()
    result = []
    for h in user_history:
        result.append({
            "id": h.id,  # ADDED: return ID so delete works!
            "date": h.date,
            "degree": h.degree,
            "major": h.major,
            "cgpa": h.cgpa,
            "skills": h.skills,
            "predicted_role": h.predicted_role,
            "confidence": h.confidence
        })
    return jsonify(result)

@app.route('/api/history/role-counts')
def history_role_counts():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    from collections import Counter
    user_history = PredictionHistory.query.filter_by(user_id=session['user_id']).all()
    role_counts = Counter([h.predicted_role for h in user_history])
    return jsonify({
        'labels': list(role_counts.keys()),
        'counts': list(role_counts.values())
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)