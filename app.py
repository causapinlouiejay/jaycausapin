from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from functools import wraps
from datetime import datetime
import sqlite3

DATABASE = 'eggsystem.db'


app = Flask(__name__)
app.secret_key = "in_memory_chicken_tracker_secret"




def get_db_connection():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():

    conn = get_db_connection()
    cursor = conn.cursor()


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chickens (
            tag TEXT PRIMARY KEY NOT NULL,
            total_eggs INTEGER NOT NULL DEFAULT 0,
            is_sick BOOLEAN NOT NULL DEFAULT 0,
            is_laying_today BOOLEAN NOT NULL DEFAULT 0,
            last_log_date TEXT
        )
    """)


    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", ('admin', 'password123'))
        conn.commit()
        print("Initial 'admin' user added.")
    except sqlite3.IntegrityError:

        pass

    conn.close()




def add_user(username, password):
    """Adds a user to the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_password(username):
    """Retrieves a user's password from the database."""
    conn = get_db_connection()
    user = conn.execute("SELECT password FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user['password'] if user else None


def get_chickens():

    conn = get_db_connection()
    chickens = conn.execute("SELECT * FROM chickens").fetchall()
    conn.close()


    chicken_dict = {}
    for row in chickens:

        is_sick = bool(row['is_sick'])
        is_laying_today = bool(row['is_laying_today'])

        chicken_dict[row['tag']] = {
            'tag': row['tag'],
            'total_eggs': row['total_eggs'],
            'is_sick': is_sick,
            'is_laying_today': is_laying_today,
            'last_log_date': row['last_log_date']
        }
    return chicken_dict


def add_new_chicken(tag):
    """Adds a new chicken to the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:

        cursor.execute("""
            INSERT INTO chickens (tag) VALUES (?)
        """, (tag,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def log_chicken_production(tag, date, eggs_laid, is_sick, is_laying):

    conn = get_db_connection()
    cursor = conn.cursor()


    cursor.execute("""
        UPDATE chickens
        SET 
            total_eggs = total_eggs + ?,
            is_sick = ?,
            is_laying_today = ?,
            last_log_date = ?
        WHERE tag = ?
    """, (eggs_laid, is_sick, is_laying, date, tag))

    conn.commit()
    conn.close()



def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to access the Chicken Tracker.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function




BASE_CSS = """
<style>
    :root {
        --primary-color: #8B4513; /* Brown/Earth Tone */
        --secondary-color: #f7b731; /* Egg Yolk Yellow */
        --success-color: #28a745;
        --danger-color: #dc3545;
        --bg-light: #fefcf3; 
        --bg-white: #ffffff;
    }
    body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 0; background-color: var(--bg-light); color: #333; }
    .container { max-width: 900px; margin: 50px auto; padding: 30px; border-radius: 12px; background-color: var(--bg-white); box-shadow: 0 6px 15px rgba(0,0,0,0.1); }
    h1, h2 { color: var(--primary-color); border-bottom: 2px solid #eee; padding-bottom: 15px; margin-bottom: 20px; }

    input[type="text"], input[type="number"], input[type="date"], select { width: 100%; padding: 12px; margin: 8px 0; border: 1px solid #ccc; border-radius: 6px; box-sizing: border-box; transition: border-color 0.3s; }
    input:focus, select:focus { border-color: var(--primary-color); outline: none; }

    input[type="submit"], .btn { background-color: var(--primary-color); color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; text-decoration: none; display: inline-block; margin-top: 10px; font-weight: 600; transition: background-color 0.3s, transform 0.1s; }
    input[type="submit"]:hover, .btn:hover { background-color: #6e360f; transform: translateY(-1px); }
    .btn-secondary { background-color: var(--secondary-color); color: #333; }
    .btn-secondary:hover { background-color: #ffc107; }
    .btn-danger { background-color: var(--danger-color); color: white; }
    .btn-danger:hover { background-color: #c82333; }

    .message { padding: 15px; margin-bottom: 20px; border-radius: 8px; font-weight: 500; border-left: 5px solid; }
    .success { background-color: #d4edda; color: #155724; border-color: var(--success-color); }
    .danger { background-color: #f8d7da; color: #721c24; border-color: var(--danger-color); }
    .info { background-color: #cce5ff; color: #004085; border-color: #007bff; }
    .warning { background-color: #fff3cd; color: #856404; border-color: #ffc107; }

    table { width: 100%; border-collapse: separate; border-spacing: 0; margin-top: 20px; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
    th, td { padding: 12px 15px; text-align: left; }
    th { background-color: var(--primary-color); color: white; font-weight: 600; text-transform: uppercase; }
    tr:nth-child(even) { background-color: #f8f9fa; }
    tr:hover { background-color: #ffe6a7; }

    .dashboard-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 30px;
        margin-top: 30px;
    }
    .status-box { padding: 20px; border-radius: 8px; text-align: center; }
    .sick { background-color: #f8d7da; border: 1px solid var(--danger-color); }
    .laying { background-color: #d4edda; border: 1px solid var(--success-color); }
    .status-box h3 { margin-top: 0; color: #333; }
    .status-box p { font-size: 2em; margin: 5px 0; font-weight: bold; }

</style>
"""

# In your app.py file, define the new, unique login template:

UNIQUE_LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chicken Tracker Login</title>
    <style>
        /* CSS from your unique design goes here */
        @import url('https://fonts.googleapis.com/css2?family=Cabin:wght@400;600;700&display=swap');

        :root {
            --primary-color: #5d4037; /* Darker, richer Brown (Coffee) */
            --secondary-color: #ffc107; /* Brighter Egg Yolk Yellow */
            --success-color: #4CAF50;
            --danger-color: #E53935;
            --bg-light: #fef8e7; /* Creamy light background */
            --bg-white: #ffffff;
            --border-color: #d7ccc8; /* Muted border */
        }

        body { 
            font-family: 'Cabin', sans-serif; 
            margin: 0; 
            padding: 0; 
            background-color: var(--bg-light); 
            color: var(--primary-color);
            background-image: linear-gradient(rgba(255, 255, 255, 0.5), rgba(255, 255, 255, 0.5)), url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="%23f7f0e0"/><rect width="1" height="1" fill="%23e0d8c0" opacity="0.5"/></svg>');
            background-repeat: repeat;
        }

        .container { 
            max-width: 400px; 
            margin: 80px auto; 
            padding: 40px; 
            border-radius: 10px; 
            background-color: var(--bg-white); 
            box-shadow: 0 10px 25px rgba(0,0,0,0.2); 
            border: 4px solid var(--primary-color); 
        }

        h1, h2 { 
            color: var(--primary-color); 
            border-bottom: 3px dashed var(--secondary-color); 
            padding-bottom: 15px; 
            margin-bottom: 25px;
            text-align: center;
            font-weight: 700;
            letter-spacing: 1px;
        }

        label {
            font-weight: 600;
            color: #333;
            display: block;
            margin-top: 10px;
        }
        input[type="text"], input[type="password"] { 
            width: 100%; 
            padding: 12px; 
            margin: 5px 0 15px 0; 
            border: 2px solid var(--border-color);
            border-radius: 8px; 
            box-sizing: border-box; 
            transition: border-color 0.3s, box-shadow 0.3s; 
        }
        input:focus { 
            border-color: var(--secondary-color);
            box-shadow: 0 0 5px rgba(255, 193, 7, 0.5); 
            outline: none; 
        }

        input[type="submit"], .btn { 
            background-color: var(--primary-color); 
            color: var(--bg-white); 
            padding: 12px 25px; 
            border: none; 
            border-radius: 25px; 
            cursor: pointer; 
            text-decoration: none; 
            display: block;
            width: 100%;
            margin-top: 20px; 
            font-weight: 700; 
            letter-spacing: 0.5px;
            transition: background-color 0.3s, transform 0.1s; 
            box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        }
        input[type="submit"]:hover, .btn:hover { 
            background-color: #4e352f; 
            transform: translateY(-2px); 
            box-shadow: 0 6px 12px rgba(0,0,0,0.2);
        }

        a {
            color: var(--secondary-color);
            text-decoration: none;
            font-weight: 600;
            transition: color 0.3s;
        }
        a:hover {
            color: var(--primary-color);
            text-decoration: underline;
        }

        .message { 
            padding: 15px; 
            margin-bottom: 20px; 
            border-radius: 8px; 
            font-weight: 600; 
            border-left: 5px solid; 
        }
        .danger { 
            background-color: #fee; 
            color: var(--danger-color); 
            border-color: var(--danger-color); 
        }
        .warning { 
            background-color: #fff9e6; 
            color: #d19a00; 
            border-color: var(--secondary-color); 
        }
    </style>
</head>
<body>
<div class="container">
    <h2><span style="font-size: 1.5em; color: var(--secondary-color);">🐔</span> Chicken Health & Production Tracker <span style="font-size: 1.5em; color: var(--secondary-color);">🥚</span></h2>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="message {{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <form method="POST">
        <label for="username">Username:</label>
        <input type="text" id="username" name="username" required>
        <label for="password">Password:</label>
        <input type="password" id="password" name="password" required>
        <input type="submit" value="Log In">
    </form>
    <p style="text-align: center; margin-top: 30px; color: #555;">Don't have an account? <a href="{{ url_for('register') }}">Register here</a>.</p>
</div>
</body>
</html>
"""

REGISTER_TEMPLATE = BASE_CSS + """
<div class="container">
    <h2>Register New Account</h2>
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="message {{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}
    <form method="POST">
        <label for="username">Username:</label>
        <input type="text" id="username" name="username" required>
        <label for="password">Password (min 4 chars):</label>
        <input type="password" id="password" name="password" required>
        <input type="submit" value="Register">
    </form>
    <p style="margin-top: 20px;">Already have an account? <a href="{{ url_for('login') }}">Login here</a>.</p>
</div>
"""

CHICKEN_DASHBOARD_TEMPLATE = BASE_CSS + """
<div class="container">
    <h1>🐔 Chicken Farm Dashboard</h1>
    <p style="text-align: right;"><a href="{{ url_for('logout') }}" class="btn btn-danger">Logout ({{ session.username }})</a></p>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="message {{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <div style="display: flex; justify-content: space-between; align-items: center;">
        <h2>Farm Overview</h2>
        <a href="{{ url_for('log_production') }}" class="btn btn-secondary">🥚 Log Daily Production</a>
    </div>

    <div class="dashboard-grid">
        <div class="status-box sick">
            <h3>Sick Chickens</h3>
            <p>{{ sick_count }} / {{ total_chickens }}</p>
        </div>
        <div class="status-box laying">
            <h3>Laying Today</h3>
            <p>{{ laying_count }} / {{ total_chickens }}</p>
        </div>
    </div>
    <p style="text-align: center; margin-top: 20px;">
        Total Eggs Collected Today: <strong>{{ total_eggs_today }}</strong>
    </p>

    <h2 style="margin-top: 40px;">Roster Management</h2>
    <form method="POST" style="display: flex; gap: 15px;">
        <input type="text" name="tag" placeholder="Chicken Tag/ID (e.g., C001)" required style="flex-grow: 1;">
        <input type="submit" value="Add New Chicken">
    </form>

    <h3 style="margin-top: 30px;">Current Roster ({{ total_chickens }} birds)</h3>
    {% if chickens %}
        <table>
            <thead>
                <tr>
                    <th>Tag/ID</th>
                    <th>Status</th>
                    <th>Eggs Produced (Total)</th>
                    <th>Last Log Date</th>
                </tr>
            </thead>
            <tbody>
                {% for tag, data in chickens.items() %}
                    <tr>
                        <td><strong>{{ tag }}</strong></td>
                        <td style="color: {% if data.is_sick %}var(--danger-color){% else %}var(--success-color){% endif %}; font-weight: bold;">
                            {% if data.is_sick %}🤒 Sick{% else %}Healthy{% endif %}
                        </td>
                        <td>{{ data.total_eggs }}</td>
                        <td>{{ data.last_log_date if data.last_log_date else 'N/A' }}</td>
                    </tr>
                {% endfor %}
            </tbody>
        </table>
    {% else %}
        <p>No chickens registered. Use the form above to add your first bird.</p>
    {% endif %}
</div>
"""

LOG_PRODUCTION_TEMPLATE = BASE_CSS + """
<div class="container">
    <h1>🥚 Log Daily Production & Health</h1>
    <p><a href="{{ url_for('chicken_dashboard') }}" class="btn" style="background-color: var(--secondary-color); color: #333;">← Back to Dashboard</a></p>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="message {{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <form method="POST">
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
            <div class="form-group">
                <label for="date">Date:</label>
                <input type="date" id="date" name="date" required value="{{ today }}">
            </div>
            <div class="form-group">
                <label for="tag">Chicken Tag/ID:</label>
                <select id="tag" name="tag" required>
                    <option value="">-- Select Chicken --</option>
                    {% for tag in chicken_tags %}
                        <option value="{{ tag }}">{{ tag }}</option>
                    {% endfor %}
                </select>
            </div>
        </div>

        <h3 style="margin-top: 30px;">Production & Health Details</h3>
        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 15px;">
            <div class="form-group">
                <label for="eggs_laid">Eggs Laid:</label>
                <input type="number" id="eggs_laid" name="eggs_laid" required step="1" min="0" value="0">
            </div>
            <div class="form-group">
                <label for="is_laying">Is Laying Today?</label>
                <select id="is_laying" name="is_laying" required>
                    <option value="True">Yes</option>
                    <option value="False" selected>No</option>
                </select>
            </div>
            <div class="form-group">
                <label for="is_sick">Is Sick?</label>
                <select id="is_sick" name="is_sick" required>
                    <option value="False" selected>No</option>
                    <option value="True">Yes</option>
                </select>
            </div>
        </div>

        <input type="submit" value="Log Production">
    </form>

    {% if not chicken_tags %}
        <p class="warning">No chickens registered. Please add chickens on the dashboard first.</p>
    {% endif %}
</div>
"""




@app.route("/", methods=["GET", "POST"])
@login_required
def chicken_dashboard():

    chickens = get_chickens()


    if request.method == "POST":
        tag = request.form.get('tag', '').strip().upper()
        if not tag:
            flash("Chicken Tag/ID cannot be empty.", "danger")
        elif add_new_chicken(tag):
            flash(f"Chicken {tag} added successfully to the roster.", "success")
        else:
            flash(f"Chicken with Tag {tag} already exists.", "danger")

        return redirect(url_for('chicken_dashboard'))


    total_chickens = len(chickens)

    sick_count = sum(1 for data in chickens.values() if data.get('is_sick'))
    laying_count = sum(1 for data in chickens.values() if data.get('is_laying_today'))


    today_total = session.get('total_eggs_today', 0)

    return render_template_string(
        CHICKEN_DASHBOARD_TEMPLATE,
        chickens=chickens,
        total_chickens=total_chickens,
        sick_count=sick_count,
        laying_count=laying_count,
        total_eggs_today=today_total
    )


@app.route("/log", methods=["GET", "POST"])
@login_required
def log_production():

    chickens = get_chickens()
    chicken_tags = sorted(chickens.keys())


    today = datetime.now().strftime('%Y-%m-%d')
    if session.get('last_log_date') != today:
        session['total_eggs_today'] = 0
        session['last_log_date'] = today

    if request.method == "POST":
        tag = request.form.get('tag')
        date = request.form.get('date')
        eggs_laid_str = request.form.get('eggs_laid')
        is_sick_str = request.form.get('is_sick')
        is_laying_str = request.form.get('is_laying')

        if tag not in chickens:
            flash("Invalid Chicken Tag selected.", "danger")
            return redirect(url_for('log_production'))

        try:
            eggs_laid = int(eggs_laid_str)


            is_sick = 1 if is_sick_str == 'True' else 0
            is_laying = 1 if is_laying_str == 'True' else 0

            if eggs_laid < 0:
                raise ValueError("Eggs laid cannot be negative.")

            datetime.strptime(date, '%Y-%m-%d')


            log_chicken_production(tag, date, eggs_laid, is_sick, is_laying)


            current_total_eggs = session.get('total_eggs_today', 0)
            session['total_eggs_today'] = current_total_eggs + eggs_laid


            flash(
                f"Log for {tag} on {date}: Eggs={eggs_laid}, Sick={'Yes' if is_sick else 'No'}, Laying={'Yes' if is_laying else 'No'}. Total eggs updated.",
                "success")

        except ValueError as e:
            flash(f"Invalid input: {e}", "danger")
        except Exception as e:
            flash(f"An error occurred during logging: {e}", "danger")

        return redirect(url_for('log_production'))

    return render_template_string(
        LOG_PRODUCTION_TEMPLATE,
        chicken_tags=chicken_tags,
        today=today
    )




@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        db_password = get_user_password(username)

        if db_password is not None and db_password == password:
            session["logged_in"] = True
            session["username"] = username
            flash(f"Welcome back, {username}! Redirecting to Chicken Dashboard.", "success")
            return redirect(url_for("chicken_dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template_string(UNIQUE_LOGIN_TEMPLATE)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if len(password) < 4:
            flash("Password must be at least 4 characters.", "danger")
        elif add_user(username, password):  # Use the DB function
            flash("Account created successfully! You can now log in.", "success")
            return redirect(url_for("login"))
        else:
            flash("Username already exists. Please choose another.", "danger")

    return render_template_string(REGISTER_TEMPLATE)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))



if __name__ == "__main__":
    init_db()
    app.run(debug=True)
