from flask_mail import Message

def send_welcome_email(mail, name, email):
    msg = Message(
        subject="Welcome to SpendWise AI!",
        recipients=[email],
        html=f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#0f172a;color:#e2e8f0;padding:32px;border-radius:12px;">
          <h1 style="color:#6ee7b7;">Welcome to SpendWise AI, {name}! 🎉</h1>
          <p>Your account has been created successfully. Start tracking your expenses and take control of your finances today.</p>
          <a href="#" style="background:#10b981;color:#fff;padding:12px 24px;border-radius:8px;text-decoration:none;display:inline-block;margin-top:16px;">Go to Dashboard</a>
          <p style="margin-top:24px;color:#94a3b8;font-size:12px;">SpendWise AI – Smart Personal Finance Management</p>
        </div>"""
    )
    mail.send(msg)


def send_budget_alert(mail, name, email, spent, budget, pct):
    msg = Message(
        subject="⚠️ SpendWise AI – Budget Alert",
        recipients=[email],
        html=f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#0f172a;color:#e2e8f0;padding:32px;border-radius:12px;">
          <h2 style="color:#f59e0b;">Budget Alert for {name}</h2>
          <p>You have used <strong style="color:#f59e0b;">{pct:.0f}%</strong> of your monthly budget.</p>
          <table style="width:100%;margin:16px 0;">
            <tr><td>Budget Set:</td><td style="text-align:right;color:#6ee7b7;">₹{budget:,.2f}</td></tr>
            <tr><td>Amount Spent:</td><td style="text-align:right;color:#f87171;">₹{spent:,.2f}</td></tr>
            <tr><td>Remaining:</td><td style="text-align:right;color:#6ee7b7;">₹{budget-spent:,.2f}</td></tr>
          </table>
          <p style="color:#94a3b8;">Consider reviewing your recent expenses to stay within budget.</p>
        </div>"""
    )
    mail.send(msg)


def send_monthly_summary(mail, name, email, month, total, top_cat):
    msg = Message(
        subject=f"📊 SpendWise AI – Monthly Summary for {month}",
        recipients=[email],
        html=f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#0f172a;color:#e2e8f0;padding:32px;border-radius:12px;">
          <h2 style="color:#6ee7b7;">Monthly Summary – {month}</h2>
          <p>Hi {name}, here's your spending summary for {month}:</p>
          <p>Total Spent: <strong style="color:#f59e0b;">₹{total:,.2f}</strong></p>
          <p>Top Category: <strong style="color:#818cf8;">{top_cat}</strong></p>
          <p style="color:#94a3b8;">Login to SpendWise AI to view your full analytics.</p>
        </div>"""
    )
    mail.send(msg)


def send_password_reset(mail, email, reset_url):
    msg = Message(
        subject="SpendWise AI – Password Reset",
        recipients=[email],
        html=f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#0f172a;color:#e2e8f0;padding:32px;border-radius:12px;">
          <h2 style="color:#6ee7b7;">Reset Your Password</h2>
          <p>Click the button below to reset your SpendWise AI password. This link is valid for 30 minutes.</p>
          <a href="{reset_url}" style="background:#10b981;color:#fff;padding:12px 24px;border-radius:8px;text-decoration:none;display:inline-block;margin-top:16px;">Reset Password</a>
          <p style="margin-top:24px;color:#94a3b8;font-size:12px;">If you did not request this, please ignore this email.</p>
        </div>"""
    )
    mail.send(msg)
