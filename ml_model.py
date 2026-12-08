import csv
import math

# Load dataset
X = []
y = []

with open("student_performance.csv", "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(line for line in file if line.strip())

    print("CSV Columns:", reader.fieldnames)

    for row in reader:
        X.append([
            float(row["attendance"]),
            float(row["quiz_marks"]),
            float(row["assignment_completion"]),
            float(row["study_hours"])
        ])
        y.append(float(row["final_score"]))


# Normalize features
def normalize(data):
    mins = [min(row[i] for row in data) for i in range(4)]
    maxs = [max(row[i] for row in data) for i in range(4)]

    normalized = []

    for row in data:
        values = []
        for i in range(4):
            if maxs[i] == mins[i]:
                values.append(0)
            else:
                values.append(
                    (row[i] - mins[i]) / (maxs[i] - mins[i])
                )
        normalized.append(values)

    return normalized, mins, maxs


X_scaled, mins, maxs = normalize(X)


# KNN Prediction
def predict_student_score(attendance, quiz, assignment, hours):

    new_student = [attendance, quiz, assignment, hours]

    scaled_student = []

    for i in range(4):
        if maxs[i] == mins[i]:
            scaled_student.append(0)
        else:
            scaled_student.append(
                (new_student[i] - mins[i]) / (maxs[i] - mins[i])
            )

    distances = []

    for i, row in enumerate(X_scaled):
        distance = math.sqrt(
            sum((row[j] - scaled_student[j]) ** 2 for j in range(4))
        )
        distances.append((distance, y[i]))

    distances.sort(key=lambda item: item[0])

    nearest = distances[:3]

    prediction = sum(score for _, score in nearest) / len(nearest)

    return round(prediction, 2)


# Test prediction
print("KNN Model Ready!")

score = predict_student_score(85, 80, 90, 4)

print("Predicted Student Score:", score)

if score >= 75:
    print("Performance: High")
elif score >= 50:
    print("Performance: Medium")
else:
    print("Performance: Low")
