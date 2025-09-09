# ----------- PART 1: Imports, Config, Motivational Messages, Utility ----------

import os
import sys
import random
import discord
from discord.ext import commands, tasks
from discord import app_commands, Interaction, Embed, Member
import aiosqlite
from dotenv import load_dotenv
from datetime import datetime, timedelta, time as dt_time
import pytz

# ======= CONFIGURATION (Set your own IDs below) =======
load_dotenv()
TOKEN = os.getenv('DISCORD_BOT_TOKEN')
OWNER_ID = 209371418704478209  # ← Your Discord user ID
REPORT_CHANNEL_ID = 1414568242382635075 # ← Daily report destination
DASHBOARD_CHANNEL_ID = 1414705285133766888 # ← Where the live dashboard embed will appear

ADMIN_ROLE_NAME = "AttendanceAdmin"
EMPLOYEE_ROLE_NAME = "AttendanceEmployee"
TIMEZONE_STR = "Europe/London"
SHIFT_START = dt_time(12, 0)
SHIFT_END = dt_time(22, 0)
DEFAULT_MAX_WORK = 10.0
DEFAULT_MAX_BREAK = 1.0
DB_FILE = "work_log.db"

tz = pytz.timezone(TIMEZONE_STR)
utc = pytz.utc

DASHBOARD_MESSAGE_ID = None  # Will be set at runtime

# ======= FRIENDLY MOTIVATIONAL MESSAGES =======

CLOCKIN_MSGS = [
    "🌞 Good morning, {mention}! You're clocked in at {time}. Let's make today great!",
    "👋 Welcome, {mention}! You started your shift at {time}. Wishing you a productive day ahead!",
    "🚀 All set, {mention}! You’ve clocked in at {time}. Ready to achieve big things?",
    "👍 Hello {mention}, you checked in at {time}. Let’s give it your best today!",
    "🙌 Good to see you, {mention}! You're on the clock at {time}. Go get ‘em!",
    "🎉 Happy to have you, {mention}! Your workday began at {time}. Shine bright!",
    "💡 {mention}, your adventure today begins at {time}. Make it amazing!",
    "✨ {mention}, you’re officially clocked in at {time}. Success is ahead!",
    "🏁 Shift started! {mention}, you clocked in at {time}. Stay focused!",
    "⚡ {mention}, ready for a strong start! You're clocked in at {time}.",
    "🎯 {mention}, you’ve just started your engine at {time}. Power through!",
    "🏅 Welcome to your day, {mention}! Your shift began at {time}.",
    "🥇 {mention}, your potential is limitless. You're on the clock at {time}!",
    "🌟 New day, new goals, {mention}! You signed in at {time}. All the best!",
    "🌻 {mention}, let's make a difference! Your day starts now at {time}.",
]

CLOCKOUT_MSGS = [
    "👏 Well done, {mention}! You’ve clocked out at {time}. Enjoy your rest!",
    "✅ Shift complete for {mention} at {time}. Great job today!",
    "🌙 {mention}, you are clocked out at {time}. Time to unwind!",
    "🎯 Day done! {mention} clocked out at {time}. See you next shift!",
    "🙌 Fantastic work, {mention}! You're off duty at {time}. Recharge well!",
    "🛌 All wrapped up, {mention}! You've finished your shift at {time}. Sleep tight!",
    "⏱️ Time's up! {mention}, you’ve clocked out at {time}. Take care!",
    "🧘 {mention}, you've left work at {time}. Time for some self-care!",
    "🏆 Another day conquered, {mention}! You clocked out at {time}.",
    "🥂 Here’s to a productive day, {mention}! Logged off at {time}.",
    "🍀 Good work, {mention}! Finished at {time}. Rest, refresh, repeat!",
    "🎬 That's a wrap, {mention}! You closed your day at {time}.",
    "🌈 {mention}, wishing you a wonderful post-shift at {time}!",
    "❤️ Take pride in today, {mention}! Off duty as of {time}.",
    "⭐ Superb effort, {mention}! Clocked out at {time}. Till next time!",
]

BREAKSTART_MSGS = [
    "☕ Break time, {mention}! Take a moment to relax. ({reason})",
    "🍔 Enjoy your break, {mention}! ({reason}) Treat yourself!",
    "🧘 {mention}, it's break time! Rest up. ({reason})",
    "😌 {mention}, you're on break. Make the most of it! ({reason})",
    "🥤 Take a breather, {mention}! Reason: ({reason})",
    "🌺 Dive into your break, {mention}. ({reason}) You deserve it!",
    "🍵 Unwind for a bit, {mention}. ({reason})",
    "🌿 Refresh yourself, {mention}. Break initiated: ({reason})",
    "🎵 Some downtime for you, {mention}! Enjoy: ({reason})",
    "🌞 Take some time for yourself, {mention}. ({reason}) Use it well!",
    "📚 Use your break to recharge, {mention}! ({reason})",
    "🍫 Sweet break time, {mention}! Reason: ({reason})",
    "💤 Power down for a bit, {mention}. ({reason})",
    "🍕 Grab a snack and rest, {mention}. ({reason})",
    "🕒 The perfect pause, {mention}! Break reason: ({reason})",
]

BREAKEND_MSGS = [
    "💼 Break’s over, {mention}! Hope you feel refreshed and ready.",
    "🙌 Welcome back, {mention}! Break ended at {time}. Let’s keep going.",
    "🕒 {mention}, your break has ended. Hope you’re recharged!",
    "⏰ All done! {mention}, you’re back from break at {time}.",
    "🏃‍♂️ Let’s hit the ground running, {mention}! Back from break.",
    "🚀 Break finished, {mention}! Ready for the second half?",
    "🌠 Re-energized and reactivated! Welcome back, {mention}.",
    "🔥 Let’s keep up the momentum, {mention}! Break is complete.",
    "🎯 Focus mode: ON for {mention} after their break!",
    "👍 Hope your break was pleasant, {mention}. Let’s tackle the rest of the day!",
    "🎵 Time to shine again, {mention}! Great to have you back.",
    "🔋 Battery refilled? Welcome back, {mention}!",
    "🏆 You’re back in action, {mention}! Let’s finish strong.",
    "🚴‍♂️ Break’s done. You got this, {mention}!",
    "💪 Welcome back, {mention}! Ready to rock the rest of the shift.",
]

LEAVE_REQUESTED_MSGS = [
    "✅ Your leave request for **{date}** (Reason: _{reason}_) has been received and is pending approval. We'll notify you once a decision is made.",
    "📬 Leave request submitted for **{date}** — _{reason}_. Our team will get back to you after review.",
    "📝 We got your leave request for **{date}** (_{reason}_). You'll be updated as soon as it's decided.",
    "🔔 Leave application for **{date}** submitted! (_{reason}_) Await admin approval.",
    "⏳ Your leave for **{date}** (_{reason}_) is now under review. We'll keep you posted!",
    "📅 Leave requested for **{date}** with reason: _{reason}_. Thanks for planning ahead!",
    "🥳 Your leave application for **{date}** (_{reason}_) has been filed. Admins will review it shortly.",
    "📣 We have received your time-off request for **{date}** (_{reason}_). Status: Pending approval.",
    "💌 Your leave request on **{date}** has been sent to management. You will be contacted soon.",
    "🍀 Leave request for **{date}** (_{reason}_) received! We'll take care of the rest.",
    "🗓️ Your leave for **{date}** is logged and in queue for approval.",
    "⏰ Time off request for **{date}** is now pending admin sign-off. Hang tight!",
    "🎉 Thanks for letting us know, {mention}. Your leave for **{date}** will be reviewed.",
    "🖊️ You have successfully applied for leave on **{date}** (_{reason}_). Awaiting review.",
    "🔄 Request submitted: **{date}** for {mention}! We'll inform you as soon as a decision's made.",
]

LEAVE_APPROVED_MSGS = [
    "🎉 Congratulations, your leave for **{date}** was approved! Enjoy your time off!",
    "✅ Your leave on **{date}** has been approved. Rest well!",
    "👍 Time off granted for **{date}**. Don’t forget to relax!",
    "🌟 Your leave for **{date}** is approved. Make the most of your break!",
    "🍃 You have the green light! Leave for **{date}** is confirmed.",
    "🎈 All set! Enjoy your leave day on **{date}**.",
    "👋 {mention}, enjoy your approved leave on **{date}**!",
    "💌 {mention}, you are officially off on **{date}** — have fun!",
    "📆 Your leave for **{date}** is on record. Enjoy your day off!",
    "🌈 Approved by admin: leave for **{date}**.",
    "📜 Management has approved your leave for **{date}**. Cheers!",
    "🛫 You’re set for time off on **{date}** — it’s approved!",
    "🏖 Rest, recover, and come back strong! Your leave for **{date}** is granted.",
    "🥳 Enjoy your upcoming break: leave for **{date}** approved.",
    "😄 Great news! Your leave request for **{date}** was a success.",
]

LEAVE_REJECTED_MSGS = [
    "❌ Unfortunately, your leave request for **{date}** was declined. Please reach out if you need clarification.",
    "⚠️ Your time-off request for **{date}** was not approved. Contact your admin for details.",
    "😕 Leave for **{date}** was rejected. For questions, please follow up with management.",
    "📢 Your leave application for **{date}** was not accepted. Let us know if you need assistance.",
    "🚫 Request denied: leave on **{date}**. Please check with your supervisor if needed.",
    "🙁 Sorry, {mention}, your leave for **{date}** was not granted.",
    "🛑 Admin has rejected your leave for **{date}**. Ask for feedback if required.",
    "📭 No luck this time — leave for **{date}** isn't approved.",
    "📝 Leave for **{date}** was reviewed but not accepted. See your manager for help.",
    "😢 Approved rest not possible on **{date}**. Try coordinating with your team.",
    "📅 Denied: time-off on **{date}**. Let’s plan again!",
    "🚷 Unfortunately, the leave request for **{date}** didn’t go through.",
    "❗ Your request for leave on **{date}** has been turned down.",
    "😔 Not this time, {mention}. Leave for **{date}** is not permitted.",
    "💬 Contact your admin for more information about your leave on **{date}**.",
]

ADMIN_LEAVE_NOTIFY_MSGS = [
    "📬 **New Leave Request**\nEmployee: {mention} ({username})\nDate: **{date}**\nReason: _{reason}_\n\nApprove with `/approveleave {username} {date}` or reject with `/rejectleave {username} {date}`.",
    "🔔 **Leave needed:** {mention} ({username}) has requested time off on **{date}**.\nReason: _{reason}_\nUse the admin commands to respond.",
    "📝 Action Required: {mention} ({username}) submitted a leave request for **{date}** (_{reason}_).",
    "🚨 Attention Admins: New leave request from {mention} for **{date}**.\nReason: _{reason}_",
    "📢 Leave request received: {mention} on **{date}**. Review: _{reason}_",
    "🔎 {mention} is requesting leave on **{date}** for: _{reason}_",
    "⏳ {mention} ({username}) is awaiting your review for leave date **{date}**.",
    "🔖 Leave application for **{date}** by {mention} ({username}): _{reason}_",
    "⭐ {mention} ({username}) needs leave on **{date}**. Reason: _{reason}_",
    "💬 Staff leave request: **{date}** — {mention}, reason: _{reason}_",
    "💼 Please review {mention}'s leave for **{date}**: _{reason}_",
    "🧾 Leave for admin approval: {mention}, date: **{date}**, reason: _{reason}_",
    "🗂️ Leave pending: {mention} requests **{date}**. Reason: _{reason}_",
    "👤 Employee {mention} is asking for leave on **{date}**.\nPlease check the reason: _{reason}_",
    "🆕 New pending leave: **{date}** for {mention}. More details above.",
]

# ======= Utility Functions (for later code) =======
def format_time(dt):
    return dt.strftime("%H:%M")

def now_local():
    return datetime.now(tz)
# ----------- PART 2: Database and Role Management Functions ----------

# ========= ASYNC DATABASE HELPERS =========
async def run_db(cmd, params=(), fetchone=False, fetchall=False, commit=False):
    async with aiosqlite.connect(DB_FILE) as db:
        cursor = await db.execute(cmd, params)
        output = None
        if fetchone:
            output = await cursor.fetchone()
        elif fetchall:
            output = await cursor.fetchall()
        if commit:
            await db.commit()
        await cursor.close()
        return output

async def db_init():
    await run_db('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, role TEXT);', commit=True)
    await run_db(f'''CREATE TABLE IF NOT EXISTS work_limits (
        user_id INTEGER PRIMARY KEY,
        max_work REAL DEFAULT {DEFAULT_MAX_WORK},
        max_break REAL DEFAULT {DEFAULT_MAX_BREAK});''', commit=True)
    await run_db('''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT,
        ts TEXT,
        reason TEXT);''', commit=True)
    await run_db('''CREATE TABLE IF NOT EXISTS holidays (
        date TEXT PRIMARY KEY,
        reason TEXT
    );''', commit=True)
    await run_db('''CREATE TABLE IF NOT EXISTS leaves (
        user_id INTEGER,
        date TEXT,
        reason TEXT,
        status TEXT,
        created_at TEXT,
        action_by INTEGER,
        action_at TEXT
    );''', commit=True)
    await run_db('''CREATE TABLE IF NOT EXISTS shiftwindow (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        start TEXT,
        end TEXT
    );''', commit=True)
    # Insert shiftwindow row if missing
    if not await run_db('SELECT 1 FROM shiftwindow WHERE id=1', fetchone=True):
        await run_db('INSERT INTO shiftwindow (id, start, end) VALUES (1, ?, ?)',
                    (SHIFT_START.strftime("%H:%M"), SHIFT_END.strftime("%H:%M")), commit=True)

# ========= ROLE MANAGEMENT HELPERS =========
async def add_role(guild, member, role_name):
    role = discord.utils.get(guild.roles, name=role_name)
    if not role:
        role = await guild.create_role(name=role_name)
    await member.add_roles(role)

async def set_user_role(user_id, role_name):
    if role_name.lower() not in ("admin", "employee"):
        return
    await run_db('INSERT OR REPLACE INTO users (user_id, role) VALUES (?, ?)', (user_id, role_name.lower()), commit=True)

async def get_user_role(user_id):
    row = await run_db('SELECT role FROM users WHERE user_id=?', (user_id,), fetchone=True)
    return row[0] if row else None

async def is_admin(user_id):
    role = await get_user_role(user_id)
    return role == "admin" or str(user_id) == str(OWNER_ID)

def admin_only():
    async def predicate(inter: Interaction):
        return await is_admin(inter.user.id)
    return app_commands.check(predicate)
# ----------- PART 3: Discord Bot Setup and Slash Commands ----------

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ========= SLASH COMMANDS =========

@tree.command(description="Clock in for your shift.")
async def clockin(inter: Interaction):
    await run_db('INSERT INTO events (user_id, action, ts, reason) VALUES (?, ?, ?, ?)',
                (inter.user.id, "clockin", datetime.now(utc).isoformat(), None), commit=True)
    msg = random.choice(CLOCKIN_MSGS).format(
        mention=inter.user.mention,
        time=format_time(now_local()))
    await inter.response.send_message(msg, ephemeral=True)

@tree.command(description="Clock out from your shift.")
async def clockout(inter: Interaction):
    await run_db('INSERT INTO events (user_id, action, ts, reason) VALUES (?, ?, ?, ?)',
                (inter.user.id, "clockout", datetime.now(utc).isoformat(), None), commit=True)
    msg = random.choice(CLOCKOUT_MSGS).format(
        mention=inter.user.mention,
        time=format_time(now_local()))
    await inter.response.send_message(msg, ephemeral=True)

@tree.command(description="Start a break (REASON required).")
@app_commands.describe(reason="Why are you taking this break?")
async def breakstart(inter: Interaction, reason: str):
    await run_db('INSERT INTO events (user_id, action, ts, reason) VALUES (?, ?, ?, ?)',
                (inter.user.id, "breakstart", datetime.now(utc).isoformat(), reason), commit=True)
    msg = random.choice(BREAKSTART_MSGS).format(
        mention=inter.user.mention, reason=reason)
    await inter.response.send_message(msg, ephemeral=True)

@tree.command(description="End your break.")
async def breakend(inter: Interaction):
    await run_db('INSERT INTO events (user_id, action, ts, reason) VALUES (?, ?, ?, ?)',
                (inter.user.id, "breakend", datetime.now(utc).isoformat(), None), commit=True)
    msg = random.choice(BREAKEND_MSGS).format(
        mention=inter.user.mention, time=format_time(now_local()))
    await inter.response.send_message(msg, ephemeral=True)

@tree.command(description="Show your live work/break/leave stats for today so far.")
async def stats(inter: Interaction):
    await inter.response.defer()
    stats_out = await get_day_stats_for_user(inter.user.id)
    await inter.followup.send(
        f"📈 Here are your attendance stats for today, {inter.user.mention}. Keep up the great work! 👏",
        embed=stats_out, ephemeral=True
    )

# Admin/Role commands
@tree.command(description="(Admin) Set this user as ADMIN.")
@admin_only()
@app_commands.describe(member="Which employee to promote to admin status?")
async def setadmin(inter: Interaction, member: Member):
    await set_user_role(member.id, "admin")
    await add_role(inter.guild, member, ADMIN_ROLE_NAME)
    await inter.response.send_message(
        f"{member.mention} is now a bot admin.", ephemeral=True)

@tree.command(description="(Admin) Set this user as EMPLOYEE.")
@admin_only()
@app_commands.describe(member="Which user to set as employee?")
async def setemployee(inter: Interaction, member: Member):
    await set_user_role(member.id, "employee")
    await add_role(inter.guild, member, EMPLOYEE_ROLE_NAME)
    await inter.response.send_message(
        f"{member.mention} is now a bot employee.", ephemeral=True)

@tree.command(description="(Admin) Set max daily work hours for an employee.")
@admin_only()
@app_commands.describe(member="User", hours="Max hours per day")
async def setworkhours(inter: Interaction, member: Member, hours: float):
    await run_db('INSERT OR REPLACE INTO work_limits (user_id, max_work, max_break) VALUES (?, ?, COALESCE((SELECT max_break FROM work_limits WHERE user_id=?), ?))',
        (member.id, hours, member.id, DEFAULT_MAX_BREAK), commit=True)
    await inter.response.send_message(
        f"Set work hours for {member.mention} to {hours:.2f}.", ephemeral=True)

@tree.command(description="(Admin) Set max daily break hours for an employee.")
@admin_only()
@app_commands.describe(member="User", hours="Max break hours per day")
async def setbreakhours(inter: Interaction, member: Member, hours: float):
    await run_db('INSERT OR REPLACE INTO work_limits (user_id, max_work, max_break) VALUES (?, COALESCE((SELECT max_work FROM work_limits WHERE user_id=?), ?), ?)',
        (member.id, member.id, DEFAULT_MAX_WORK, hours), commit=True)
    await inter.response.send_message(
        f"Set break hours for {member.mention} to {hours:.2f}.", ephemeral=True)

@tree.command(description="(Admin) Set shift window in HH:MM 24-hour format. Example: 12:00 22:00 for 12pm-10pm")
@admin_only()
async def setshift(inter: Interaction, start: str, end: str):
    try:
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
    except ValueError:
        await inter.response.send_message("Invalid time format. Use HH:MM 24-hour time.", ephemeral=True)
        return
    await run_db('UPDATE shiftwindow SET start=?, end=? WHERE id=1', (start, end), commit=True)
    await inter.response.send_message(
        f"Shift window set to {start} - {end} ({TIMEZONE_STR}).", ephemeral=True)

# Holiday and leave management
@tree.command(description="(Admin) Add a public holiday to the calendar.")
@admin_only()
async def addholiday(inter: Interaction, date: str, reason: str):
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        await inter.response.send_message("Invalid date format. Use YYYY-MM-DD.", ephemeral=True)
        return
    await run_db('INSERT OR REPLACE INTO holidays (date, reason) VALUES (?, ?)', (date, reason), commit=True)
    await inter.response.send_message(
        f"📅 Holiday has been scheduled for **{date}**: _{reason}_\n"
        "This day will be marked as a holiday for all employees.",
        ephemeral=True
    )

@tree.command(description="Request a leave (approval required).")
@app_commands.describe(date="YYYY-MM-DD", reason="Reason for leave")
async def holiday(inter: Interaction, date: str, reason: str):
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        await inter.response.send_message("⚠️ Oops! That doesn’t seem to be a valid date. Please use YYYY-MM-DD format.", ephemeral=True)
        return
    await run_db('''
        INSERT INTO leaves (user_id, date, reason, status, created_at, action_by, action_at)
        VALUES (?, ?, ?, ?, ?, NULL, NULL)
    ''', (inter.user.id, date, reason, "pending", datetime.now(utc).isoformat()), commit=True)
    # Notify all admins via DM
    for guild in bot.guilds:
        for m in guild.members:
            if await is_admin(m.id) and not m.bot:
                try:
                    admin_msg = random.choice(ADMIN_LEAVE_NOTIFY_MSGS).format(
                        mention=inter.user.mention,
                        username=inter.user.display_name,
                        date=date, reason=reason)
                    await m.send(admin_msg)
                except:
                    pass
    msg = random.choice(LEAVE_REQUESTED_MSGS).format(
        mention=inter.user.mention, date=date, reason=reason)
    await inter.response.send_message(msg, ephemeral=True)

@tree.command(description="(Admin) Approve an employee leave request.")
@admin_only()
async def approveleave(inter: Interaction, member: Member, date: str):
    await run_db('UPDATE leaves SET status=?, action_by=?, action_at=? WHERE user_id=? AND date=? AND status="pending"',
                ("approved", inter.user.id, datetime.now(utc).isoformat(), member.id, date), commit=True)
    msguser = random.choice(LEAVE_APPROVED_MSGS).format(
        mention=member.mention, date=date)
    try:
        await member.send(msguser)
    except:
        pass
    await inter.response.send_message(
        f"Leave request for {member.display_name} ({member.mention}) on **{date}** has been approved.",
        ephemeral=True
    )

@tree.command(description="(Admin) Reject an employee leave request.")
@admin_only()
async def rejectleave(inter: Interaction, member: Member, date: str):
    await run_db('UPDATE leaves SET status=?, action_by=?, action_at=? WHERE user_id=? AND date=? AND status="pending"',
                ("rejected", inter.user.id, datetime.now(utc).isoformat(), member.id, date), commit=True)
    msguser = random.choice(LEAVE_REJECTED_MSGS).format(
        mention=member.mention, date=date)
    try:
        await member.send(msguser)
    except:
        pass
    await inter.response.send_message(
        f"Leave request for {member.display_name} ({member.mention}) on **{date}** has been rejected.",
        ephemeral=True
    )
# ----------- PART 4: Dashboard, Stats, Background Tasks, Startup ----------

# ======= Stats Helper =======
async def get_day_stats_for_user(user_id, for_date=None):
    # for_date: datetime.date or None (defaults to "today" in timezone)
    if for_date is None:
        now = now_local()
        for_date = now.date()
    start_local = tz.localize(datetime.combine(for_date, SHIFT_START))
    end_local   = tz.localize(datetime.combine(for_date, SHIFT_END))
    start_utc = start_local.astimezone(utc)
    end_utc   = end_local.astimezone(utc)
    rows = await run_db(
        "SELECT action, ts, reason FROM events WHERE user_id=? AND ts BETWEEN ? AND ? ORDER BY ts ASC",
        (user_id, start_utc.isoformat(), end_utc.isoformat()), fetchall=True)
    work_sec, break_sec = 0, 0
    br_reasons = []
    clockedin = False
    sess_in = None
    br_in = None
    for action, iso, reason in rows:
        ts = datetime.fromisoformat(iso).astimezone(tz)
        if action == "clockin":
            sess_in = ts
            clockedin = True
        elif action == "clockout" and sess_in:
            work_sec += int((ts-sess_in).total_seconds())
            sess_in = None
            clockedin = False
        elif action == "breakstart":
            br_in = ts
            if reason:
                br_reasons.append(reason)
        elif action == "breakend" and br_in:
            break_sec += int((ts-br_in).total_seconds())
            br_in = None
    if sess_in:
        work_sec += int((now_local()-sess_in).total_seconds())
    if br_in:
        break_sec += int((now_local()-br_in).total_seconds())

    lvrow = await run_db('SELECT status, reason FROM leaves WHERE user_id=? AND date=?',
                        (user_id, for_date.isoformat()), fetchone=True)
    hol = await run_db('SELECT reason FROM holidays WHERE date=?',
                        (for_date.isoformat(),), fetchone=True)
    row = await run_db("SELECT max_work, max_break FROM work_limits WHERE user_id=?", (user_id,), fetchone=True)
    if row:
        max_work, max_break = float(row[0]), float(row[1])
    else:
        max_work, max_break = DEFAULT_MAX_WORK, DEFAULT_MAX_BREAK
    embed = Embed(title=f"Stats for {for_date}", color=0x86b7e3)
    embed.add_field(name="Worked", value=f"{work_sec//3600:02}:{(work_sec%3600)//60:02} / {max_work:.2f} hrs", inline=False)
    embed.add_field(name="Breaks", value=f"{break_sec//3600:02}:{(break_sec%3600)//60:02} / {max_break:.2f} hrs", inline=False)
    if br_reasons:
        embed.add_field(name="Break reasons", value="\n".join(f"- {r}" for r in br_reasons), inline=False)
    if hol:
        embed.add_field(name="Holiday", value=str(hol[0]), inline=False)
    if lvrow:
        embed.add_field(name="Leave", value=f"{lvrow[0].capitalize()} ({lvrow[1]})", inline=False)
    if clockedin:
        embed.set_footer(text="You are currently CLOCKED IN.")
    return embed

# ======= Dashboard Embed: Only Currently Clocked-In Users =======
async def calc_dashboard_embed():
    now = now_local()
    today = now.date()
    emprows = await run_db("SELECT user_id FROM users WHERE role='employee'", fetchall=True)
    user_ids = [r[0] for r in emprows]
    embed = discord.Embed(
        title=f"📊 Currently Clocked-In — {today.strftime('%Y-%m-%d')}",
        color=discord.Color.green(),
        description=f"Active staff within shift hours ({SHIFT_START.strftime('%H:%M')}–{SHIFT_END.strftime('%H:%M')} {TIMEZONE_STR})"
    )

    clocked_in_found = False
    for uid in user_ids:
        # Check if user is currently clocked in (clockin after last clockout in today's shift window)
        start_local = tz.localize(datetime.combine(today, SHIFT_START))
        end_local = tz.localize(datetime.combine(today, SHIFT_END))
        start_utc = start_local.astimezone(utc)
        end_utc = end_local.astimezone(utc)
        events = await run_db(
            "SELECT action, ts FROM events WHERE user_id=? AND ts BETWEEN ? AND ? ORDER BY ts ASC",
            (uid, start_utc.isoformat(), end_utc.isoformat()),
            fetchall=True
        )
        clocked_in = False
        for action, ts in events:
            if action == "clockin":
                clocked_in = True
            elif action == "clockout":
                clocked_in = False
        if clocked_in:
            member = await bot.fetch_user(uid)
            stats = await get_day_stats_for_user(uid)
            worked = stats.fields[0].value
            breaks = stats.fields[1].value
            embed.add_field(
                name=member.display_name,
                value=f"**Hours:** {worked}\n**Breaks:** {breaks}",
                inline=False
            )
            clocked_in_found = True
    if not clocked_in_found:
        embed.description += "\n\nNo employees are currently clocked in."

    # Optionally show next holidays (leave as before)
    hols = await run_db("SELECT date, reason FROM holidays WHERE date>=? ORDER BY date ASC LIMIT 3",
                        (today.isoformat(),), fetchall=True)
    if hols:
        hol_line = "\n".join(f"• {d}: {reason}" for d, reason in hols)
        embed.add_field(name="Next Holidays", value=hol_line, inline=False)
    return embed

# ======= Live Dashboard Task =======
@tasks.loop(minutes=1)
async def live_dashboard():
    channel = bot.get_channel(DASHBOARD_CHANNEL_ID)
    if not channel:
        print("Dashboard channel not found!")
        return
    global DASHBOARD_MESSAGE_ID
    embed = await calc_dashboard_embed()
    # Try to edit the previous dashboard message if it exists
    if DASHBOARD_MESSAGE_ID:
        try:
            msg = await channel.fetch_message(DASHBOARD_MESSAGE_ID)
            await msg.edit(embed=embed)
            return
        except:
            DASHBOARD_MESSAGE_ID = None
    msg = await channel.send(embed=embed)
    DASHBOARD_MESSAGE_ID = msg.id

# ======= Daily Reports Task (optional) =======
@tasks.loop(time=dt_time(0, 0, tzinfo=tz))
async def daily_reports():
    channel = bot.get_channel(REPORT_CHANNEL_ID)
    today = now_local().date() - timedelta(days=1)
    emprows = await run_db("SELECT user_id FROM users WHERE role='employee'", fetchall=True)
    if not emprows:
        return
    for row in emprows:
        uid = row[0]
        member = await bot.fetch_user(uid)
        stats = await get_day_stats_for_user(uid, for_date=today)
        try:
            await channel.send(
                f"Hey {member.mention}, here is your daily report for {today}:",
                embed=stats
            )
        except Exception as e:
            print(f"Failed to send report for {uid}: {e}")
# ======= Hourly Purge Task for Dashboard Channel =======
async def purge_channel(channel):
    try:
        await channel.purge()
        print(f"Purged channel {channel.id} at {datetime.now()}")
    except Exception as e:
        print(f"Failed to purge channel {channel.id}: {e}")

@tasks.loop(hours=1)
async def purge_dashboard_channel():
    channel = bot.get_channel(DASHBOARD_CHANNEL_ID)
    if channel:
        await purge_channel(channel)


# ======= Bot Startup =======

@bot.event
async def on_ready():
    await db_init()
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands.")
    except Exception as e:
        print("Error syncing commands:", e)
    if not live_dashboard.is_running():
        live_dashboard.start()
    if not daily_reports.is_running():
        daily_reports.start()
    if not purge_dashboard_channel.is_running():
        purge_dashboard_channel.start()
    print(f"AttendanceBot ready! {bot.user} (ID {bot.user.id})")

if __name__ == '__main__':
    if not TOKEN:
        print("Set DISCORD_BOT_TOKEN in your .env!")
        sys.exit(1)
    bot.run(TOKEN)
