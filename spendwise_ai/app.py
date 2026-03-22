"""
SpendWise AI – Main Application Entry Point
"""
import os, sys, re
from datetime import datetime, timedelta, date
from collections import defaultdict
import calendar

from flask import (Flask, render_template, redirect, url_for, flash,
                   request, session, jsonify, send_file)
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from flask_mail import Mail
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.models import db, User, Admin, Expense, Budget, Notification, AdminLog
from email_utils.mailer import (send_welcome_email, send_budget_alert,
                                send_monthly_summary, send_password_reset)
from advisor import generate_advice

# ── App setup ──────────────────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY']                  = os.environ.get('SECRET_KEY', 'spendwise-super-secret-2025')
app.config['SQLALCHEMY_DATABASE_URI']     = os.environ.get('DATABASE_URL', 'sqlite:///spendwise.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['REMEMBER_COOKIE_DURATION']   = timedelta(days=30)
app.config['REMEMBER_COOKIE_HTTPONLY']   = True
app.config['SESSION_COOKIE_HTTPONLY']    = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)

# Mail
app.config['MAIL_SERVER']         = os.environ.get('MAIL_SERVER',   'smtp.gmail.com')
app.config['MAIL_PORT']           = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS']        = True
app.config['MAIL_USERNAME']       = os.environ.get('MAIL_USERNAME', 'spendwiseai16@gmail.com')
app.config['MAIL_PASSWORD']       = os.environ.get('MAIL_PASSWORD', 'szoc cjjy ejiy edci')
app.config['MAIL_DEFAULT_SENDER'] = ('SpendWise AI', os.environ.get('MAIL_USERNAME', 'spendwiseai16@gmail.com'))

db.init_app(app)
mail      = Mail(app)
login_mgr = LoginManager(app)
login_mgr.login_view         = 'login'
login_mgr.login_message      = 'Please log in to access SpendWise AI.'
login_mgr.login_message_category = 'info'
serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])

# ── UPDATED: categories now match the JS auto-categorization keywords ──────
CATEGORIES = ['Food', 'Shopping', 'Transport', 'Health', 'Entertainment',
              'Education', 'Bills', 'Groceries', 'Savings', 'Other']

@login_mgr.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def email_valid(e):
    return re.match(r'^[\w.+-]+@[\w-]+\.[a-z]{2,}$', e, re.IGNORECASE)

def strong_password(p):
    return (len(p) >= 8 and
            any(c.isupper() for c in p) and
            any(c.isdigit() for c in p))

def current_month_str():
    return date.today().strftime('%m-%Y')

def get_budget(user_id, month_str):
    return Budget.query.filter_by(user_id=user_id, month_year=month_str).first()

def month_expenses(user_id, month_str):
    m, y = map(int, month_str.split('-'))
    start = date(y, m, 1)
    end   = date(y, m, calendar.monthrange(y, m)[1])
    return Expense.query.filter(
        Expense.user_id == user_id,
        Expense.expense_date >= start,
        Expense.expense_date <= end
    ).all()

def check_budget_alert(user):
    ms = current_month_str()
    bud = get_budget(user.id, ms)
    if not bud or bud.alert_sent or not user.email_notify:
        return
    exps  = month_expenses(user.id, ms)
    total = sum(e.amount for e in exps)
    if total >= bud.budget_amount * 0.8:
        try:
            send_budget_alert(mail, user.name, user.email,
                              total, bud.budget_amount, total/bud.budget_amount*100)
            bud.alert_sent = True
            db.session.commit()
        except Exception:
            pass

# ─────────────────────────────────────────────
# Landing Page
# ─────────────────────────────────────────────
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# ─────────────────────────────────────────────
# Auth – Register
# ─────────────────────────────────────────────
@app.route('/register', methods=['GET','POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        name    = request.form.get('name','').strip()
        email   = request.form.get('email','').strip().lower()
        pw      = request.form.get('password','')
        pw2     = request.form.get('confirm_password','')
        notify  = request.form.get('email_notify') == 'on'
        errors  = []
        if not name or len(name) < 2:
            errors.append('Name must be at least 2 characters.')
        if not email or not email_valid(email):
            errors.append('Please enter a valid email address.')
        if not strong_password(pw):
            errors.append('Password must be at least 8 characters and include an uppercase letter and a number.')
        if pw != pw2:
            errors.append('Passwords do not match.')
        if User.query.filter_by(email=email).first():
            errors.append('An account with this email already exists.')
        if errors:
            for e in errors: flash(e, 'error')
            return render_template('register.html')
        user = User(name=name, email=email, email_notify=notify)
        user.set_password(pw)
        db.session.add(user)
        db.session.commit()
        try: send_welcome_email(mail, name, email)
        except Exception: pass
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# ─────────────────────────────────────────────
# Auth – Login
# ─────────────────────────────────────────────
@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email  = request.form.get('email','').strip().lower()
        pw     = request.form.get('password','')
        remember = request.form.get('remember') == 'on'
        user   = User.query.filter_by(email=email).first()
        if not user or not user.check_password(pw):
            flash('Invalid email or password.', 'error')
            return render_template('login.html')
        if not user.is_active:
            flash('Your account has been suspended. Please contact support.', 'error')
            return render_template('login.html')
        login_user(user, remember=remember, duration=timedelta(days=30))
        user.last_login = datetime.utcnow()
        db.session.commit()
        session.permanent = True
        return redirect(url_for('dashboard'))
    return render_template('login.html')

# ─────────────────────────────────────────────
# Auth – Logout
# ─────────────────────────────────────────────
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ─────────────────────────────────────────────
# Auth – Forgot / Reset Password
# ─────────────────────────────────────────────
@app.route('/forgot-password', methods=['GET','POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        user  = User.query.filter_by(email=email).first()
        if user:
            token     = serializer.dumps(email, salt='pw-reset')
            reset_url = url_for('reset_password', token=token, _external=True)
            try: send_password_reset(mail, email, reset_url)
            except Exception: pass
        flash('If that email exists, a reset link has been sent.', 'info')
        return redirect(url_for('login'))
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET','POST'])
def reset_password(token):
    try:
        email = serializer.loads(token, salt='pw-reset', max_age=1800)
    except (SignatureExpired, BadSignature):
        flash('Reset link is invalid or has expired.', 'error')
        return redirect(url_for('forgot_password'))
    user = User.query.filter_by(email=email).first_or_404()
    if request.method == 'POST':
        pw  = request.form.get('password','')
        pw2 = request.form.get('confirm_password','')
        if not strong_password(pw):
            flash('Password must be at least 8 characters with uppercase and number.', 'error')
            return render_template('reset_password.html', token=token)
        if pw != pw2:
            flash('Passwords do not match.', 'error')
            return render_template('reset_password.html', token=token)
        user.set_password(pw)
        db.session.commit()
        flash('Password updated! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('reset_password.html', token=token)

# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    today   = date.today()
    ms      = current_month_str()
    today_exps  = Expense.query.filter(
        Expense.user_id==current_user.id,
        Expense.expense_date==today
    ).order_by(Expense.expense_date.desc()).all()
    month_exps  = month_expenses(current_user.id, ms)
    recent_exps = Expense.query.filter_by(user_id=current_user.id)\
                    .order_by(Expense.expense_date.desc()).limit(5).all()
    bud         = get_budget(current_user.id, ms)
    today_total = sum(e.amount for e in today_exps)
    month_total = sum(e.amount for e in month_exps)
    bud_amt     = bud.budget_amount if bud else 0
    remaining   = bud_amt - month_total if bud else 0
    bud_pct     = (month_total / bud_amt * 100) if bud_amt else 0
    check_budget_alert(current_user)
    return render_template('dashboard.html',
        today_total=today_total, month_total=month_total,
        remaining=remaining, bud_pct=bud_pct,
        bud_amt=bud_amt, recent_exps=recent_exps,
        today=today, categories=CATEGORIES)

# ─────────────────────────────────────────────
# Expenses – CRUD
# ─────────────────────────────────────────────
@app.route('/expenses')
@login_required
def expenses():
    category = request.args.get('category','')
    start    = request.args.get('start','')
    end      = request.args.get('end','')
    q = Expense.query.filter_by(user_id=current_user.id)
    if category: q = q.filter_by(category=category)
    if start:
        try: q = q.filter(Expense.expense_date >= datetime.strptime(start,'%Y-%m-%d').date())
        except ValueError: pass
    if end:
        try: q = q.filter(Expense.expense_date <= datetime.strptime(end,'%Y-%m-%d').date())
        except ValueError: pass
    exps = q.order_by(Expense.expense_date.desc()).all()
    today = date.today()
    ms    = current_month_str()
    today_total = sum(e.amount for e in Expense.query.filter(
        Expense.user_id==current_user.id, Expense.expense_date==today).all())
    month_total = sum(e.amount for e in month_expenses(current_user.id, ms))
    return render_template('expenses.html', expenses=exps,
        categories=CATEGORIES, today_total=today_total,
        month_total=month_total,
        sel_cat=category, sel_start=start, sel_end=end)

@app.route('/expenses/add', methods=['POST'])
@login_required
def add_expense():
    title    = request.form.get('title','').strip()
    category = request.form.get('category','')
    amount   = request.form.get('amount','0')
    exp_date = request.form.get('expense_date','')
    notes    = request.form.get('notes','').strip()
    errors   = []
    if not title:          errors.append('Title is required.')
    if category not in CATEGORIES: errors.append('Invalid category.')
    try:
        amount = float(amount)
        if amount <= 0: raise ValueError
    except ValueError:    errors.append('Amount must be a positive number.')
    try:
        exp_date = datetime.strptime(exp_date, '%Y-%m-%d').date()
    except ValueError:    errors.append('Invalid date.')
    if errors:
        for e in errors: flash(e,'error')
        return redirect(url_for('expenses'))
    exp = Expense(user_id=current_user.id, title=title, category=category,
                  amount=amount, expense_date=exp_date, notes=notes)
    db.session.add(exp)
    db.session.commit()
    check_budget_alert(current_user)
    flash('Expense added successfully!', 'success')
    return redirect(url_for('expenses'))

@app.route('/expenses/<int:eid>/edit', methods=['POST'])
@login_required
def edit_expense(eid):
    exp = Expense.query.filter_by(id=eid, user_id=current_user.id).first_or_404()
    exp.title    = request.form.get('title', exp.title).strip()
    exp.category = request.form.get('category', exp.category)
    try:    exp.amount = float(request.form.get('amount', exp.amount))
    except: pass
    try:    exp.expense_date = datetime.strptime(request.form.get('expense_date',''), '%Y-%m-%d').date()
    except: pass
    exp.notes = request.form.get('notes', exp.notes).strip()
    db.session.commit()
    flash('Expense updated.', 'success')
    return redirect(url_for('expenses'))

@app.route('/expenses/<int:eid>/delete', methods=['POST'])
@login_required
def delete_expense(eid):
    exp = Expense.query.filter_by(id=eid, user_id=current_user.id).first_or_404()
    db.session.delete(exp)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('expenses'))

# ─────────────────────────────────────────────
# Analytics
# ─────────────────────────────────────────────
@app.route('/analytics')
@login_required
def analytics():
    all_exps = Expense.query.filter_by(user_id=current_user.id).all()
    # Category totals
    cat_totals = defaultdict(float)
    for e in all_exps:
        cat_totals[e.category] += e.amount
    # Last 6 months
    today = date.today()
    monthly = {}
    for i in range(5, -1, -1):
        d   = (today.replace(day=1) - timedelta(days=i*28)).replace(day=1)
        key = d.strftime('%b %Y')
        ms  = d.strftime('%m-%Y')
        monthly[key] = sum(e.amount for e in month_expenses(current_user.id, ms))
    total_txns = len(all_exps)
    total_spent = sum(e.amount for e in all_exps)
    avg_expense = (total_spent / total_txns) if total_txns else 0
    top_cat = max(cat_totals, key=cat_totals.get) if cat_totals else 'N/A'
    # Month-over-month change
    this_ms = today.strftime('%m-%Y')
    m, y    = today.month, today.year
    last_m  = 12 if m==1 else m-1
    last_y  = y-1 if m==1 else y
    last_ms = f"{last_m:02d}-{last_y}"
    this_total = sum(e.amount for e in month_expenses(current_user.id, this_ms))
    last_total = sum(e.amount for e in month_expenses(current_user.id, last_ms))
    if last_total > 0:
        change_pct = ((this_total - last_total) / last_total) * 100
    else:
        change_pct = 0
    return render_template('analytics.html',
        cat_labels=list(cat_totals.keys()),
        cat_values=[round(v,2) for v in cat_totals.values()],
        month_labels=list(monthly.keys()),
        month_values=[round(v,2) for v in monthly.values()],
        total_txns=total_txns, total_spent=total_spent,
        avg_expense=avg_expense, top_cat=top_cat,
        change_pct=change_pct, this_total=this_total)

# ─────────────────────────────────────────────
# AI Advisor
# ─────────────────────────────────────────────
@app.route('/advisor')
@login_required
def advisor():
    all_exps = Expense.query.filter_by(user_id=current_user.id).all()
    bud      = get_budget(current_user.id, current_month_str())
    bud_amt  = bud.budget_amount if bud else None
    advice   = generate_advice(all_exps, bud_amt)
    return render_template('advisor.html', advice=advice)

# ─────────────────────────────────────────────
# Budget
# ─────────────────────────────────────────────
@app.route('/budget', methods=['GET','POST'])
@login_required
def budget():
    ms = current_month_str()
    if request.method == 'POST':
        try:
            amt = float(request.form.get('budget_amount', 0))
            if amt <= 0: raise ValueError
        except ValueError:
            flash('Please enter a valid budget amount.', 'error')
            return redirect(url_for('budget'))
        bud = get_budget(current_user.id, ms)
        if bud:
            bud.budget_amount = amt
            bud.alert_sent    = False
        else:
            bud = Budget(user_id=current_user.id, month_year=ms, budget_amount=amt)
            db.session.add(bud)
        db.session.commit()
        flash('Budget saved successfully!', 'success')
        return redirect(url_for('budget'))

    bud        = get_budget(current_user.id, ms)
    exps       = month_expenses(current_user.id, ms)
    spent      = sum(e.amount for e in exps)
    bud_amt    = bud.budget_amount if bud else 0
    remaining  = bud_amt - spent if bud else 0
    bud_pct    = min(100, (spent / bud_amt * 100)) if bud_amt else 0
    # Prediction
    today      = date.today()
    days_gone  = today.day
    days_total = calendar.monthrange(today.year, today.month)[1]
    daily_rate = (spent / days_gone) if days_gone else 0
    predicted  = daily_rate * days_total
    return render_template('budget.html',
        bud=bud, spent=spent, remaining=remaining,
        bud_pct=bud_pct, predicted=predicted,
        days_gone=days_gone, days_total=days_total,
        ms=ms, today=today)

# ─────────────────────────────────────────────
# Profile
# ─────────────────────────────────────────────
@app.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_info':
            current_user.name = request.form.get('name', current_user.name).strip()
            notify = request.form.get('email_notify') == 'on'
            current_user.email_notify = notify
            db.session.commit()
            flash('Profile updated.', 'success')
        elif action == 'change_password':
            old_pw = request.form.get('old_password','')
            new_pw = request.form.get('new_password','')
            if not current_user.check_password(old_pw):
                flash('Current password is incorrect.', 'error')
            elif not strong_password(new_pw):
                flash('New password must be at least 8 characters with uppercase and number.', 'error')
            else:
                current_user.set_password(new_pw)
                db.session.commit()
                flash('Password changed successfully.', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html')

# ─────────────────────────────────────────────
# Export
# ─────────────────────────────────────────────
@app.route('/export/csv')
@login_required
def export_csv():
    import csv, io
    exps = Expense.query.filter_by(user_id=current_user.id)\
               .order_by(Expense.expense_date.desc()).all()
    si  = io.StringIO()
    w   = csv.writer(si)
    w.writerow(['Date','Title','Category','Amount','Notes'])
    for e in exps:
        w.writerow([e.expense_date.strftime('%d-%m-%Y'), e.title, e.category, f'{e.amount:.2f}', e.notes or ''])
    output = io.BytesIO()
    output.write(si.getvalue().encode('utf-8-sig'))
    output.seek(0)
    return send_file(output, mimetype='text/csv',
                     as_attachment=True,
                     download_name='spendwise_expenses.csv')


# ─────────────────────────────────────────────
# Export – PDF Report
# ─────────────────────────────────────────────
@app.route('/export/report/pdf')
@login_required
def export_report_pdf():
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                        Table, TableStyle, HRFlowable)
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        flash('reportlab not installed. Run: pip install reportlab', 'error')
        return redirect(url_for('dashboard'))

    import io as _io
    from collections import defaultdict as _dd

    ms          = current_month_str()
    month_exps  = month_expenses(current_user.id, ms)
    bud         = get_budget(current_user.id, ms)
    bud_amt     = bud.budget_amount if bud else 0
    month_total = sum(e.amount for e in month_exps)
    remaining   = bud_amt - month_total if bud else 0
    bud_pct     = (month_total / bud_amt * 100) if bud_amt else 0
    now         = datetime.now().strftime('%d %B %Y, %I:%M %p')
    m, y        = map(int, ms.split('-'))
    month_name  = f"{calendar.month_name[m]} {y}"

    cat_totals = _dd(float)
    cat_counts = _dd(int)
    for e in month_exps:
        cat_totals[e.category] += e.amount
        cat_counts[e.category] += 1

    # Colors
    DARK  = colors.HexColor("#0f172a")
    GREEN = colors.HexColor("#10b981")
    WHITE = colors.white
    GRAY  = colors.HexColor("#94a3b8")
    LIGHT = colors.HexColor("#1e293b")
    DARK2 = colors.HexColor("#162032")
    NAVY  = colors.HexColor("#0f3460")

    def ps(name, sz, clr, bold=False, align=TA_CENTER, before=0, after=4):
        return ParagraphStyle(name, fontSize=sz, textColor=clr,
                              fontName="Helvetica-Bold" if bold else "Helvetica",
                              alignment=align, spaceBefore=before, spaceAfter=after)

    title_s  = ps("T", 18, WHITE,  bold=True,  after=6)
    sub_s    = ps("S",  9, GRAY,   after=4)
    head_s   = ps("H", 12, GREEN,  bold=True,  before=14, after=6)
    footer_s = ps("F",  7, GRAY)
    normal_s = ps("N",  9, WHITE,  after=6)

    story = []
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("SpendWise AI", title_s))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph(f"Monthly Expense Report — {month_name}", sub_s))
    story.append(Paragraph(f"Generated: {now}  |  User: {current_user.name}", sub_s))
    story.append(Spacer(1, 0.4*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=GREEN))
    story.append(Spacer(1, 0.4*cm))

    # Monthly Summary
    story.append(Paragraph("Monthly Summary", head_s))
    s_data = [
        ["Total Budget", "Total Spent", "Remaining", "Budget Used"],
        [
            f"Rs. {bud_amt:,.2f}" if bud_amt else "Not Set",
            f"Rs. {month_total:,.2f}",
            ("Over Rs. " if remaining < 0 else "Rs. ") + f"{abs(remaining):,.2f}",
            f"{bud_pct:.1f}%"
        ]
    ]
    st = Table(s_data, colWidths=[4.2*cm]*4)
    st.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  GREEN),
        ("TEXTCOLOR",     (0,0),(-1,0),  DARK),
        ("FONTNAME",      (0,0),(-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0),(-1,0),  9),
        ("BACKGROUND",    (0,1),(-1,-1), LIGHT),
        ("TEXTCOLOR",     (0,1),(-1,-1), WHITE),
        ("FONTNAME",      (0,1),(-1,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,1),(-1,-1), 11),
        ("ALIGN",         (0,0),(-1,-1), "CENTER"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("GRID",          (0,0),(-1,-1), 0.5, colors.HexColor("#334155")),
        ("TOPPADDING",    (0,0),(-1,-1), 10),
        ("BOTTOMPADDING", (0,0),(-1,-1), 10),
    ]))
    story.append(st)
    story.append(Spacer(1, 0.5*cm))

    # Category Breakdown
    if cat_totals:
        story.append(Paragraph("Category Breakdown", head_s))
        c_data = [["Category", "Transactions", "Total Spent", "% of Total"]]
        for cat in sorted(cat_totals, key=cat_totals.get, reverse=True):
            pct = (cat_totals[cat] / month_total * 100) if month_total else 0
            c_data.append([cat, str(cat_counts[cat]),
                           f"Rs. {cat_totals[cat]:,.2f}", f"{pct:.1f}%"])
        c_data.append(["TOTAL", str(len(month_exps)),
                       f"Rs. {month_total:,.2f}", "100%"])
        rc = len(c_data)
        ct = Table(c_data, colWidths=[4.5*cm, 3.5*cm, 4.3*cm, 4.5*cm])
        ct.setStyle(TableStyle([
            ("BACKGROUND",    (0,0),    (-1,0),    GREEN),
            ("TEXTCOLOR",     (0,0),    (-1,0),    DARK),
            ("FONTNAME",      (0,0),    (-1,0),    "Helvetica-Bold"),
            ("FONTSIZE",      (0,0),    (-1,-1),   9),
            ("TEXTCOLOR",     (0,1),    (-1,-1),   WHITE),
            ("ROWBACKGROUNDS",(0,1),    (-1,rc-2), [LIGHT, DARK2]),
            ("BACKGROUND",    (0,rc-1), (-1,-1),   NAVY),
            ("FONTNAME",      (0,rc-1), (-1,-1),   "Helvetica-Bold"),
            ("ALIGN",         (1,0),    (-1,-1),   "CENTER"),
            ("ALIGN",         (0,0),    (0,-1),    "LEFT"),
            ("GRID",          (0,0),    (-1,-1),   0.5, colors.HexColor("#334155")),
            ("TOPPADDING",    (0,0),    (-1,-1),   8),
            ("BOTTOMPADDING", (0,0),    (-1,-1),   8),
            ("LEFTPADDING",   (0,0),    (-1,-1),   10),
        ]))
        story.append(ct)
        story.append(Spacer(1, 0.5*cm))

    # All Transactions
    story.append(Paragraph("All Transactions This Month", head_s))
    if month_exps:
        t_data = [["Date", "Title", "Category", "Amount"]]
        for e in sorted(month_exps, key=lambda x: x.expense_date, reverse=True):
            t_data.append([
                e.expense_date.strftime("%d %b %Y"),
                (e.title[:32] + "...") if len(e.title) > 32 else e.title,
                e.category,
                f"Rs. {e.amount:,.2f}"
            ])
        tt = Table(t_data, colWidths=[3.5*cm, 6.5*cm, 3.5*cm, 3.3*cm])
        tt.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,0),  GREEN),
            ("TEXTCOLOR",     (0,0), (-1,0),  DARK),
            ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
            ("FONTSIZE",      (0,0), (-1,-1), 8.5),
            ("TEXTCOLOR",     (0,1), (-1,-1), WHITE),
            ("ROWBACKGROUNDS",(0,1), (-1,-1), [LIGHT, DARK2]),
            ("ALIGN",         (3,0), (3,-1),  "RIGHT"),
            ("ALIGN",         (0,0), (2,-1),  "LEFT"),
            ("GRID",          (0,0), (-1,-1), 0.4, colors.HexColor("#334155")),
            ("TOPPADDING",    (0,0), (-1,-1), 7),
            ("BOTTOMPADDING", (0,0), (-1,-1), 7),
            ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ]))
        story.append(tt)
    else:
        story.append(Paragraph("No transactions found for this month.", normal_s))

    story.append(Spacer(1, 0.6*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        f"SpendWise AI  •  {current_user.name}  •  {now}", footer_s))

    # Dark background drawn BEFORE content on every page
    def dark_bg(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#0f172a"))
        canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
        canvas.restoreState()

    buf = _io.BytesIO()
    doc2 = SimpleDocTemplate(buf, pagesize=A4,
                             rightMargin=2*cm, leftMargin=2*cm,
                             topMargin=2*cm, bottomMargin=2*cm)
    doc2.build(story, onFirstPage=dark_bg, onLaterPages=dark_bg)
    buf.seek(0)
    fname = f"SpendWise_Report_{month_name.replace(' ', '_')}.pdf"
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True, download_name=fname)

# ─────────────────────────────────────────────
# Admin – Login
# ─────────────────────────────────────────────
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if session.get('admin_id'):
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        pw    = request.form.get('password','')
        admin = Admin.query.filter_by(email=email).first()
        if admin and admin.check_password(pw):
            session['admin_id']   = admin.id
            session['admin_name'] = admin.name
            return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials.', 'error')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_name', None)
    return redirect(url_for('admin_login'))

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_id'):
            flash('Admin access required.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# ─────────────────────────────────────────────
# Admin – Dashboard
# ─────────────────────────────────────────────
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_users  = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_txns   = Expense.query.count()
    all_exps     = Expense.query.all()
    avg_spending = sum(e.amount for e in all_exps) / total_users if total_users else 0
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_exps  = Expense.query.order_by(Expense.expense_date.desc()).limit(10).all()
    return render_template('admin_dashboard.html',
        total_users=total_users, active_users=active_users,
        total_txns=total_txns, avg_spending=avg_spending,
        recent_users=recent_users, recent_exps=recent_exps,
        admin_name=session.get('admin_name'))

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users,
                           admin_name=session.get('admin_name'))

@app.route('/admin/users/<int:uid>/toggle', methods=['POST'])
@admin_required
def admin_toggle_user(uid):
    user = User.query.get_or_404(uid)
    user.is_active = not user.is_active
    action = 'activated' if user.is_active else 'suspended'
    db.session.commit()
    log = AdminLog(admin_id=session['admin_id'],
                   action=f'User {action}: {user.email}',
                   target_user_id=uid)
    db.session.add(log)
    db.session.commit()
    flash(f'User account has been {action}.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:uid>/delete', methods=['POST'])
@admin_required
def admin_delete_user(uid):
    user = User.query.get_or_404(uid)
    email = user.email
    db.session.delete(user)
    db.session.commit()
    log = AdminLog(admin_id=session['admin_id'],
                   action=f'User deleted: {email}')
    db.session.add(log)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect(url_for('admin_users'))

# ─────────────────────────────────────────────
# Init DB + create default admin
# ─────────────────────────────────────────────
def init_db():
    with app.app_context():
        db.create_all()
        if not Admin.query.first():
            admin = Admin(name='Admin', email='admin@spendwise.ai')
            admin.set_password('Admin@1234')
            db.session.add(admin)
            db.session.commit()
            print('Default admin created: admin@spendwise.ai / Admin@1234')

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)