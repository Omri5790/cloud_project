const functions = require("firebase-functions");
const admin = require("firebase-admin");
const { GoogleGenerativeAI } = require("@google/generative-ai");
require("dotenv").config(); // טוען משתני סביבה מהקובץ .env

admin.initializeApp();
const db = admin.firestore();

// טוען את מודל Gemini
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
const model = genai.GenerativeModel(model_name="gemini-1.5-flash")
exports.addQuestionTitle = functions.firestore
  .document("questions/{docId}") // מאזינה לקולקציית "questions"
  .onCreate(async (snap, context) => {
    const data = snap.data();
    const question = data.question;

    try {
      // בקשת תיאור מהמודל של Gemini
      const result = await model.generateContent(תן לי כותרת של 3 מילים לשאלה: "${question}");
      const title = result.response.text().replace(/\*/g, "").trim();

      // עדכון הרשומה ב-Firestore עם הכותרת
      await snap.ref.update({ title: title });
      console.log("✅ Title added:", title);
    } catch (error) {
      console.error("❌ Error generating title:", error);
    }
  });

  