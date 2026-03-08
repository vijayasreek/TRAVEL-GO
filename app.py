
import sqlite3, uuid, datetime
from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
app.secret_key = "travelgo_secret_key"

DB = "travelgo.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        name TEXT,
        password TEXT
    )
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        booking_id TEXT PRIMARY KEY,
        email TEXT,
        transport_id TEXT,
        type TEXT,
        source TEXT,
        destination TEXT,
        details TEXT,
        seat TEXT,
        price REAL,
        date TEXT
    )
    """)
    
    conn.commit()
    conn.close()

# ---------- Static Transport Data ----------

bus_data = [
    {"id":"B1","name":"Super Luxury Bus","source":"Hyderabad","dest":"Bangalore","price":800},
    {"id":"B2","name":"Express Bus","source":"Chennai","dest":"Hyderabad","price":700}
]

train_data = [
    {"id":"T1","name":"Rajdhani Express","source":"Hyderabad","dest":"Delhi","price":1500},
    {"id":"T2","name":"Shatabdi Express","source":"Chennai","dest":"Bangalore","price":900}
]

flight_data = [
    {"id":"F1","name":"Indigo 6E203","source":"Hyderabad","dest":"Dubai","price":8500},
    {"id":"F2","name":"Air India AI102","source":"Delhi","dest":"Singapore","price":9500}
]

hotel_data = [
    {"id":"H1","name":"Grand Palace","city":"Chennai","type":"Luxury","price":4000},
    {"id":"H2","name":"Budget Inn","city":"Hyderabad","type":"Budget","price":1500}
]

def get_transport_info(tid):
    for b in bus_data:
        if b["id"]==tid:
            return ("Bus",b["source"],b["dest"],f"{b['name']} ({b['source']} - {b['dest']})")
    for t in train_data:
        if t["id"]==tid:
            return ("Train",t["source"],t["dest"],f"{t['name']} ({t['source']} - {t['dest']})")
    for f in flight_data:
        if f["id"]==tid:
            return ("Flight",f["source"],f["dest"],f"{f['name']} ({f['source']} - {f['dest']})")
    for h in hotel_data:
        if h["id"]==tid:
            return ("Hotel",h["city"],h["city"],f"{h['name']} in {h['city']} ({h['type']})")
    return ("Transport","","","")

# ---------- Routes ----------

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        conn=get_db()
        conn.execute("INSERT INTO users VALUES (?,?,?)",
                     (request.form["email"],request.form["name"],request.form["password"]))
        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        conn=get_db()
        user=conn.execute("SELECT * FROM users WHERE email=?",
                          (request.form["email"],)).fetchone()
        conn.close()
        
        if user and user["password"]==request.form["password"]:
            session["user"]=user["email"]
            session["name"]=user["name"]
            return redirect("/dashboard")
        return render_template("login.html",error="Invalid credentials")
        
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
        
    conn=get_db()
    bookings=conn.execute("SELECT * FROM bookings WHERE email=?",
                          (session["user"],)).fetchall()
    conn.close()
    
    return render_template("dashboard.html",name=session["name"],bookings=bookings)

@app.route("/bus")
def bus():
    return render_template("bus.html",buses=bus_data)

@app.route("/train")
def train():
    return render_template("train.html",trains=train_data)

@app.route("/flight")
def flight():
    return render_template("flight.html",flights=flight_data)

@app.route("/hotels")
def hotels():
    return render_template("hotels.html",hotels=hotel_data)

@app.route("/seat/<transport_id>/<price>")
def seat(transport_id,price):
    if "user" not in session:
        return redirect("/login")
    return render_template("seat.html",id=transport_id,price=price)

@app.route("/book", methods=["POST"])
def book():
    tid=request.form["transport_id"]
    seats=request.form["seat"]
    price=request.form["price"]
    
    ttype,src,dst,details=get_transport_info(tid)
    
    session["booking"]={
        "transport_id":tid,
        "type":ttype,
        "source":src,
        "destination":dst,
        "details":details,
        "seat":seats,
        "price":price,
        "date":str(datetime.date.today())
    }
    
    return render_template("payment.html",booking=session["booking"])

@app.route("/payment", methods=["POST"])
def payment():
    if "booking" not in session:
        return redirect("/dashboard")
        
    data=session["booking"]
    bid=str(uuid.uuid4())[:8]
    
    conn=get_db()
    conn.execute("""
    INSERT INTO bookings VALUES (?,?,?,?,?,?,?,?,?,?)
    """,(bid,session["user"],data["transport_id"],data["type"],
         data["source"],data["destination"],data["details"],
         data["seat"],data["price"],data["date"]))
    conn.commit()
    conn.close()
    
    data["booking_id"]=bid
    session.pop("booking",None)
    
    return render_template("ticket.html",booking=data)

@app.route("/remove_booking", methods=["POST"])
def remove_booking():
    bid=request.form["booking_id"]
    conn=get_db()
    conn.execute("DELETE FROM bookings WHERE booking_id=?",(bid,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__=="__main__":
    init_db()
    app.run(debug=True)
