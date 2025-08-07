import os
import re
import firebase_admin
from firebase_admin import credentials, firestore, auth
from dotenv import load_dotenv
import google.generativeai as genai

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("❌ Gemini API key not found in .env file")

# -----------------------------
# Initialize Gemini
# -----------------------------
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(model_name="gemini-1.5-flash")

# -----------------------------
# Initialize Firebase
# -----------------------------
cred = credentials.Certificate("firebase_key.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# -----------------------------
# Helper: Validate email format
# -----------------------------
def is_valid_email(email):
    pattern = r"[^@]+@[^@]+\.[^@]+"
    return re.match(pattern, email)

# -----------------------------
# Authentication: Check or create user
# -----------------------------
def get_or_create_user(email, name):
    try:
        user = auth.get_user_by_email(email)
        print(f"🔐 User '{email}' already exists in Firebase Auth.")
    except auth.UserNotFoundError:
        print("🆕 Creating new Firebase user...")
        user = auth.create_user(email=email, display_name=name)
        print(f"✅ Created new user: {user.uid}")
    return user

# -----------------------------
# Input: Name + Email
# -----------------------------
full_name = input("Enter your full name: ")
email = input("Enter your email address: ")

while not is_valid_email(email):
    print("⚠️ Invalid email format. Please enter a valid email address.")
    email = input("Enter your email address: ")

# -----------------------------
# Firebase Auth + Firestore User Setup
# -----------------------------
get_or_create_user(email, full_name)

user_doc = db.collection("users").document(email)
if user_doc.get().exists:
    print("📄 User already exists in Firestore.")
else:
    user_doc.set({"name": full_name, "email": email})
    print("✅ User added to Firestore.")

# -----------------------------
# Start main loop
# -----------------------------
print("\n✅ Welcome! You can now ask questions.")
print("Type 'list' to see previous questions, 'retrieve N' to see a specific one, or 'exit' to quit.\n")

while True:
    user_input = input(">> ").strip()

    if user_input.lower() == "exit":
        print("👋 Goodbye!")
        break

    elif user_input.lower() == "list":
        docs = db.collection("questions")\
                 .where("email", "==", email)\
                 .order_by("index")\
                 .stream()
        found = False
        for doc in docs:
            data = doc.to_dict()
            print(f"[{data['index']}] {data.get('title', '(No title yet)')}")
            found = True
        if not found:
            print("📭 No questions found.")
        continue

    elif user_input.lower().startswith("retrieve"):
        try:
            idx = int(user_input.split()[1])
            doc = db.collection("questions")\
                    .where("email", "==", email)\
                    .where("index", "==", idx).get()
            if doc:
                data = doc[0].to_dict()
                print(f"\nQ: {data['question']}\nA: {data['answer']}\n")
            else:
                print("❌ No question found with that index.")
        except:
            print("⚠️ Invalid retrieve command. Use: retrieve 1")
        continue

    else:
        print("🔎 Thinking...")
        try:
            response = model.generate_content(user_input)
            answer = response.text
        except Exception as e:
            print("❌ Error with Gemini (answer):", e)
            continue

        # Try to generate a 3-word title
        try:
            title_prompt = f"generate short title for this question \"{user_input}\""
            title_response = model.generate_content(title_prompt)
            title = title_response.text.replace("*", "").strip()
        except Exception as e:
            print("⚠️ Failed to generate title:", e)
            title = "(No title)"

        # Get max index for user
        docs = db.collection("questions").where("email", "==", email).stream()
        indices = [doc.to_dict().get("index", 0) for doc in docs]
        max_index = max(indices) if indices else 0
        index = max_index + 1

        # Save to Firestore (with generated title)
        db.collection("questions").add({
            "email": email,
            "name": full_name,
            "question": user_input,
            "answer": answer,
            "index": index,
            "title": title
        })

        print("\n✅ Answer & title saved!")
        print(f"📝 Title: {title}")
        print(f"A: {answer}\n")