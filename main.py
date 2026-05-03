from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import uvicorn
 
app = FastAPI()
 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
 
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    
    # UPDATE: 'skill' column add kiya hai technicians ke liye
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            full_name TEXT,
            father_name TEXT,
            cnic TEXT,
            email TEXT,
            phone TEXT,
            username TEXT UNIQUE,
            password TEXT,
            skill TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            customer_phone TEXT,
            service_type TEXT,
            location TEXT,
            image_data TEXT,
            status TEXT DEFAULT 'Pending',
            accepted_tech_name TEXT,
            accepted_tech_phone TEXT,
            final_price INTEGER,
            rating INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bids (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            tech_name TEXT,
            tech_phone TEXT,
            bid_price INTEGER
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            tech_name TEXT,
            sender_name TEXT,
            message TEXT
        )
    ''')
    conn.commit()
    conn.close()
 
init_db()
 
# MODELS (UPDATE: UserCreate mein skill add ki)
class UserCreate(BaseModel):
    role: str; full_name: str; father_name: str; cnic: str; email: str; phone: str; username: str; password: str; skill: str = ""
 
class UserLogin(BaseModel):
    username: str; password: str
 
class JobCreate(BaseModel):
    customer_name: str; customer_phone: str; service_type: str; location: str; image_data: str
 
class BidCreate(BaseModel):
    job_id: int; tech_name: str; tech_phone: str; bid_price: int
 
class UpdateBid(BaseModel):
    job_id: int; tech_name: str; new_price: int
 
class AcceptJob(BaseModel):
    job_id: int; tech_name: str; tech_phone: str; agreed_price: int
 
class CompleteJob(BaseModel):
    job_id: int; rating: int
 
class MessageCreate(BaseModel):
    job_id: int; tech_name: str; sender_name: str; message: str
 
# ENDPOINTS
@app.post("/register/")
def register(user: UserCreate):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (role, full_name, father_name, cnic, email, phone, username, password, skill) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (user.role, user.full_name, user.father_name, user.cnic, user.email, user.phone, user.username, user.password, user.skill))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists")
    conn.close()
    return {"message": "Success"}
 
@app.post("/login/")
def login(user: UserLogin):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT role, phone, skill FROM users WHERE username=? AND password=?", (user.username, user.password))
    row = cursor.fetchone()
    conn.close()
    # UPDATE: skill bhi wapas bhej rahe hain login par
    if row: return {"role": row[0], "phone": row[1], "skill": row[2]}
    raise HTTPException(status_code=400, detail="Invalid credentials")
 
@app.post("/create-job/")
def create_job(job: JobCreate):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO jobs (customer_name, customer_phone, service_type, location, image_data) VALUES (?, ?, ?, ?, ?)",
                   (job.customer_name, job.customer_phone, job.service_type, job.location, job.image_data))
    conn.commit()
    conn.close()
    return {"message": "Job Created"}
 
@app.post("/place-bid/")
def place_bid(bid: BidCreate):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO bids (job_id, tech_name, tech_phone, bid_price) VALUES (?, ?, ?, ?)",
                   (bid.job_id, bid.tech_name, bid.tech_phone, bid.bid_price))
    conn.commit()
    conn.close()
    return {"message": "Bid Placed"}
 
@app.post("/update-bid/")
def update_bid(data: UpdateBid):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE bids SET bid_price=? WHERE job_id=? AND tech_name=?", (data.new_price, data.job_id, data.tech_name))
    conn.commit()
    conn.close()
    return {"message": "Offer Updated"}
 
@app.post("/accept-job/")
def accept_job(req: AcceptJob):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status='Accepted', accepted_tech_name=?, accepted_tech_phone=?, final_price=? WHERE id=?",
                   (req.tech_name, req.tech_phone, req.agreed_price, req.job_id))
    conn.commit()
    conn.close()
    return {"message": "Hired"}
 
@app.post("/complete-job/")
def complete_job(req: CompleteJob):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status='Completed', rating=? WHERE id=?", (req.rating, req.job_id))
    conn.commit()
    conn.close()
    return {"message": "Job Completed"}
 
@app.get("/all-jobs/")
def all_jobs():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs")
    jobs = []
    for row in cursor.fetchall():
        cursor.execute("SELECT tech_name, tech_phone, bid_price FROM bids WHERE job_id=?", (row[0],))
        bids = [{"tech_name": b[0], "tech_phone": b[1], "bid_price": b[2]} for b in cursor.fetchall()]
        jobs.append({
            "id": row[0], "Customer": row[1], "CustomerPhone": row[2], "Service": row[3],
            "Location": row[4], "image_data": row[5], "Status": row[6],
            "TechName": row[7], "TechPhone": row[8], "FinalPrice": row[9], "Rating": row[10], "Bids": bids
        })
    conn.close()
    return {"jobs": jobs}
 
@app.post("/send-message/")
def send_message(msg: MessageCreate):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO messages (job_id, tech_name, sender_name, message) VALUES (?, ?, ?, ?)",
                   (msg.job_id, msg.tech_name, msg.sender_name, msg.message))
    conn.commit()
    conn.close()
    return {"status": "sent"}
 
@app.get("/get-chat-data/{job_id}/{tech_name}")
def get_chat_data(job_id: int, tech_name: str):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT sender_name, message FROM messages WHERE job_id=? AND tech_name=? ORDER BY id ASC", (job_id, tech_name))
    messages = [{"sender_name": row[0], "message": row[1]} for row in cursor.fetchall()]
    cursor.execute("SELECT bid_price FROM bids WHERE job_id=? AND tech_name=?", (job_id, tech_name))
    bid_row = cursor.fetchone()
    current_bid = bid_row[0] if bid_row else 0
    cursor.execute("SELECT status FROM jobs WHERE id=?", (job_id,))
    job_row = cursor.fetchone()
    job_status = job_row[0] if job_row else "Pending"
    conn.close()
    return {"messages": messages, "current_bid": current_bid, "status": job_status}
 
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)