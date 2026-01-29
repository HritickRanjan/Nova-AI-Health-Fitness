from flask import Flask, request, jsonify, render_template
import sqlite3
import random
import string
import datetime
import os
import pickle

app = Flask(__name__)
DB_FILE = "fitness.db"
MODEL_FILE = "model.pkl"

# ------------------------- Initialize DB -------------------------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        name TEXT,
        age INTEGER,
        gender TEXT,
        height_cm REAL,
        weight_kg REAL,
        bmi REAL,
        goal TEXT,
        activity_level TEXT,
        created_at TEXT
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS weekly_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        week_number INTEGER,
        weight_kg REAL,
        workouts_done INTEGER,
        sleep_hours REAL,
        pain TEXT,
        advice TEXT,
        recorded_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ------------------------- Load ML model bundle ------------------
if os.path.exists(MODEL_FILE):
    try:
        with open(MODEL_FILE, "rb") as f:
            model_bundle = pickle.load(f)
        ml_model = model_bundle.get("model")
        le_goal = model_bundle.get("le_goal")
        le_activity = model_bundle.get("le_activity")
        le_workout = model_bundle.get("le_workout")
    except Exception:
        ml_model = None
        le_goal = le_activity = le_workout = None
else:
    ml_model = None
    le_goal = le_activity = le_workout = None

# ------------------------- Workout Plans (detailed daily) --------
WORKOUT_PLANS = {
    "Low Impact Cardio": {
        "Monday": [
            {"name": "Brisk walk", "type": "time", "value": "25 minutes"},
            {"name": "Dynamic stretching (full body)", "type": "time", "value": "10 minutes"}
        ],
        "Tuesday": [
            {"name": "Easy walk", "type": "time", "value": "20 minutes"},
            {"name": "Glute bridges", "type": "sets_reps", "value": "3 x 12"}
        ],
        "Wednesday": [
            {"name": "Stationary bike (light)", "type": "time", "value": "20 minutes"},
            {"name": "Front plank", "type": "sets_reps", "value": "3 x 20 seconds"}
        ],
        "Thursday": [
            {"name": "Rest or light walking", "type": "note", "value": "10–20 minutes easy pace"}
        ],
        "Friday": [
            {"name": "Elliptical (easy–moderate)", "type": "time", "value": "25 minutes"},
            {"name": "Mobility routine", "type": "time", "value": "10 minutes"}
        ],
        "Saturday": [
            {"name": "Low‑impact cardio circuit", "type": "time", "value": "20 minutes total"}
        ],
        "Sunday": [
            {"name": "Rest day", "type": "note", "value": "Light stretching 5–10 minutes"}
        ]
    },
    "Full Body Workout": {
        "Monday": [
            {"name": "Bodyweight squats", "type": "sets_reps", "value": "3 x 12"},
            {"name": "Push‑ups (knees if needed)", "type": "sets_reps", "value": "3 x 8–10"},
            {"name": "Dumbbell bent‑over row", "type": "sets_reps", "value": "3 x 12"},
            {"name": "Front plank", "type": "sets_reps", "value": "3 x 20–30 seconds"}
        ],
        "Tuesday": [
            {"name": "Brisk walk", "type": "time", "value": "20 minutes"},
            {"name": "Hip hinge drill", "type": "sets_reps", "value": "2 x 10"}
        ],
        "Wednesday": [
            {"name": "Reverse lunges", "type": "sets_reps", "value": "3 x 10 each leg"},
            {"name": "Dumbbell overhead press", "type": "sets_reps", "value": "3 x 10–12"},
            {"name": "Glute bridges", "type": "sets_reps", "value": "3 x 12–15"},
            {"name": "Side plank", "type": "sets_reps", "value": "2 x 20 seconds each side"}
        ],
        "Thursday": [
            {"name": "Rest or light activity", "type": "note", "value": "Walk 15–20 minutes easy"}
        ],
        "Friday": [
            {"name": "Romanian deadlift (light dumbbells)", "type": "sets_reps", "value": "3 x 10"},
            {"name": "Dumbbell bench or floor press", "type": "sets_reps", "value": "3 x 10"},
            {"name": "Dumbbell row (single arm)", "type": "sets_reps", "value": "3 x 12 each arm"},
            {"name": "Dead bug", "type": "sets_reps", "value": "3 x 8 each side"}
        ],
        "Saturday": [
            {"name": "Optional low‑intensity cardio", "type": "time", "value": "20–25 minutes"}
        ],
        "Sunday": [
            {"name": "Rest day", "type": "note", "value": "Gentle stretching 5–10 minutes"}
        ]
    },
    "Strength Training": {
        "Monday": [
            {"name": "Barbell back squats", "type": "sets_reps", "value": "4 x 5–8"},
            {"name": "Barbell bench press", "type": "sets_reps", "value": "4 x 5–8"},
            {"name": "Barbell or machine row", "type": "sets_reps", "value": "3 x 8–10"}
        ],
        "Tuesday": [
            {"name": "Walking or cycling", "type": "time", "value": "20 minutes easy"},
            {"name": "Mobility (hips/shoulders)", "type": "time", "value": "10 minutes"}
        ],
        "Wednesday": [
            {"name": "Deadlift", "type": "sets_reps", "value": "3 x 5"},
            {"name": "Overhead press", "type": "sets_reps", "value": "3 x 8"},
            {"name": "Pull‑ups or lat pulldown", "type": "sets_reps", "value": "3 x 6–8"}
        ],
        "Thursday": [
            {"name": "Rest or active recovery", "type": "note", "value": "10–20 minutes light movement"}
        ],
        "Friday": [
            {"name": "Leg press", "type": "sets_reps", "value": "4 x 8–10"},
            {"name": "Romanian deadlift", "type": "sets_reps", "value": "3 x 8–10"},
            {"name": "Core circuit", "type": "time", "value": "10 minutes"}
        ],
        "Saturday": [
            {"name": "Optional: arms & accessory work", "type": "sets_reps", "value": "2–3 x 10–12 per exercise"}
        ],
        "Sunday": [
            {"name": "Rest day", "type": "note", "value": "Easy walk + stretching"}
        ]
    },
    "Mixed Training": {
        "Monday": [
            {"name": "Easy jog or brisk walk", "type": "time", "value": "20 minutes"},
            {"name": "Circuit (squats, push‑ups, rows)", "type": "sets_reps", "value": "3 rounds, 10 reps each"}
        ],
        "Tuesday": [
            {"name": "Mobility & stretching", "type": "time", "value": "15 minutes"}
        ],
        "Wednesday": [
            {"name": "Goblet squats", "type": "sets_reps", "value": "3 x 10"},
            {"name": "Dumbbell bench or push‑ups", "type": "sets_reps", "value": "3 x 8–10"},
            {"name": "One‑arm dumbbell row", "type": "sets_reps", "value": "3 x 10 each side"}
        ],
        "Thursday": [
            {"name": "Low‑impact cardio (bike/elliptical)", "type": "time", "value": "20–25 minutes"}
        ],
        "Friday": [
            {"name": "HIIT style intervals (walk/jog)", "type": "time", "value": "12 minutes (30s work / 60s easy)"},
            {"name": "Core finisher", "type": "sets_reps", "value": "3 x 12–15 (choice of crunch/plank)"}
        ],
        "Saturday": [
            {"name": "Outdoor activity (walk/hike/cycling)", "type": "time", "value": "30–45 minutes easy"}
        ],
        "Sunday": [
            {"name": "Rest day", "type": "note", "value": "Light stretching and recovery"}
        ]
    }
}

# ------------------------- Utilities -----------------------------
def generate_user_id():
    return "FIT" + ''.join(random.choices(string.digits, k=5))

def calc_bmi(height_cm, weight_kg):
    try:
        h = height_cm / 100.0
        if h <= 0:
            return 0.0
        return round(weight_kg / (h * h), 1)
    except Exception:
        return 0.0

def get_user_height(user_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT height_cm FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    return float(row[0]) if row else 0.0

def rule_based_tips(goal, activity, bmi):
    tips = []
    cautions = []

    if goal == "Fat Loss":
        tips.append("Start with moderate cardio and progress duration gradually.")
        tips.append("Include nightly 10-minute walks to improve daily calorie burn.")
    elif goal == "Muscle Gain":
        tips.append("Focus on progressive overload and compound lifts.")
        tips.append("Use thumb-less grip for some back exercises to emphasize lats.")
    else:
        tips.append("Mix strength & cardio for balanced fitness.")

    if activity == "Beginner":
        tips.append("Prioritise form over weight and give rest between sessions.")
    elif activity == "Intermediate":
        tips.append("Add intensity (supersets or tempo) to progress.")
    else:
        tips.append("Incorporate accessory lifts and periodize volume.")

    if bmi >= 30:
        cautions.append("High BMI — avoid high-impact plyometrics initially; use low-impact cardio.")
    elif bmi >= 25:
        cautions.append("Monitor joints; start with moderate intensity.")

    tips.append("Squats: keep chest up, knees track toes.")
    tips.append("Back exercises: lead with the elbows and squeeze scapulae.")
    cautions.append("Stop if sharp pain occurs; consult a professional if pain persists.")

    return tips, cautions

def predict_workout_category(age, bmi, goal_text, activity_text,
                             weekly_workouts=3, sleep_hours=7.0):
    # ML path
    if ml_model is not None and le_goal is not None and le_activity is not None and le_workout is not None:
        try:
            g_enc = le_goal.transform([goal_text])[0]
            a_enc = le_activity.transform([activity_text])[0]
            X_sample = [[
                int(age),
                float(bmi),
                g_enc,
                a_enc,
                int(weekly_workouts),
                float(sleep_hours)
            ]]
            pred_enc = ml_model.predict(X_sample)[0]
            category = le_workout.inverse_transform([pred_enc])[0]
            return category
        except Exception:
            pass

    # Rule-based fallback
    if bmi > 28:
        return "Low Impact Cardio"
    if goal_text == "Muscle Gain":
        return "Strength Training"
    if goal_text == "Fat Loss":
        return "Low Impact Cardio"
    return "Mixed Training"

# ------------------------- Routes: pages -------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/recommend")
def recommend_page():
    return render_template("recommend.html")

@app.route("/update")
def update_page():
    return render_template("update.html")

# ------------------------- API: Register -------------------------
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    name = data.get("name", "").strip()
    age = int(data.get("age", 0))
    gender = data.get("gender", "")
    height_cm = float(data.get("height_cm", data.get("height", 0)))
    weight_kg = float(data.get("weight_kg", data.get("weight", 0)))
    goal = data.get("goal", "Fitness")
    activity = data.get("activity", "Beginner")

    bmi = calc_bmi(height_cm, weight_kg)
    user_id = generate_user_id()
    created = datetime.datetime.utcnow().isoformat()

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        INSERT INTO users (
            user_id, name, age, gender, height_cm, weight_kg, bmi, goal, activity_level, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, name, age, gender, height_cm, weight_kg, bmi, goal, activity, created))
    conn.commit()
    conn.close()

    # ML prediction with defaults for weekly_workouts & sleep_hours
    category = predict_workout_category(age, bmi, goal, activity,
                                        weekly_workouts=3, sleep_hours=7.0)
    weekly_plan = WORKOUT_PLANS.get(category, WORKOUT_PLANS["Mixed Training"])
    tips, cautions = rule_based_tips(goal, activity, bmi)

    return jsonify({
        "username": name,
        "user_id": user_id,
        "bmi": bmi,
        "workout_category": category,
        "weekly_plan": weekly_plan,
        "tips": tips,
        "cautions": cautions
    })

# ------------------------- API: Get recommendation --------------
@app.route("/recommend/<user_id>", methods=["GET"])
def get_recommendation(user_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT age, bmi, goal, activity_level, name FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "User not found"}), 404

    age, bmi, goal, activity, name = row
    category = predict_workout_category(age, bmi, goal, activity,
                                        weekly_workouts=3, sleep_hours=7.0)
    weekly_plan = WORKOUT_PLANS.get(category, WORKOUT_PLANS["Mixed Training"])
    tips, cautions = rule_based_tips(goal, activity, bmi)

    return jsonify({
        "user_id": user_id,
        "name": name,
        "bmi": bmi,
        "workout_category": category,
        "weekly_plan": weekly_plan,
        "tips": tips,
        "cautions": cautions
    })

# ------------------------- API: Weekly update --------------------
@app.route("/weekly-update", methods=["POST"])
def weekly_update():
    data = request.json
    user_id = data.get("user_id", "").strip()

    if not user_id:
        return jsonify({"error": "User ID required"}), 400

    weight_kg = float(data.get("weight_kg", 0))
    workouts_done = int(data.get("workouts_done", 0))
    sleep_hours = float(data.get("sleep_hours", 0))
    pain = data.get("pain", "No")

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,))
    if not c.fetchone():
        conn.close()
        return jsonify({"error": "User not found"}), 404

    c.execute("SELECT COUNT(*) FROM weekly_progress WHERE user_id=?", (user_id,))
    count = c.fetchone()[0]
    week_number = count + 1

    height = get_user_height(user_id)
    new_bmi = calc_bmi(height, weight_kg)
    c.execute("UPDATE users SET weight_kg=?, bmi=? WHERE user_id=?", (weight_kg, new_bmi, user_id))

    if pain == "Yes":
        advice = "Reduce intensity; focus on recovery and consult if pain persists."
    elif workouts_done >= 4:
        advice = "Good consistency — increase reps slightly or add a set next week."
    elif workouts_done >= 2:
        advice = "Maintain routine; aim for one more training day next week."
    else:
        advice = "Increase activity gradually; start with 20–30 mins walks."

    recorded_at = datetime.datetime.utcnow().isoformat()
    c.execute("""
        INSERT INTO weekly_progress (
            user_id, week_number, weight_kg, workouts_done, sleep_hours, pain, advice, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, week_number, weight_kg, workouts_done, sleep_hours, pain, advice, recorded_at))

    conn.commit()
    conn.close()

    # Rebuild recommendation with this week's data
    conn2 = sqlite3.connect(DB_FILE)
    c2 = conn2.cursor()
    c2.execute("SELECT age, bmi, goal, activity_level, name FROM users WHERE user_id=?", (user_id,))
    row = c2.fetchone()
    conn2.close()

    age, bmi, goal, activity, name = row
    category = predict_workout_category(age, bmi, goal, activity,
                                        weekly_workouts=workouts_done,
                                        sleep_hours=sleep_hours)
    weekly_plan = WORKOUT_PLANS.get(category, WORKOUT_PLANS["Mixed Training"])
    tips, cautions = rule_based_tips(goal, activity, bmi)

    return jsonify({
        "user_id": user_id,
        "name": name,
        "bmi": bmi,
        "workout_category": category,
        "weekly_plan": weekly_plan,
        "tips": tips,
        "cautions": cautions
    })

# ------------------------- Run server ----------------------------
if __name__ == "__main__":
    app.run(debug=True)
