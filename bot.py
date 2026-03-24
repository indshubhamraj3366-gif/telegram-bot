import requests
import asyncio
import random
import string
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# ============================================
# CONFIGURATION
# ============================================
TOKEN = "8581053403:AAFF1bI50_EdoQDdvdgScrAwSR44HYoBi6I"
API_URL = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json"
FIREBASE_URL = "https://deviceid-d9c40-default-rtdb.firebaseio.com"

# Store user data
users = {}

# ============================================
# FIREBASE FUNCTIONS
# ============================================

def check_device_access(device_id):
    try:
        url = f"{FIREBASE_URL}/deviceAccess/{device_id}.json"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data and data.get('accessGranted') == True:
                expiry = data.get('expiry', 0)
                if expiry > int(datetime.now().timestamp() * 1000):
                    return True
        return False
    except:
        return False

def save_user_device(chat_id, device_id):
    try:
        url = f"{FIREBASE_URL}/telegram_users/{chat_id}.json"
        data = {"device_id": device_id, "chat_id": chat_id}
        requests.put(url, json=data, timeout=10)
        return True
    except:
        return False

def get_user_device(chat_id):
    try:
        url = f"{FIREBASE_URL}/telegram_users/{chat_id}.json"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get('device_id') if data else None
        return None
    except:
        return None

# ============================================
# EXACT HTML PREDICTION LOGIC (L1-L13)
# ============================================

def classify(n):
    return "BIG" if n >= 5 else "SMALL"

def L1(history):
    if not history or len(history) < 10:
        return "BIG"
    diff = history[0] - history[9]
    return "BIG" if diff >= 5 else "SMALL"

def L2(history):
    labels = [classify(n) for n in history[:5]]
    if len(labels) >= 3 and labels[0] == labels[1] == labels[2]:
        return "SMALL" if labels[0] == "BIG" else "BIG"
    return labels[0]

def L3(history):
    labels = [classify(n) for n in history[:5]]
    if len(labels) >= 3 and labels[0] == labels[1] == labels[2]:
        return labels[0]
    return "SMALL" if labels[0] == "BIG" else "BIG"

def L4(history):
    labels = [classify(n) for n in history[:20]]
    big = sum(1 for l in labels if l == "BIG")
    small = len(labels) - big
    cons_big, cons_small = 0, 0
    for lab in labels:
        if lab == "BIG":
            if cons_small == 0:
                cons_big += 1
            else:
                break
        else:
            if cons_big == 0:
                cons_small += 1
            else:
                break
    avg10 = sum(history[:10]) / min(len(history), 10) if history else 5
    big_votes, small_votes = 0, 0
    if big > small:
        big_votes += 1
    elif small > big:
        small_votes += 1
    if cons_big >= 2:
        big_votes += 1
    elif cons_small >= 2:
        small_votes += 1
    if avg10 >= 5:
        big_votes += 1
    else:
        small_votes += 1
    if big_votes > small_votes:
        return "BIG"
    if small_votes > big_votes:
        return "SMALL"
    return labels[0]

def L5(history):
    if len(history) < 8:
        return classify(history[0] if history else 5)
    labels = [classify(n) for n in history[:80]]
    big_count = sum(1 for l in labels if l == "BIG")
    small_count = len(labels) - big_count
    recent_side = labels[0]
    streak = 1
    for i in range(1, len(labels)):
        if labels[i] == labels[i-1]:
            streak += 1
        else:
            break
    if streak >= 4:
        return "SMALL" if recent_side == "BIG" else "BIG"
    if big_count > small_count + 3:
        return "SMALL"
    if small_count > big_count + 3:
        return "BIG"
    return recent_side

def L6(history):
    labels = [classify(n) for n in history[:10]]
    if len(labels) < 4:
        return "BIG"
    if labels[0] == labels[1] == labels[2]:
        return "SMALL" if labels[0] == "BIG" else "BIG"
    big = sum(1 for l in labels if l == "BIG")
    small = len(labels) - big
    if big > small + 2:
        return "SMALL"
    if small > big + 2:
        return "BIG"
    return labels[0]

def L7(history):
    return classify(history[0] if history else 0)

def L8(history):
    labels = [classify(n) for n in history[:10]]
    if len(labels) < 4:
        return "BIG"
    if labels[0] == labels[1] == labels[2]:
        return "SMALL" if labels[0] == "BIG" else "BIG"
    big = sum(1 for l in labels if l == "BIG")
    return "SMALL" if big > 5 else "BIG"

def L9(history):
    labels = [classify(n) for n in history[:20]]
    big_score, small_score = 0, 0
    if len(labels) >= 3 and labels[0] == labels[1] == labels[2]:
        if labels[0] == "BIG":
            small_score += 3
        else:
            big_score += 3
    big_c = sum(1 for l in labels if l == "BIG")
    small_c = len(labels) - big_c
    big_score += big_c * 0.4
    small_score += small_c * 0.4
    avg5 = sum(history[:5]) / min(5, len(history)) if history else 5
    if avg5 >= 6:
        big_score += 1.5
    elif avg5 <= 3:
        small_score += 1.5
    return "BIG" if big_score >= small_score else "SMALL"

def L10(history):
    labels = [classify(n) for n in history[:20]]
    big, small = 0, 0
    if len(labels) >= 3 and labels[0] == labels[1] == labels[2]:
        if labels[0] == "BIG":
            small += 4
        else:
            big += 4
    else:
        if labels[0] == "BIG":
            big += 1
        else:
            small += 1
    big_c = sum(1 for l in labels if l == "BIG")
    small_c = len(labels) - big_c
    big += big_c * 0.5
    small += small_c * 0.5
    avg5 = sum(history[:5]) / min(5, len(history)) if history else 5
    if avg5 >= 6:
        big += 2
    elif avg5 <= 3:
        small += 2
    if big > small + 5:
        return "SMALL"
    if small > big + 5:
        return "BIG"
    return "BIG" if big >= small else "SMALL"

def L11(history):
    labels = [classify(n) for n in history[:10]]
    if len(labels) >= 3 and labels[0] == labels[1] == labels[2]:
        return "SMALL" if labels[0] == "BIG" else "BIG"
    if len(labels) >= 2 and labels[0] == labels[1]:
        return "SMALL" if labels[0] == "BIG" else "BIG"
    last3_big = sum(1 for l in labels[:3] if l == "BIG")
    return "SMALL" if last3_big >= 2 else "BIG"

def L12(history):
    last3 = [classify(n) for n in history[:3]]
    big_count = sum(1 for l in last3 if l == "BIG")
    if big_count == 3:
        return "SMALL"
    if big_count == 0:
        return "BIG"
    if big_count >= 2:
        return "SMALL"
    return "BIG"

def L13(history):
    if len(history) < 10:
        return classify(history[0] if history else 5)
    size_seq = [classify(n) for n in history[:8]]
    score = 0
    weights = [1.8, 1.4, 1.0, 0.6, 0.3, 0.2, 0.1, 0.1]
    for i in range(min(len(size_seq), len(weights))):
        if size_seq[i] == "BIG":
            score += weights[i]
        else:
            score -= weights[i]
    big_count = sum(1 for l in size_seq if l == "BIG")
    if big_count >= 6:
        return "SMALL"
    if big_count <= 2:
        return "BIG"
    return "BIG" if score >= 0 else "SMALL"

LOGICS = [L1, L2, L3, L4, L5, L6, L7, L8, L9, L10, L11, L12, L13]
LOGIC_WEIGHTS = [20, 24, 24, 28, 26, 25, 18, 24, 30, 32, 26, 22, 35]

def get_prediction(history):
    big_total = 0
    small_total = 0
    for i in range(len(LOGICS)):
        try:
            pred = LOGICS[i](history)
        except:
            pred = "BIG"
        weight = LOGIC_WEIGHTS[i]
        if pred == "BIG":
            big_total += weight
        else:
            small_total += weight
    total = big_total + small_total
    confidence = int((max(big_total, small_total) / total * 100)) if total > 0 else 50
    final_pred = "BIG" if big_total >= small_total else "SMALL"
    return final_pred, confidence

# ============================================
# FETCH API DATA
# ============================================

def fetch_data():
    try:
        response = requests.get(API_URL, timeout=10)
        if response.status_code == 200:
            data = response.json()
            numbers = []
            periods = []
            if 'data' in data and 'list' in data['data']:
                for item in data['data']['list'][:15]:
                    numbers.append(int(item['number']))
                    periods.append(item.get('issueNumber', ''))
            return numbers, periods
    except Exception as e:
        print(f"API Error: {e}")
    # Demo data with proper period format
    base = datetime.now().strftime("%Y%m%d%H%M")
    demo_periods = [str(int(base) + i) for i in range(15)]
    return [3, 7, 2, 8, 1, 9, 4, 6, 5, 7], demo_periods

# ============================================
# PERIOD LOGIC - NEXT PERIOD (1 MINUTE AHEAD)
# ============================================

def get_next_period(periods):
    """
    HTML Logic EXACT:
    const latest = list[0];
    const nextIssue = (BigInt(latest.issueNumber) + 1n).toString();
    return nextIssue.slice(-4);
    
    Example: 
    API gives 202403241430 -> returns 1431
    API gives 202403241431 -> returns 1432
    """
    if not periods or len(periods) == 0:
        # Fallback: current time + 1 minute
        now = datetime.now()
        next_minute = now.minute + 1
        next_hour = now.hour
        if next_minute >= 60:
            next_minute = 0
            next_hour += 1
        return f"{next_hour:02d}{next_minute:02d}"
    
    latest_period = periods[0]
    try:
        # Convert to integer and add 1
        next_period_num = int(latest_period) + 1
        next_period = str(next_period_num)
        # Return last 4 digits
        return next_period[-4:]
    except:
        return datetime.now().strftime("%H%M")

def get_actual_result_for_period(periods, numbers, target_period_display):
    """
    Find actual result for a given period display (last 4 digits)
    """
    for i, p in enumerate(periods):
        p_display = p[-4:] if len(p) >= 4 else p
        if p_display == target_period_display:
            if i < len(numbers):
                return classify(numbers[i])
    return None

# ============================================
# GENERATE DEVICE ID
# ============================================

def generate_device_id():
    chars = string.ascii_uppercase + string.digits
    random_part = ''.join(random.choice(chars) for _ in range(8))
    return f"WIN-{random_part}"

# ============================================
# DELETE MESSAGE
# ============================================

async def delete_message(context, chat_id, message_id):
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except:
        pass

# ============================================
# TELEGRAM COMMANDS
# ============================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    user_name = update.effective_user.first_name
    
    device_id = get_user_device(user_id)
    if not device_id:
        device_id = generate_device_id()
        save_user_device(user_id, device_id)
    
    has_access = check_device_access(device_id)
    
    if has_access:
        if user_id in users and users[user_id].get("last_message_id"):
            await delete_message(context, user_id, users[user_id]["last_message_id"])
        
        users[user_id] = {
            "device_id": device_id,
            "multiplier": 1,
            "last_prediction": None,
            "last_period": None,
            "last_result_period": None,
            "last_message_id": None
        }
        
        sent_msg = await update.message.reply_text(
            f"✅ *Access Granted!*\n\n"
            f"🆔 *Device ID:* `{device_id}`\n\n"
            f"🎯 Predictions will start automatically in 1 minute!\n\n"
            f"📊 *Rules:*\n"
            f"• Win → Multiplier resets to 1x\n"
            f"• Loss → Next prediction 3x\n\n"
            f"❌ To stop: /stop",
            parse_mode='Markdown'
        )
        users[user_id]["last_message_id"] = sent_msg.message_id
        print(f"✅ User {user_id} activated")
    else:
        await update.message.reply_text(
            f"🔐 *Welcome {user_name}!*\n\n"
            f"🆔 *Your Device ID:*\n`{device_id}`\n\n"
            f"⚠️ *Access Required!*\n\n"
            f"📌 *Steps:*\n"
            f"1️⃣ Copy Device ID\n"
            f"2️⃣ Contact Admin: @INDPROPUBG\n"
            f"3️⃣ Send Device ID\n\n"
            f"✅ After access granted, send /start again!",
            parse_mode='Markdown'
        )

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    if user_id in users:
        if users[user_id].get("last_message_id"):
            await delete_message(context, user_id, users[user_id]["last_message_id"])
        del users[user_id]
    await update.message.reply_text(
        f"❌ *Bot Stopped!*\n\nSend /start to activate again.",
        parse_mode='Markdown'
    )

# ============================================
# AUTO PREDICTION - HAR MINUTE
# ============================================

async def auto_predict(context: ContextTypes.DEFAULT_TYPE):
    print(f"⏰ Auto-predict at {datetime.now().strftime('%H:%M:%S')}")
    
    if not users:
        return
    
    # Fetch data from API
    numbers, periods = fetch_data()
    if not numbers or not periods:
        print("⚠️ No data from API")
        return
    
    # Get NEXT period (1 minute ahead) - EXACT HTML LOGIC
    next_period_display = get_next_period(periods)
    
    # Get current period and result
    current_period_full = periods[0]
    current_period_display = current_period_full[-4:] if len(current_period_full) >= 4 else current_period_full
    current_number = numbers[0]
    current_result = classify(current_number)
    
    print(f"📊 API Period: {current_period_full} -> Display: {current_period_display} | Result: {current_result}")
    print(f"📊 NEXT Period (Prediction for): {next_period_display}")
    
    # Process each user
    for user_id in list(users.keys()):
        user_data = users[user_id]
        device_id = user_data["device_id"]
        multiplier = user_data["multiplier"]
        last_prediction_period = user_data.get("last_period")
        last_prediction = user_data.get("last_prediction")
        last_result_period = user_data.get("last_result_period")
        
        # Check access
        if not check_device_access(device_id):
            if user_id in users:
                del users[user_id]
            continue
        
        # Check previous period result
        if last_prediction_period and last_prediction_period != next_period_display and last_prediction and last_result_period != last_prediction_period:
            
            # Find actual result for that period
            actual_result = get_actual_result_for_period(periods, numbers, last_prediction_period)
            
            if actual_result is None:
                actual_result = current_result
            
            is_win = (last_prediction == actual_result)
            invest_amount = 10 * multiplier
            
            if is_win:
                users[user_id]["multiplier"] = 1
                win_msg = f"""
🎲 *WIN* 🎲
━━━━━━━━━━━━━━━━━━━

🆔 *Period:* {last_prediction_period}
🎯 *Prediction:* {last_prediction}
📊 *Result:* {actual_result}

✅ *WIN!* ✅

💰 *Investment:* ₹{invest_amount}
💎 *Multiply:* {multiplier}x
🎉 *Congratulations!*
"""
                await context.bot.send_message(user_id, win_msg, parse_mode='Markdown')
                print(f"✅ WIN to {user_id} - Period: {last_prediction_period}")
            else:
                new_multiplier = multiplier * 3
                users[user_id]["multiplier"] = new_multiplier
                loss_msg = f"""
🎲 *LOSS* 🎲
━━━━━━━━━━━━━━━━━━━

🆔 *Period:* {last_prediction_period}
🎯 *Prediction:* {last_prediction}
📊 *Result:* {actual_result}

❌ *LOSS!* ❌

💰 *Investment:* ₹{invest_amount}
💎 *Multiply:* {multiplier}x
📈 *Next:* {new_multiplier}x

*Better luck next time!*
"""
                await context.bot.send_message(user_id, loss_msg, parse_mode='Markdown')
                print(f"❌ LOSS to {user_id} - Period: {last_prediction_period}")
            
            users[user_id]["last_result_period"] = last_prediction_period
        
        # Generate new prediction for NEXT period
        if last_prediction_period == next_period_display:
            continue
        
        # Get prediction using HTML logic
        prediction, confidence = get_prediction(numbers)
        current_multiplier = users[user_id]["multiplier"]
        invest_amount = 10 * current_multiplier
        
        # Save prediction
        users[user_id]["last_period"] = next_period_display
        users[user_id]["last_prediction"] = prediction
        
        # Send prediction message
        pred_msg = f"""
🎯 *PREDICTION*
━━━━━━━━━━━━━━━━━━━

🆔 *Period:* {next_period_display}
🎲 *Prediction:* *{prediction}*
📊 *Confidence:* {confidence}%

━━━━━━━━━━━━━━━━━━━
💰 *INVEST:* ₹{invest_amount}
💎 *MULTIPLY:* {current_multiplier}x
💵 *PURCHASE PRICE:* ₹{invest_amount}

━━━━━━━━━━━━━━━━━━━
⏰ *Next result in 1 minute!*
"""
        sent = await context.bot.send_message(user_id, pred_msg, parse_mode='Markdown')
        users[user_id]["last_message_id"] = sent.message_id
        print(f"✅ Prediction to {user_id}: {prediction} ({current_multiplier}x) for period {next_period_display}")

# ============================================
# MAIN
# ============================================

def main():
    print("=" * 55)
    print("🤖 SHIKAARI BOSS PREDICTION BOT")
    print("=" * 55)
    print("📡 HTML Logic: L1-L13 Weighted Voting")
    print("📅 Period: NEXT period (1 minute ahead)")
    print("   Example: API 202403241430 -> Shows 1431")
    print("   Example: API 202403241431 -> Shows 1432")
    print("🎯 Auto-predictions every 60 seconds")
    print("💰 Win: Reset 1x | Loss: 3x Increase")
    print("=" * 55)
    
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    
    job_queue = app.job_queue
    if job_queue:
        job_queue.run_repeating(auto_predict, interval=60, first=10)
        print("✅ Auto-predict: EVERY 60 SECONDS")
    
    print("✅ Bot is running!")
    print("📱 Commands: /start, /stop")
    print("=" * 55)
    
    app.run_polling()

if __name__ == "__main__":
    main()