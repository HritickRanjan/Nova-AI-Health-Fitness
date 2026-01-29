from sklearn.preprocessing import LabelEncoder
from sklearn.tree import DecisionTreeClassifier
import pickle
import pandas as pd
import os

CSV_PATH = "fitness_data.csv"
MODEL_PATH = "model.pkl"

if not os.path.exists(CSV_PATH):
    raise FileNotFoundError(f"{CSV_PATH} not found. Place it next to train_model.py/app.py.")

df = pd.read_csv(CSV_PATH)

le_goal = LabelEncoder()
le_activity = LabelEncoder()
le_workout = LabelEncoder()

df["goal_enc"] = le_goal.fit_transform(df["goal"])
df["activity_enc"] = le_activity.fit_transform(df["activity_level"])
df["workout_enc"] = le_workout.fit_transform(df["recommended_workout"])

X = df[[
    "age",
    "bmi",
    "goal_enc",
    "activity_enc",
    "weekly_workouts",
    "sleep_hours"
]]
y = df["workout_enc"]

print("Training...")
model = DecisionTreeClassifier(random_state=42)
model.fit(X, y)

bundle = {
    "model": model,
    "le_goal": le_goal,
    "le_activity": le_activity,
    "le_workout": le_workout
}

with open(MODEL_PATH, "wb") as f:
    pickle.dump(bundle, f)

print("✅ Model trained successfully and saved to model.pkl")
