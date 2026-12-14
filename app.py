
import os, sqlite3, secrets
from functools import wraps
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, make_response
from werkzeug.security import generate_password_hash, check_password_hash

APP_NAME = "নিউ মডেল একাডেমী"
DB_PATH = os.environ.get("DATABASE_PATH", "school.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))

def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT);
    CREATE TABLE IF NOT EXISTS students(
      id INTEGER PRIMARY KEY, student_id TEXT UNIQUE NOT NULL, name_bn TEXT NOT NULL,
      name_en TEXT, father TEXT, mother TEXT, class_name TEXT NOT NULL, section TEXT,
      roll TEXT, session_year TEXT, dob TEXT, gender TEXT, address TEXT
    );
    CREATE TABLE IF NOT EXISTS exams(
      id INTEGER PRIMARY KEY, title TEXT NOT NULL, class_name TEXT NOT NULL,
      session_year TEXT NOT NULL, exam_date TEXT
    );
    CREATE TABLE IF NOT EXISTS subjects(
      id INTEGER PRIMARY KEY, class_name TEXT NOT NULL, subject_name TEXT NOT NULL,
      full_marks REAL DEFAULT 100, pass_marks REAL DEFAULT 33,
      UNIQUE(class_name, subject_name)
    );
    CREATE TABLE IF NOT EXISTS marks(
      id INTEGER PRIMARY KEY, exam_id INTEGER NOT NULL, student_id INTEGER NOT NULL,
      subject_id INTEGER NOT NULL, written REAL DEFAULT 0, mcq REAL DEFAULT 0,
      practical REAL DEFAULT 0, UNIQUE(exam_id, student_id, subject_id)
    );
    """)
    if not c.execute("SELECT id FROM users WHERE username='admin'").fetchone():
        c.execute("INSERT INTO users(username,password) VALUES(?,?)",
                  ("admin", generate_password_hash(os.environ.get("ADMIN_PASSWORD","ChangeMe123!"))))
    c.commit(); c.close()

init_db()

def login_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get("uid"): return redirect(url_for("login"))
        return f(*a, **kw)
    return w

BASE = """
<!doctype html><html lang="bn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} | নিউ মডেল একাডেমী</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
body{background:#f4f7fb;font-family:system-ui,'Noto Sans Bengali',sans-serif}.navbar{background:#123b63}
.card{border:0;box-shadow:0 3px 14px #16324f12}.brand{font-weight:700}.table th{background:#eaf1f8}
@media print{.no-print,.navbar,form,.btn{display:none!important}body{background:white}.card{box-shadow:none}}
</style></head><body>
<nav class="navbar navbar-expand-lg navbar-dark no-print"><div class="container"><a class="navbar-brand brand" href="{{ url_for('home') }}">নিউ মডেল একাডেমী</a>
<div class="navbar-nav ms-auto">{% if session.uid %}<a class="nav-link" href="{{ url_for('home') }}">ড্যাশবোর্ড</a><a class="nav-link" href="{{ url_for('students') }}">শিক্ষার্থী</a><a class="nav-link" href="{{ url_for('exams') }}">পরীক্ষা</a><a class="nav-link" href="{{ url_for('subjects') }}">বিষয়</a><a class="nav-link" href="{{ url_for('logout') }}">লগআউট</a>{% endif %}</div></div></nav>
<main class="container py-4">{% with messages=get_flashed_messages() %}{% if messages %}{% for m in messages %}<div class="alert alert-info">{{m}}</div>{% endfor %}{% endif %}{% endwith %}{{ body|safe }}</main>
</body></html>
"""
def page(title, body, **ctx):
    return render_template_string(BASE, title=title, body=render_template_string(body, **ctx))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        c=db(); u=c.execute("SELECT * FROM users WHERE username=?",(request.form["username"],)).fetchone(); c.close()
        if u and check_password_hash(u["password"],request.form["password"]):
            session["uid"]=u["id"]; return redirect(url_for("home"))
        flash("ইউজারনেম অথবা পাসওয়ার্ড সঠিক নয়।")
    return page("লগইন", """<div class="row justify-content-center"><div class="col-md-5"><div class="card p-4"><h3>অ্যাডমিন লগইন</h3><form method="post"><label class="form-label">Username</label><input class="form-control mb-3" name="username" required><label class="form-label">Password</label><input class="form-control mb-3" type="password" name="password" required><button class="btn btn-primary w-100">লগইন</button></form><small class="text-muted mt-3">প্রাথমিক লগইন: admin / ChangeMe123!</small></div></div></div>""")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.route("/")
@login_required
def home():
    c=db()
    counts=[c.execute("SELECT COUNT(*) FROM students").fetchone()[0],
            c.execute("SELECT COUNT(*) FROM exams").fetchone()[0],
            c.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]]
    c.close()
    return page("ড্যাশবোর্ড", """<div class="p-4 mb-4 rounded-3 text-white" style="background:linear-gradient(120deg,#123b63,#1976a8)"><h2>নিউ মডেল একাডেমী</h2><div>গৌরিপুর-পদ্মবিলা, কালিয়া, নড়াইল</div><p class="mb-0">Student Result & Certificate Management System</p></div>
    <div class="row g-3">{% for label,n in [('শিক্ষার্থী',counts[0]),('পরীক্ষা',counts[1]),('বিষয়',counts[2])] %}<div class="col-md-4"><div class="card p-4"><div class="text-muted">{{label}}</div><h2>{{n}}</h2></div></div>{% endfor %}</div>
    <div class="card p-4 mt-4"><h5>কাজের ধাপ</h5><ol><li>শিক্ষার্থী যোগ করুন</li><li>শ্রেণিভিত্তিক বিষয় যোগ করুন</li><li>পরীক্ষা তৈরি করুন</li><li>নম্বর এন্ট্রি করে ফলাফল দেখুন</li><li>মার্কশিট বা সার্টিফিকেট প্রিন্ট করুন</li></ol><p class="text-danger mb-0">প্রথম লগইনের পর অবশ্যই ডিফল্ট পাসওয়ার্ড পরিবর্তন করুন।</p><a class="btn btn-outline-primary mt-3" href="{{url_for('password')}}">পাসওয়ার্ড পরিবর্তন</a></div>""", counts=counts)

@app.route("/password", methods=["GET","POST"])
@login_required
def password():
    if request.method=="POST":
        c=db(); u=c.execute("SELECT * FROM users WHERE id=?",(session["uid"],)).fetchone()
        if not check_password_hash(u["password"],request.form["old"]): flash("পুরোনো পাসওয়ার্ড ভুল।")
        elif len(request.form["new"])<10: flash("নতুন পাসওয়ার্ড কমপক্ষে ১০ অক্ষরের হতে হবে।")
        elif request.form["new"]!=request.form["confirm"]: flash("নতুন পাসওয়ার্ড মিলছে না।")
        else:
            c.execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(request.form["new"]),session["uid"])); c.commit(); flash("পাসওয়ার্ড পরিবর্তন হয়েছে।")
        c.close()
    return page("পাসওয়ার্ড", """<div class="card p-4 col-md-6"><h4>পাসওয়ার্ড পরিবর্তন</h4><form method="post"><input class="form-control mb-2" type="password" name="old" placeholder="বর্তমান পাসওয়ার্ড" required><input class="form-control mb-2" type="password" name="new" placeholder="নতুন পাসওয়ার্ড (কমপক্ষে ১০ অক্ষর)" required><input class="form-control mb-3" type="password" name="confirm" placeholder="নতুন পাসওয়ার্ড আবার লিখুন" required><button class="btn btn-primary">আপডেট</button></form></div>""")

@app.route("/students", methods=["GET","POST"])
@login_required
def students():
    c=db()
    if request.method=="POST":
        try:
            c.execute("""INSERT INTO students(student_id,name_bn,name_en,father,mother,class_name,section,roll,session_year,dob,gender,address)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", tuple(request.form.get(k,"").strip() for k in
            ["student_id","name_bn","name_en","father","mother","class_name","section","roll","session_year","dob","gender","address"]))
            c.commit(); flash("শিক্ষার্থী সংরক্ষণ হয়েছে।")
        except sqlite3.IntegrityError: flash("এই Student ID আগে থেকেই আছে।")
    rows=c.execute("SELECT * FROM students ORDER BY class_name,roll").fetchall(); c.close()
    return page("শিক্ষার্থী", """<div class="card p-4 mb-4"><h4>নতুন শিক্ষার্থী যোগ করুন</h4><form method="post" class="row g-2">
    {% for key,label,req in fields %}<div class="col-md-4"><label class="form-label">{{label}}</label><input class="form-control" name="{{key}}" {% if req %}required{% endif %}></div>{% endfor %}
    <div class="col-12"><button class="btn btn-primary">সংরক্ষণ</button></div></form></div>
    <div class="card p-3"><h4>শিক্ষার্থী তালিকা</h4><div class="table-responsive"><table class="table table-striped"><thead><tr><th>ID</th><th>নাম</th><th>শ্রেণি</th><th>রোল</th><th>সেশন</th></tr></thead><tbody>{% for s in rows %}<tr><td>{{s.student_id}}</td><td>{{s.name_bn}}<br><small>{{s.name_en}}</small></td><td>{{s.class_name}}</td><td>{{s.roll}}</td><td>{{s.session_year}}</td></tr>{% endfor %}</tbody></table></div></div>""",
    fields=[("student_id","Student ID / আইডি",True),("name_bn","শিক্ষার্থীর নাম (বাংলা)",True),("name_en","Name (English)",False),("father","পিতার নাম",False),("mother","মাতার নাম",False),("class_name","শ্রেণি (৬ষ্ঠ/৭ম/৮ম/৯ম/১০ম)",True),("section","শাখা",False),("roll","রোল",False),("session_year","শিক্ষাবর্ষ",False),("dob","জন্মতারিখ (YYYY-MM-DD)",False),("gender","লিঙ্গ",False),("address","ঠিকানা",False)], rows=rows)

@app.route("/subjects", methods=["GET","POST"])
@login_required
def subjects():
    c=db()
    if request.method=="POST":
        try:
            c.execute("INSERT INTO subjects(class_name,subject_name,full_marks,pass_marks) VALUES(?,?,?,?)",
            (request.form["class_name"],request.form["subject_name"],float(request.form["full_marks"]),float(request.form["pass_marks"])))
            c.commit(); flash("বিষয় যোগ হয়েছে।")
        except (sqlite3.IntegrityError,ValueError): flash("বিষয়টি আগে আছে অথবা নম্বর ভুল।")
    rows=c.execute("SELECT * FROM subjects ORDER BY class_name,subject_name").fetchall(); c.close()
    return page("বিষয়", """<div class="card p-4 mb-3"><h4>বিষয় যোগ করুন</h4><form method="post" class="row g-2"><div class="col-md-3"><input class="form-control" name="class_name" placeholder="শ্রেণি" required></div><div class="col-md-4"><input class="form-control" name="subject_name" placeholder="বিষয়ের নাম" required></div><div class="col-md-2"><input class="form-control" name="full_marks" type="number" step="0.5" value="100" placeholder="পূর্ণমান"></div><div class="col-md-2"><input class="form-control" name="pass_marks" type="number" step="0.5" value="33" placeholder="পাস নম্বর"></div><div class="col-md-1"><button class="btn btn-primary">যোগ</button></div></form></div><div class="card p-3"><h4>বিষয় তালিকা</h4><table class="table"><tr><th>শ্রেণি</th><th>বিষয়</th><th>পূর্ণমান</th><th>পাস</th></tr>{% for s in rows %}<tr><td>{{s.class_name}}</td><td>{{s.subject_name}}</td><td>{{s.full_marks}}</td><td>{{s.pass_marks}}</td></tr>{% endfor %}</table></div>""",rows=rows)

@app.route("/exams", methods=["GET","POST"])
@login_required
def exams():
    c=db()
    if request.method=="POST":
        c.execute("INSERT INTO exams(title,class_name,session_year,exam_date) VALUES(?,?,?,?)",
        (request.form["title"],request.form["class_name"],request.form["session_year"],request.form.get("exam_date","")))
        c.commit(); flash("পরীক্ষা তৈরি হয়েছে।")
    rows=c.execute("SELECT * FROM exams ORDER BY id DESC").fetchall(); c.close()
    return page("পরীক্ষা", """<div class="card p-4 mb-3"><h4>পরীক্ষা তৈরি করুন</h4><form method="post" class="row g-2"><div class="col-md-4"><select class="form-select" name="title">{% for x in ['অর্ধবার্ষিক','বার্ষিক','নির্বাচনী','মডেল টেস্ট'] %}<option>{{x}}</option>{% endfor %}</select></div><div class="col-md-2"><input class="form-control" name="class_name" placeholder="শ্রেণি" required></div><div class="col-md-2"><input class="form-control" name="session_year" placeholder="শিক্ষাবর্ষ" required></div><div class="col-md-2"><input class="form-control" type="date" name="exam_date"></div><div class="col-md-2"><button class="btn btn-primary">তৈরি</button></div></form></div><div class="card p-3"><h4>পরীক্ষাসমূহ</h4><table class="table"><tr><th>ID</th><th>পরীক্ষা</th><th>শ্রেণি</th><th>সেশন</th><th>কাজ</th></tr>{% for e in rows %}<tr><td>{{e.id}}</td><td>{{e.title}}</td><td>{{e.class_name}}</td><td>{{e.session_year}}</td><td><a class="btn btn-sm btn-outline-primary" href="{{url_for('marks',exam_id=e.id)}}">নম্বর এন্ট্রি</a> <a class="btn btn-sm btn-outline-success" href="{{url_for('results',exam_id=e.id)}}">ফলাফল</a></td></tr>{% endfor %}</table></div>""",rows=rows)

@app.route("/marks/<int:exam_id>", methods=["GET","POST"])
@login_required
def marks(exam_id):
    c=db(); exam=c.execute("SELECT * FROM exams WHERE id=?",(exam_id,)).fetchone()
    if not exam: c.close(); return "পরীক্ষা পাওয়া যায়নি",404
    students=c.execute("SELECT * FROM students WHERE class_name=? ORDER BY roll",(exam["class_name"],)).fetchall()
    subjects=c.execute("SELECT * FROM subjects WHERE class_name=? ORDER BY subject_name",(exam["class_name"],)).fetchall()
    if request.method=="POST":
        for s in students:
            for sub in subjects:
                key=f'{s["id"]}_{sub["id"]}'
                try: w=float(request.form.get("w_"+key,0) or 0); m=float(request.form.get("m_"+key,0) or 0); p=float(request.form.get("p_"+key,0) or 0)
                except ValueError: continue
                if min(w,m,p)<0 or w+m+p>sub["full_marks"]: continue
                c.execute("""INSERT INTO marks(exam_id,student_id,subject_id,written,mcq,practical) VALUES(?,?,?,?,?,?)
                ON CONFLICT(exam_id,student_id,subject_id) DO UPDATE SET written=excluded.written,mcq=excluded.mcq,practical=excluded.practical""",
                (exam_id,s["id"],sub["id"],w,m,p))
        c.commit(); flash("নম্বর সংরক্ষণ হয়েছে।")
    existing={(r["student_id"],r["subject_id"]):r for r in c.execute("SELECT * FROM marks WHERE exam_id=?",(exam_id,)).fetchall()}
    c.close()
    return page("নম্বর এন্ট্রি", """<div class="card p-3"><h4>{{exam.title}} — শ্রেণি {{exam.class_name}}</h4><p>প্রতিটি বিষয়ের লিখিত + MCQ + ব্যবহারিক নম্বরের যোগফল পূর্ণমানের বেশি হতে পারবে না।</p><form method="post"><div class="table-responsive"><table class="table table-bordered table-sm"><thead><tr><th>শিক্ষার্থী</th>{% for sub in subjects %}<th colspan="3">{{sub.subject_name}}<br><small>পূর্ণমান {{sub.full_marks}}</small><br><small>লিখিত / MCQ / ব্যবহারিক</small></th>{% endfor %}</tr></thead><tbody>{% for s in students %}<tr><td>{{s.roll}}. {{s.name_bn}}</td>{% for sub in subjects %}{% set r=existing.get((s.id,sub.id)) %}{% for typ,val in [('w',r.written if r else 0),('m',r.mcq if r else 0),('p',r.practical if r else 0)] %}<td style="min-width:65px"><input class="form-control form-control-sm" type="number" min="0" step="0.5" name="{{typ}}_{{s.id}}_{{sub.id}}" value="{{val}}"></td>{% endfor %}{% endfor %}</tr>{% endfor %}</tbody></table></div><button class="btn btn-primary">নম্বর সংরক্ষণ</button></form></div>""",exam=exam,students=students,subjects=subjects,existing=existing)

def grade(mark, full, passed):
    pct=(mark/full*100) if full else 0
    if mark<passed: return ("F",0.0)
    if pct>=80:return ("A+",5.0)
    if pct>=70:return ("A",4.0)
    if pct>=60:return ("A-",3.5)
    if pct>=50:return ("B",3.0)
    if pct>=40:return ("C",2.0)
    return ("D",1.0)

@app.route("/results/<int:exam_id>")
@login_required
def results(exam_id):
    c=db(); exam=c.execute("SELECT * FROM exams WHERE id=?",(exam_id,)).fetchone()
    if not exam: c.close(); return "পরীক্ষা পাওয়া যায়নি",404
    students=c.execute("SELECT * FROM students WHERE class_name=? ORDER BY roll",(exam["class_name"],)).fetchall()
    subs=c.execute("SELECT * FROM subjects WHERE class_name=?",(exam["class_name"],)).fetchall()
    marks_rows=c.execute("SELECT * FROM marks WHERE exam_id=?",(exam_id,)).fetchall(); c.close()
    md={(m["student_id"],m["subject_id"]):m for m in marks_rows}
    out=[]
    for s in students:
        total=gp=0; fail=False; details=[]
        for sub in subs:
            m=md.get((s["id"],sub["id"])); score=(m["written"]+m["mcq"]+m["practical"]) if m else 0
            g,point=grade(score,sub["full_marks"],sub["pass_marks"])
            total+=score; gp+=point
            if g=="F": fail=True
            details.append((sub["subject_name"],score,sub["full_marks"],g,point))
        gpa=0 if fail or not subs else round(gp/len(subs),2)
        out.append({"s":s,"total":total,"gpa":gpa,"status":"অকৃতকার্য" if fail else "কৃতকার্য","details":details})
    out.sort(key=lambda x:(x["status"]!="কৃতকার্য",-x["total"]))
    return page("ফলাফল", """<div class="card p-3"><div class="text-center"><h3>নিউ মডেল একাডেমী</h3><div>গৌরিপুর-পদ্মবিলা, কালিয়া, নড়াইল</div><h5>{{exam.title}} ফলাফল — শ্রেণি {{exam.class_name}} — {{exam.session_year}}</h5></div><div class="d-flex justify-content-between no-print mb-2"><a class="btn btn-outline-secondary" href="{{url_for('exams')}}">ফিরে যান</a><button class="btn btn-primary" onclick="window.print()">প্রিন্ট / PDF</button></div><table class="table table-bordered"><tr><th>মেধাক্রম</th><th>রোল</th><th>শিক্ষার্থীর নাম</th><th>মোট নম্বর</th><th>GPA</th><th>ফলাফল</th><th class="no-print">মার্কশিট</th></tr>{% for r in out %}<tr><td>{{loop.index}}</td><td>{{r.s.roll}}</td><td>{{r.s.name_bn}}</td><td>{{r.total}}</td><td>{{r.gpa}}</td><td>{{r.status}}</td><td class="no-print"><a href="{{url_for('marksheet',exam_id=exam.id,student_id=r.s.id)}}">দেখুন</a></td></tr>{% endfor %}</table></div>""",exam=exam,out=out)

@app.route("/marksheet/<int:exam_id>/<int:student_id>")
@login_required
def marksheet(exam_id,student_id):
    c=db(); exam=c.execute("SELECT * FROM exams WHERE id=?",(exam_id,)).fetchone()
    s=c.execute("SELECT * FROM students WHERE id=?",(student_id,)).fetchone()
    if not exam or not s: c.close(); return "তথ্য পাওয়া যায়নি",404
    subs=c.execute("SELECT * FROM subjects WHERE class_name=?",(s["class_name"],)).fetchall()
    marks=c.execute("SELECT * FROM marks WHERE exam_id=? AND student_id=?",(exam_id,student_id)).fetchall(); c.close()
    md={m["subject_id"]:m for m in marks}; details=[]; total=gp=0; fail=False
    for sub in subs:
        m=md.get(sub["id"]); score=m["written"]+m["mcq"]+m["practical"] if m else 0
        g,p=grade(score,sub["full_marks"],sub["pass_marks"]); total+=score; gp+=p; fail |= g=="F"
        details.append((sub["subject_name"],sub["full_marks"],score,g,p))
    gpa=0 if fail or not subs else round(gp/len(subs),2)
    return page("মার্কশিট", """<div class="card p-4"><div class="text-center"><h2>নিউ মডেল একাডেমী</h2><p>গৌরিপুর-পদ্মবিলা, কালিয়া, নড়াইল</p><h4>Academic Transcript / একাডেমিক মার্কশিট</h4><h5>{{exam.title}} — {{exam.session_year}}</h5></div><hr><div class="row"><div class="col-md-6">নাম: {{s.name_bn}}<br>পিতার নাম: {{s.father}}<br>শ্রেণি: {{s.class_name}}</div><div class="col-md-6">Student ID: {{s.student_id}}<br>রোল: {{s.roll}}<br>শাখা: {{s.section}}</div></div><table class="table table-bordered mt-3"><tr><th>বিষয়</th><th>পূর্ণমান</th><th>প্রাপ্ত নম্বর</th><th>গ্রেড</th><th>GP</th></tr>{% for d in details %}<tr>{% for v in d %}<td>{{v}}</td>{% endfor %}</tr>{% endfor %}</table><h5>মোট নম্বর: {{total}} | GPA: {{gpa}} | ফলাফল: {{'অকৃতকার্য' if fail else 'কৃতকার্য'}}</h5><div class="row mt-5 text-center"><div class="col">শ্রেণি শিক্ষকের স্বাক্ষর</div><div class="col">প্রধান শিক্ষকের স্বাক্ষর ও সিল</div></div><div class="text-end no-print mt-4"><button class="btn btn-primary" onclick="window.print()">প্রিন্ট / PDF</button></div></div>""",exam=exam,s=s,details=details,total=total,gpa=gpa,fail=fail)

@app.route("/certificate", methods=["GET","POST"])
@login_required
def certificate():
    c=db(); students=c.execute("SELECT * FROM students ORDER BY class_name,roll").fetchall()
    selected=None
    if request.method=="POST":
        selected=c.execute("SELECT * FROM students WHERE id=?",(request.form["student_id"],)).fetchone()
    c.close()
    return page("সার্টিফিকেট", """<div class="card p-4 no-print mb-3"><h4>প্রশংসাপত্র / Testimonial তৈরি</h4><form method="post" class="row g-2"><div class="col-md-9"><select class="form-select" name="student_id" required><option value="">শিক্ষার্থী নির্বাচন</option>{% for s in students %}<option value="{{s.id}}">{{s.class_name}} | {{s.roll}} | {{s.name_bn}}</option>{% endfor %}</select></div><div class="col-md-3"><button class="btn btn-primary w-100">তৈরি করুন</button></div></form></div>{% if selected %}<div class="card p-5"><div class="text-center"><h2>নিউ মডেল একাডেমী</h2><p>গৌরিপুর-পদ্মবিলা, কালিয়া, নড়াইল</p><h3 class="mt-5">প্রশংসাপত্র</h3><h5>TESTIMONIAL</h5></div><p class="mt-5" style="line-height:2.2;text-align:justify">এই মর্মে প্রত্যয়ন করা যাচ্ছে যে, <b>{{selected.name_bn}}</b>, পিতা: {{selected.father or '—'}}, মাতা: {{selected.mother or '—'}}, এই প্রতিষ্ঠানের {{selected.class_name}} শ্রেণির একজন শিক্ষার্থী। প্রতিষ্ঠানের নথি অনুযায়ী তার আচরণ ও অধ্যয়ন সংক্রান্ত তথ্য যাচাই সাপেক্ষে এই প্রশংসাপত্র প্রদান করা হলো।</p><p>তার উজ্জ্বল ভবিষ্যৎ কামনা করি।</p><div class="row mt-5 text-center"><div class="col">তারিখ: __________</div><div class="col">প্রধান শিক্ষক<br>স্বাক্ষর ও সিল</div></div><div class="text-end no-print"><button class="btn btn-primary" onclick="window.print()">প্রিন্ট / PDF</button></div></div>{% endif %}""",students=students,selected=selected)

@app.route("/health")
def health(): return {"status":"ok","app":"New Model Academy Result System"}

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=False)
