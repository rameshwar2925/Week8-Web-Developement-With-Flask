from flask import Flask, render_template_string, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


# -------------------------
# DATABASE MODELS
# -------------------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -------------------------
# HOME PAGE
# -------------------------

@app.route("/")
def home():
    posts = Post.query.order_by(Post.date.desc()).all()

    html = """
    <h1>🌟 Personal Blog</h1>

    {% if current_user.is_authenticated %}
    Welcome {{current_user.username}}
    <a href="/logout">Logout</a> |
    <a href="/create">New Post</a>
    {% else %}
    <a href="/login">Login</a> |
    <a href="/register">Register</a>
    {% endif %}

    <hr>

    {% for post in posts %}
        <h2>{{post.title}}</h2>
        <p>{{post.content}}</p>
        <small>{{post.date}}</small>

        <br>
        <a href="/post/{{post.id}}">Read More</a>

        {% if current_user.is_authenticated and current_user.id == post.user_id %}
            | <a href="/edit/{{post.id}}">Edit</a>
            | <a href="/delete/{{post.id}}">Delete</a>
        {% endif %}

        <hr>
    {% endfor %}
    """

    return render_template_string(html, posts=posts)


# -------------------------
# REGISTER
# -------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        user = User(username=username, email=email, password=password)

        db.session.add(user)
        db.session.commit()

        flash("Account created")
        return redirect(url_for("login"))

    return render_template_string("""
    <h2>Register</h2>

    <form method="POST">
    Username:<br>
    <input name="username"><br><br>

    Email:<br>
    <input name="email"><br><br>

    Password:<br>
    <input type="password" name="password"><br><br>

    <button type="submit">Register</button>
    </form>
    """)


# -------------------------
# LOGIN
# -------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("home"))

        flash("Invalid credentials")

    return render_template_string("""
    <h2>Login</h2>

    <form method="POST">

    Email:<br>
    <input name="email"><br><br>

    Password:<br>
    <input type="password" name="password"><br><br>

    <button type="submit">Login</button>

    </form>
    """)


# -------------------------
# LOGOUT
# -------------------------

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


# -------------------------
# CREATE POST
# -------------------------

@app.route("/create", methods=["GET", "POST"])
@login_required
def create():

    if request.method == "POST":

        title = request.form["title"]
        content = request.form["content"]

        post = Post(title=title, content=content, user_id=current_user.id)

        db.session.add(post)
        db.session.commit()

        return redirect(url_for("home"))

    return render_template_string("""
    <h2>Create Post</h2>

    <form method="POST">

    Title:<br>
    <input name="title"><br><br>

    Content:<br>
    <textarea name="content"></textarea><br><br>

    <button type="submit">Post</button>

    </form>
    """)


# -------------------------
# VIEW POST + COMMENTS
# -------------------------

@app.route("/post/<int:id>", methods=["GET","POST"])
def post(id):

    post = Post.query.get_or_404(id)
    comments = Comment.query.filter_by(post_id=id).all()

    if request.method == "POST" and current_user.is_authenticated:

        text = request.form["comment"]

        comment = Comment(text=text, post_id=id, user_id=current_user.id)

        db.session.add(comment)
        db.session.commit()

        return redirect(url_for("post", id=id))

    html = """
    <h1>{{post.title}}</h1>
    <p>{{post.content}}</p>

    <hr>
    <h3>Comments</h3>

    {% for c in comments %}
        <p>{{c.text}}</p>
        <hr>
    {% endfor %}

    {% if current_user.is_authenticated %}
    <form method="POST">
        <textarea name="comment"></textarea><br><br>
        <button type="submit">Add Comment</button>
    </form>
    {% endif %}

    <br>
    <a href="/">Back</a>
    """

    return render_template_string(html, post=post, comments=comments)


# -------------------------
# EDIT POST
# -------------------------

@app.route("/edit/<int:id>", methods=["GET","POST"])
@login_required
def edit(id):

    post = Post.query.get_or_404(id)

    if request.method == "POST":

        post.title = request.form["title"]
        post.content = request.form["content"]

        db.session.commit()

        return redirect(url_for("home"))

    return render_template_string("""

    <h2>Edit Post</h2>

    <form method="POST">

    Title:<br>
    <input name="title" value="{{post.title}}"><br><br>

    Content:<br>
    <textarea name="content">{{post.content}}</textarea><br><br>

    <button type="submit">Update</button>

    </form>

    """, post=post)


# -------------------------
# DELETE POST
# -------------------------

@app.route("/delete/<int:id>")
@login_required
def delete(id):

    post = Post.query.get_or_404(id)

    db.session.delete(post)
    db.session.commit()

    return redirect(url_for("home"))


# -------------------------
# MAIN
# -------------------------

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)