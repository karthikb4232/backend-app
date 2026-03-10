from fastapi import FastAPI, Form
import mysql.connector
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware


import re
import requests

app = FastAPI()
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for development only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# genai.configure(api_key="AIzaSyAfc6z4qxg_BVqUeT7k9Al6vSb0Wj5pz4c")

from fastapi import FastAPI, Form
import mysql.connector
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware


import re
import requests

app = FastAPI()
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for development only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# genai.configure(api_key="AIzaSyAfc6z4qxg_BVqUeT7k9Al6vSb0Wj5pz4c")


# db = mysql.connector.connect(
#     host="localhost",
#     user="root",
#     password="root123",
#     database="legal_case_analyser"
# )

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root123",
        database="legal_case_analyser"
    )

@app.post("/client_login")
def client_login(
    email: str = Form(...),
    password: str = Form(...)
):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM clients WHERE email=%s AND password=%s",
        (email, password)
    )

    user = cursor.fetchone()

    if user:
        return {
            "success": True,
            "user_id": user["id"],
            "name": user["name"]
        }
    else:
        return {
            "success": False,
            "message": "Invalid email or password"
        }

@app.get("/get_cases")
def get_cases():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM cases")
    data = cursor.fetchall()

    return {
        "success": True,
        "cases": data
    }
@app.get("/get_lawyers")
def get_lawyers():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM lawyers")
    data = cursor.fetchall()

    return {
        "success": True,
        "lawyers": data
    }
@app.post("/book_appointment")
def book_appointment( client_id: int = Form(...), lawyer_id: int = Form(...), case_type: str = Form(...), evidence_summary: str = Form(...), fir_details: str = Form(...), previous_history: str = Form(...) ):
    db = get_db_connection()
    cursor = db.cursor()

    query = """
    INSERT INTO appointments
    (client_id, lawyer_id, case_type, evidence_summary,
     fir_details, previous_history)
    VALUES (%s,%s,%s,%s,%s,%s)
    """

    cursor.execute(query,(client_id,lawyer_id,
                          case_type,evidence_summary,
                          fir_details,previous_history))
    db.commit()

    return {"success": True, "message":"Appointment booked"}

@app.get("/lawyer_appointments/{lawyer_id}")
def get_clients(lawyer_id:int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT appointments.id,
               appointments.client_id,
               clients.name AS client_name,
               appointments.case_type,
               appointments.evidence_summary,
               appointments.fir_details,
               appointments.previous_history,
               appointments.status
        FROM appointments
        JOIN clients ON clients.id = appointments.client_id
        WHERE lawyer_id=%s AND status='Pending'
    """,(lawyer_id,))
    rows = cursor.fetchall()
    return {"success": True, "appointments": rows}




@app.post("/client_signup")
def client_signup(
    name: str = Form(...),
    age: int = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Check if email already exists
    cursor.execute("SELECT * FROM clients WHERE email=%s", (email,))
    if cursor.fetchone():
        return {"success": False, "message": "Email already exists"}

    # Insert plain password
    cursor.execute(
        "INSERT INTO clients (name, age, email, password) VALUES (%s,%s,%s,%s)",
        (name, age, email, password)
    )

    db.commit()

    return {"success": True, "message": "Registration successful"}

@app.post("/update_appointment")
def update(id: int = Form(...),
           status: str = Form(...)):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("UPDATE appointments SET status=%s WHERE id=%s",(status,id))
    db.commit()
    return {"success":True}



@app.post("/lawyer_login")
def lawyer_login(email: str = Form(...), password: str = Form(...)):

    if not email.endswith("@lawyer.com"):
        return {"success": False, "message": "Invalid lawyer email"}
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM lawyers WHERE email=%s AND password=%s",
        (email, password)
    )

    user = cursor.fetchone()

    if user:
        if user:
            return {
                "success": True,
                "id": user["id"],     # 🔥 ADD THIS
                "name": user["name"]
            }
    else:
        return {"success": False, "message": "Invalid login"}
    
class CaseRequest(BaseModel):
    case_details: str

GROQ_API_KEY = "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"

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

@app.post("/win_probability")
def win_probability(case_details: str = Form(...)):

    prompt = f"""
    Analyze the legal case below.
    Return ONLY a number between 0 and 100 indicating win probability.
    
    Case:
    {case_details}
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        output_text = response.choices[0].message.content.strip()

        print("Groq raw output:", output_text)

        match = re.search(r'\d+', output_text)
        probability = int(match.group()) if match else 50

        return {
            "success": True,
            "probability": probability
        }

    except Exception as e:
        print("Groq Error:", e)
        return {
            "success": True,
            "probability": 50
        }
@app.get("/lawyer_profile/{id}")
def lawyer_profile(id: int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM lawyers WHERE id=%s", (id,))
    lawyer = cursor.fetchone()

    if lawyer:
        return {
            "success": True,
            "name": lawyer["name"],
            "specialization": lawyer["specialization"],
            "email": lawyer["email"],
            "phone": lawyer["phone"],
            "cases_handled": lawyer["cases_handled"],
            "experience": lawyer["experience"],
            "success_percentage": lawyer["success_percentage"],
            "address": lawyer["address"]
        }
    else:
        return {"success": False}

@app.get("/client_profile/{id}")
def client_profile(id: int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM clients WHERE id=%s", (id,))
    client = cursor.fetchone()

    if client:
        return {
            "success": True,
            "name": client["name"],
            "age": client["age"],
            "email": client["email"]
        }
    else:
        return {"success": False}




# db = mysql.connector.connect(
#     host="localhost",
#     user="root",
#     password="root123",
#     database="legal_case_analyser"
# )

@app.post("/client_login")
def client_login(
    email: str = Form(...),
    password: str = Form(...)
):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM clients WHERE email=%s AND password=%s",
        (email, password)
    )

    user = cursor.fetchone()

    if user:
        return {
            "success": True,
            "user_id": user["id"],
            "name": user["name"]
        }
    else:
        return {
            "success": False,
            "message": "Invalid email or password"
        }

@app.get("/get_cases")
def get_cases():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM cases")
    data = cursor.fetchall()

    return {
        "success": True,
        "cases": data
    }
@app.get("/get_lawyers")
def get_lawyers():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM lawyers")
    data = cursor.fetchall()

    return {
        "success": True,
        "lawyers": data
    }
@app.post("/book_appointment")
def book_appointment( client_id: int = Form(...), lawyer_id: int = Form(...), case_type: str = Form(...), evidence_summary: str = Form(...), fir_details: str = Form(...), previous_history: str = Form(...) ):
    db = get_db_connection()
    cursor = db.cursor()

    query = """
    INSERT INTO appointments
    (client_id, lawyer_id, case_type, evidence_summary,
     fir_details, previous_history)
    VALUES (%s,%s,%s,%s,%s,%s)
    """

    cursor.execute(query,(client_id,lawyer_id,
                          case_type,evidence_summary,
                          fir_details,previous_history))
    db.commit()

    return {"success": True, "message":"Appointment booked"}

@app.get("/lawyer_appointments/{lawyer_id}")
def get_clients(lawyer_id:int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT appointments.id,
               appointments.client_id,
               clients.name AS client_name,
               appointments.case_type,
               appointments.evidence_summary,
               appointments.fir_details,
               appointments.previous_history,
               appointments.status
        FROM appointments
        JOIN clients ON clients.id = appointments.client_id
        WHERE lawyer_id=%s AND status='Pending'
    """,(lawyer_id,))
    rows = cursor.fetchall()
    return {"success": True, "appointments": rows}




@app.post("/client_signup")
def client_signup(
    name: str = Form(...),
    age: int = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Check if email already exists
    cursor.execute("SELECT * FROM clients WHERE email=%s", (email,))
    if cursor.fetchone():
        return {"success": False, "message": "Email already exists"}

    # Insert plain password
    cursor.execute(
        "INSERT INTO clients (name, age, email, password) VALUES (%s,%s,%s,%s)",
        (name, age, email, password)
    )

    db.commit()

    return {"success": True, "message": "Registration successful"}

@app.post("/update_appointment")
def update(id: int = Form(...),
           status: str = Form(...)):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("UPDATE appointments SET status=%s WHERE id=%s",(status,id))
    db.commit()
    return {"success":True}



@app.post("/lawyer_login")
def lawyer_login(email: str = Form(...), password: str = Form(...)):

    if not email.endswith("@lawyer.com"):
        return {"success": False, "message": "Invalid lawyer email"}
    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM lawyers WHERE email=%s AND password=%s",
        (email, password)
    )

    user = cursor.fetchone()

    if user:
        if user:
            return {
                "success": True,
                "id": user["id"],     # 🔥 ADD THIS
                "name": user["name"]
            }
    else:
        return {"success": False, "message": "Invalid login"}
    
class CaseRequest(BaseModel):
    case_details: str

GROQ_API_KEY = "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"

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

@app.post("/win_probability")
def win_probability(case_details: str = Form(...)):

    prompt = f"""
    Analyze the legal case below.
    Return ONLY a number between 0 and 100 indicating win probability.
    
    Case:
    {case_details}
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        output_text = response.choices[0].message.content.strip()

        print("Groq raw output:", output_text)

        match = re.search(r'\d+', output_text)
        probability = int(match.group()) if match else 50

        return {
            "success": True,
            "probability": probability
        }

    except Exception as e:
        print("Groq Error:", e)
        return {
            "success": True,
            "probability": 50
        }
@app.get("/lawyer_profile/{id}")
def lawyer_profile(id: int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM lawyers WHERE id=%s", (id,))
    lawyer = cursor.fetchone()

    if lawyer:
        return {
            "success": True,
            "name": lawyer["name"],
            "specialization": lawyer["specialization"],
            "email": lawyer["email"],
            "phone": lawyer["phone"],
            "cases_handled": lawyer["cases_handled"],
            "experience": lawyer["experience"],
            "success_percentage": lawyer["success_percentage"],
            "address": lawyer["address"]
        }
    else:
        return {"success": False}

@app.get("/client_profile/{id}")
def client_profile(id: int):
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM clients WHERE id=%s", (id,))
    client = cursor.fetchone()

    if client:
        return {
            "success": True,
            "name": client["name"],
            "age": client["age"],
            "email": client["email"]
        }
    else:
        return {"success": False}

