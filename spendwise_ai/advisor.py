"""
SpendWise AI – Financial Advisor Engine
Rule-based analytics that produces personalised spending insights.
"""
from collections import defaultdict
from datetime import date, timedelta
import calendar


def generate_advice(expenses, budget_amount=None):
    """
    expenses      : list of Expense ORM objects for the current user
    budget_amount : float or None
    returns       : dict with keys: insights, tips, warnings, score
    """
    insights = []
    tips     = []
    warnings = []

    if not expenses:
        return {
            "insights": ["No expense data found. Start adding expenses to get personalised advice."],
            "tips": ["Set a monthly budget to track your spending against a goal."],
            "warnings": [],
            "score": 100
        }

    today = date.today()
    month_start = today.replace(day=1)

    # ── Category totals ────────────────────────────────────────────────────
    cat_totals = defaultdict(float)
    this_month_total = 0.0
    last_month_total = 0.0
    last_month_start = (month_start - timedelta(days=1)).replace(day=1)
    last_month_end   = month_start - timedelta(days=1)

    for e in expenses:
        cat_totals[e.category] += e.amount
        if month_start <= e.expense_date <= today:
            this_month_total += e.amount
        if last_month_start <= e.expense_date <= last_month_end:
            last_month_total += e.amount

    grand_total = sum(cat_totals.values())
    sorted_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)

    # ── Top category insight ───────────────────────────────────────────────
    if sorted_cats:
        top_cat, top_amt = sorted_cats[0]
        pct = (top_amt / grand_total * 100) if grand_total else 0
        insights.append(
            f"Your highest spending category is <strong>{top_cat}</strong>, "
            f"accounting for {pct:.0f}% of total expenses (₹{top_amt:,.0f})."
        )

    # ── Month-over-month trend ─────────────────────────────────────────────
    if last_month_total > 0 and this_month_total > 0:
        change = ((this_month_total - last_month_total) / last_month_total) * 100
        if change > 10:
            warnings.append(
                f"⚠️ Your spending has <strong>increased by {change:.0f}%</strong> compared to last month. "
                f"This month: ₹{this_month_total:,.0f} vs last month: ₹{last_month_total:,.0f}."
            )
        elif change < -10:
            insights.append(
                f"✅ Great job! Your spending has <strong>decreased by {abs(change):.0f}%</strong> compared to last month."
            )
        else:
            insights.append(
                f"Your spending this month (₹{this_month_total:,.0f}) is similar to last month (₹{last_month_total:,.0f})."
            )

    # ── Budget analysis ────────────────────────────────────────────────────
    score = 100
    if budget_amount and budget_amount > 0:
        usage_pct = (this_month_total / budget_amount) * 100
        remaining = budget_amount - this_month_total

        # Budget prediction
        day_of_month = today.day
        days_in_month = calendar.monthrange(today.year, today.month)[1]
        if day_of_month > 0:
            daily_rate = this_month_total / day_of_month
            predicted  = daily_rate * days_in_month

        if usage_pct >= 100:
            warnings.append(
                f"🚨 You have <strong>exceeded your budget</strong> by ₹{abs(remaining):,.0f}! "
                "Avoid non-essential purchases for the rest of the month."
            )
            score = max(0, score - 40)
        elif usage_pct >= 80:
            warnings.append(
                f"⚠️ You have used <strong>{usage_pct:.0f}% of your monthly budget</strong>. "
                f"Only ₹{remaining:,.0f} remaining. Spend carefully."
            )
            score = max(0, score - 20)
        else:
            insights.append(
                f"You have used {usage_pct:.0f}% of your budget so far. "
                f"₹{remaining:,.0f} remains for the rest of the month."
            )

        if day_of_month > 0 and day_of_month < days_in_month:
            if predicted > budget_amount:
                overshoot = predicted - budget_amount
                warnings.append(
                    f"📈 At your current daily spending rate, you are projected to <strong>exceed your budget "
                    f"by ₹{overshoot:,.0f}</strong> by month-end."
                )
                score = max(0, score - 15)

    # ── Category-specific tips ─────────────────────────────────────────────
    CATEGORY_TIPS = {
        "Food":          "Consider meal-prepping at home instead of ordering out. You could save up to 40% on food expenses.",
        "Shopping":      "Try the 24-hour rule – wait a day before making non-essential purchases to avoid impulse buying.",
        "Entertainment": "Look for free or low-cost entertainment options such as public events, libraries, or streaming services.",
        "Travel":        "Book travel tickets in advance and use price comparison sites to reduce travel costs significantly.",
        "Bills":         "Review your recurring subscriptions and cancel services you no longer use actively.",
        "Healthcare":    "Consider preventive healthcare check-ups which can save large medical expenses in the long run.",
    }

    for cat, amt in sorted_cats[:3]:
        if cat in CATEGORY_TIPS:
            tips.append(f"<strong>{cat}:</strong> {CATEGORY_TIPS[cat]}")

    # ── General saving tip ─────────────────────────────────────────────────
    if grand_total > 0:
        savings_target = grand_total * 0.2
        tips.append(
            f"💡 Financial experts recommend saving at least 20% of your income. "
            f"Try to set aside <strong>₹{savings_target:,.0f}</strong> each month as a saving target."
        )

    # ── Health score ───────────────────────────────────────────────────────
    if len(warnings) >= 3:
        score = max(0, score - 20)
    elif len(warnings) == 0 and len(insights) >= 2:
        score = min(100, score + 5)

    return {
        "insights": insights,
        "tips":     tips,
        "warnings": warnings,
        "score":    score,
        "this_month_total": this_month_total,
        "top_category":     sorted_cats[0][0] if sorted_cats else "N/A",
    }
