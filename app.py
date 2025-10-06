from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import random

from models import db, User, Word, Game, Guess

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///guessword.db'
app.config['SECRET_KEY'] = 'secret-key'
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        if len(username) < 5 or len(password) < 5:
            flash('Username and password must be at least 5 characters.')
            return redirect(url_for('register'))
        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))
        hashed = generate_password_hash(password)
        new_user = User(username=username, password=hashed)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful. Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for('admin_report'))
    today = date.today()
    games_today = Game.query.filter_by(user_id=current_user.id, date=today).count()
    return render_template('game.html', games_today=games_today)

@app.route('/start_game', methods=['POST'])
@login_required
def start_game():
    today = date.today()
    games_today = Game.query.filter_by(user_id=current_user.id, date=today).count()
    if games_today >= 3:
        flash('Daily limit reached (3 games/day).')
        return redirect(url_for('dashboard'))

    word = random.choice(Word.query.all())
    new_game = Game(user_id=current_user.id, word_id=word.id)
    db.session.add(new_game)
    db.session.commit()
    session['game_id'] = new_game.id
    flash('New game started!')
    return redirect(url_for('play_game'))

@app.route('/play', methods=['GET', 'POST'])
@login_required
def play_game():
    game_id = session.get('game_id')
    if not game_id:
        flash('No active game. Start a new one.')
        return redirect(url_for('dashboard'))

    game = Game.query.get(game_id)
    target = game.word.text
    guesses = Guess.query.filter_by(game_id=game.id).all()

    if request.method == 'POST':
        guess_text = request.form['guess'].upper()
        if len(guess_text) != 5:
            flash('Guess must be 5 letters.')
            return redirect(url_for('play_game'))

        if len(guesses) >= 5:
            flash('You have used all 5 guesses.')
            game.status = 'lost'
            db.session.commit()
            return redirect(url_for('result', status='lost'))

        result = []
        for i, ch in enumerate(guess_text):
            if ch == target[i]:
                result.append('green')
            elif ch in target:
                result.append('orange')
            else:
                result.append('grey')

        new_guess = Guess(game_id=game.id, guess_text=guess_text, result=','.join(result))
        db.session.add(new_guess)
        db.session.commit()

        if guess_text == target:
            game.status = 'won'
            db.session.commit()
            return redirect(url_for('result', status='won'))

        if len(guesses) + 1 == 5:
            game.status = 'lost'
            db.session.commit()
            return redirect(url_for('result', status='lost'))

        return redirect(url_for('play_game'))

    return render_template('play.html', game=game, guesses=guesses, target=target, zip=zip)

@app.route('/result/<status>')
@login_required
def result(status):
    return render_template('result.html', status=status)

@app.route('/admin/report')
@login_required
def admin_report():
    if not current_user.is_admin:
        flash('Access denied.')
        return redirect(url_for('dashboard'))

    today = date.today()
    total_users = User.query.filter_by(is_admin=False).count()
    games_today = Game.query.filter_by(date=today).count()
    wins_today = Game.query.filter_by(status='won', date=today).count()
    return render_template('admin_report.html',
                           total_users=total_users,
                           games_today=games_today,
                           wins_today=wins_today)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
