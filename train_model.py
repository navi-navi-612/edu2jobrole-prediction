import pandas as pd
import numpy as np
from sklearn.utils import resample
from sklearn.preprocessing import LabelEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, classification_report

# Step 1: Load and clean data
data = pd.read_csv("large_career_dataset.csv")
data = data.drop_duplicates().dropna()
print("Shape after cleaning:", data.shape)

# Step 2: Map job roles to broader groups
group_map = {
    'Java Developer': 'Software Developer',
    'Python Developer': 'Software Developer',
    'Frontend Developer': 'Software Developer',
    'Backend Developer': 'Software Developer',
    'Web Developer': 'Software Developer',
    'Data Analyst': 'Data Scientist',
    'Business Analyst': 'Business Analyst',
    'Marketing': 'Business Analyst',
    'Sales Representative': 'Business Analyst',
    'Digital Manager': 'Manager',
    'Operations Manager': 'Manager',
    'Industrial Engineer': 'Engineer',
    'Mechanical Engineer': 'Engineer',
    'Civil Engineer': 'Engineer',
    'AI Engineer': 'Engineer',
    # Extend this mapping for all other roles in your dataset
}
data['Job_Role'] = data['Job_Role'].replace(group_map)
print("Grouped job roles:", data['Job_Role'].value_counts())

# Step 3: Balance classes by upsampling
target_count = min(150, int(len(data) / len(data['Job_Role'].unique())))
balanced_rows = []
for job in data['Job_Role'].unique():
    rows = data[data['Job_Role'] == job]
    balanced_rows.append(resample(rows, replace=True, n_samples=target_count, random_state=42))
balanced_data = pd.concat(balanced_rows)
print("Balanced classes:", balanced_data['Job_Role'].value_counts())

# Step 4: Encode categorical variables
for col in ['Degree', 'Specialization', 'Job_Role']:
    le = LabelEncoder()
    balanced_data[col] = le.fit_transform(balanced_data[col])
print(balanced_data.head())

# Step 5: Feature extraction with TF-IDF
tfidf = TfidfVectorizer(max_features=50)
skills_tfidf = tfidf.fit_transform(balanced_data['Skills'])
X = np.hstack((balanced_data[['Degree', 'Specialization', 'CGPA']].values, skills_tfidf.toarray()))
y = balanced_data['Job_Role'].values
print("Feature shape:", X.shape)

# Step 6: Train/test split and model training
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = XGBClassifier(n_estimators=100, max_depth=8, learning_rate=0.08, random_state=42, use_label_encoder=False, eval_metric='mlogloss')
model.fit(X_train, y_train)
print("Model trained.")

# Step 7: Evaluate the model
y_pred = model.predict(X_test)
print("Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))


import joblib
joblib.dump(model, "xgb_jobrole_model.pkl")
print("Saved XGBoost model to xgb_jobrole_model.pkl")


# Save encoders and vectorizer if you want to use for prediction/inference later
joblib.dump(tfidf, "skills_tfidf_vectorizer.pkl")
print("Saved skills TF-IDF vectorizer to skills_tfidf_vectorizer.pkl")