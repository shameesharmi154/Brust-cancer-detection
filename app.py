import os, json, time, warnings, threading, uuid, io, base64
import numpy as np
import pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from flask import Flask, jsonify, request, session, redirect, send_from_directory, Response
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from sklearn.datasets import load_breast_cancer, make_classification
from sklearn.model_selection import train_test_split, cross_val_score, learning_curve
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.svm import SVC
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                              f1_score, confusion_matrix, roc_curve, auc)
from sklearn.impute import SimpleImputer
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
from database import (init_db, get_connection, log_action, save_chat,
                      get_chat_history, save_prediction, get_predictions,
                      get_dashboard_stats, get_all_users)

warnings.filterwarnings('ignore')

# ── Google Gemini AI ──────────────────────────────────────────────────────────
GEMINI_AVAILABLE = False
try:
    import google.generativeai as genai
    GOOG_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    if GOOG_API_KEY:
        genai.configure(api_key=GOOG_API_KEY)
        GEMINI_AVAILABLE = True
except ImportError:
    pass

app = Flask(__name__, static_folder='static', static_url_path='')
app.secret_key = 'quantummed-secret-2026'
CORS(app, supports_credentials=True)

# ── Model state ──────────────────────────────────────────────────────────────
model_state = {"status":"idle","progress":0,"message":"","classical":{},"quantum":{},
               "data_info":{},"feature_importance":{}}

# ── Multilingual Language Support ──────────────────────────────────────────────
LANG_NAMES = {"en":"English","hi":"हिंदी","te":"తెలుగు","ta":"தமிழ்"}

def chatbot_engine(msg, lang="en", role="patient"):
    if not GEMINI_AVAILABLE:
        return "⚠️ **Google Gemini AI is not configured.** Please set your `GEMINI_API_KEY` to enable the AI assistant."
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        system_prompt = (
            f"You are the Brust Cancer AI Medical Assistant, powered by Google Gemini. "
            f"The user is a {role} asking in {LANG_NAMES.get(lang, 'English')}. "
            "Provide professional, empathetic, and medically accurate information about breast cancer, "
            "symptoms, treatments, and prevention. Keep responses concise and structured."
        )
        response = model.generate_content([system_prompt, f"User Input: {msg}"])
        return response.text.strip() if response.text else "I'm sorry, I couldn't process that request."
    except Exception as e:
        print(f"Gemini Error: {e}")
        return f"⚠️ **AI Assistant Error:** {str(e)}"
