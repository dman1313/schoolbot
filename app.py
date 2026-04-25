#!/usr/bin/env python3
"""
Sakura International Kindergarten — AI Admissions & Marketing Bot
                                                              
YOLO mode engaged. Full bilingual (EN/JP) admissions chatbot + lead capture + tour booking.
Ready to demo to a school TODAY.
"""

import json
import re
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, render_template, request, jsonify, session
from functools import lru_cache

app = Flask(__name__)
app.secret_key = os.urandom(32)

# ── Load knowledge base ─────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"
with open(DATA_DIR / "knowledge_base.json", "r") as f:
    KB = json.load(f)

# ── Lead storage ────────────────────────────────────────────────────
LEADS_FILE = DATA_DIR / "leads.json"
TOURS_FILE = DATA_DIR / "tours.json"

def load_leads():
    if LEADS_FILE.exists():
        return json.loads(LEADS_FILE.read_text())
    return []

def save_lead(lead):
    leads = load_leads()
    leads.append(lead)
    LEADS_FILE.write_text(json.dumps(leads, indent=2, ensure_ascii=False))

def load_tours():
    if TOURS_FILE.exists():
        return json.loads(TOURS_FILE.read_text())
    return []

def save_tour(tour):
    tours = load_tours()
    tours.append(tour)
    TOURS_FILE.write_text(json.dumps(tours, indent=2, ensure_ascii=False))

# ── Bilingual responses (English / Japanese) ────────────────────────
# Auto-detect language from user input

def detect_lang(text):
    """Detect if user is writing in Japanese or English."""
    # If text contains hiragana, katakana, or kanji -> Japanese
    japanese_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF]')
    if japanese_pattern.search(text):
        return "ja"
    return "en"

# ── Intent classifier ──────────────────────────────────────────────

def classify_intent(text):
    """Classify what the user wants. Returns an intent key."""
    t = text.lower().strip()
    
    # Greetings (only if very short or primarily a greeting)
    if re.search(r'^(hello|hi|hey|konnichiwa|こんにちは|やあ|おはよう|good morning|good evening)\s*$', t):
        return "greeting"
    
    # Tour booking
    if re.search(r'(tour|visit|see the school|見学|見たい|訪問|キャンパス|見に行く|見にいく|見学したい|見学希望|キャンパス見学)', t):
        return "tour_booking"
    
    # Tuition / fees
    if re.search(r'(tuition|fee|cost|price|いくら|料金|学費|費用|月謝|月額|授業料|入学金|教材費|年間)', t):
        return "tuition"
    
    # Programs / ages
    if re.search(r'(program|class|age|year old|years old|クラス|プログラム|年齢|歳|学年|コース)', t):
        return "programs"
    
    # Application process
    if re.search(r'(apply|application|enroll|admission|申し込み|入学|応募|出願)', t):
        return "admissions"
    
    # English / language
    if re.search(r'(english|language|英語|english support|日本語|bilingual)', t):
        return "english_support"
    
    # Special needs
    if re.search(r'(special needs|support|障害|支援|サポート|special)', t):
        return "special_needs"
    
    # Schedule / hours
    if re.search(r'(hour|time|schedule|when|時間|スケジュール|何時|曜日)', t):
        return "schedule"
    
    # Lunch / food
    if re.search(r'(lunch|food|meal|食事|給食|アレルギー|allergy|お弁当)', t):
        return "lunch"
    
    # Location / access
    if re.search(r'(location|address|access|station|where are you|どこ|住所|場所|駅|地図|アクセス|located|how to get)', t):
        return "location"
    
    # Contact us
    if re.search(r'(contact|phone|email|call|reach|連絡|電話|メール|問い合わせ)', t):
        return "contact"
    
    # After kindergarten
    if re.search(r'(after|graduation|elementary|小学校|卒園|卒業後|進路)', t):
        return "after_kindergarten"
    
    # Parent involvement
    if re.search(r'(parent|pta|volunteer|保護者|父母|ボランティア)', t):
        return "parent_involvement"
    
    # Teachers
    if re.search(r'(teacher|staff|先生|講師|ネイティブ|native|資格|qualification)', t):
        return "teachers"
    
    # Waitlist / availability
    if re.search(r'(waitlist|available|space|full|空き|待機|定員|キャンセル|席)', t):
        return "waitlist"
    
    # Subsidy
    if re.search(r'(subsidy|補助|助成|自治体|市区町村|ward office)', t):
        return "subsidy"
    
    # Japanese language retention
    if re.search(r'(japanese|lose|日本語|母語|母国語|language loss|忘れる)', t):
        return "japanese_retention"
    
    return "general"

# ── Response builders ──────────────────────────────────────────────

def get_greeting(lang):
    if lang == "ja":
        return (
            "🌸 こんにちは！Sakura International KindergartenのAI入学案内です。\n\n"
            "以下のようなお手伝いができます：\n\n"
            "📅 キャンパス見学予約\n"
            "💰 学費・費用について\n"
            "📚 プログラム・クラスについて\n"
            "📝 入学手続きについて\n"
            "❓ よくある質問\n\n"
            "知りたいことをお気軽に入力してくださいね！日本語・英語どちらでもOKです 😊"
        )
    return (
        "🌸 Welcome to Sakura International Kindergarten — AI Admissions Assistant!\n\n"
        "I can help you with:\n\n"
        "📅 Book a campus tour\n"
        "💰 Tuition & fees\n"
        "📚 Programs & classes\n"
        "📝 Application process\n"
        "❓ Frequently asked questions\n\n"
        "Just ask me anything! I speak English and Japanese 🇯🇵🇬🇧"
    )

def get_tuition_response(lang):
    s = KB["school"]
    fees = KB["fees"]
    if lang == "ja":
        return (
            f"💰 **学費について**\n\n"
            f"**入学金:** {fees['registration_fee']}\n"
            f"**教材費:** {fees['annual_materials_fee']}\n"
            f"**申請料:** {fees['application_fee']}\n\n"
            f"**授業料（年間）:**\n"
            + "\n".join([f"• {p['name']}: {p.get('annual_tuition', p.get('annual_tuition_5day', ''))}" for p in KB["programs"]]) +
            f"\n\n**延長保育:** {fees['extended_care']}\n"
            f"**分割払い:** {fees['payment_plans']}\n\n"
            f"💡 {fees['subsidy_info']}\n\n"
            f"詳しくはキャンパス見学で資料をお渡ししています！見学予約しますか？ 📅"
        )
    return (
        f"💰 **Tuition & Fees**\n\n"
        f"**Registration Fee:** {fees['registration_fee']}\n"
        f"**Annual Materials:** {fees['annual_materials_fee']}\n"
        f"**Application Fee:** {fees['application_fee']}\n\n"
        f"**Annual Tuition by Class:**\n"
        + "\n".join([f"• {p['name']} ({p['age']}): {p.get('annual_tuition', p.get('annual_tuition_5day', ''))}" for p in KB["programs"]]) +
        f"\n\n**Extended Care:** {fees['extended_care']}\n"
        f"**Payment Plans:** {fees['payment_plans']}\n\n"
        f"💡 {fees['subsidy_info']}\n\n"
        f"Want a full fee breakdown? Book a tour and we'll give you a detailed packet! 📅"
    )

def get_programs_response(lang):
    if lang == "ja":
        lines = ["📚 **プログラム紹介**\n"]
        for p in KB["programs"]:
            lines.append(
                f"**{p['name']}** ({p['age']})\n"
                f"• 曜日: {p['days']} | 時間: {p['hours']}\n"
                f"• {p['description']}\n"
            )
        lines.append("\nお子さまの年齢を教えていただければ、最適なクラスをご案内します！")
        return "\n".join(lines)
    lines = ["📚 **Our Programs**\n"]
    for p in KB["programs"]:
        annual = p.get('annual_tuition', p.get('annual_tuition_5day', ''))
        lines.append(
            f"**{p['name']}** (Ages {p['age']})\n"
            f"• {p['days']} | {p['hours']}\n"
            f"• {p['description']}\n"
            f"• Tuition: {annual}\n"
        )
    lines.append("\nTell me your child's age and I'll recommend the best fit!")
    return "\n".join(lines)

def get_admissions_response(lang):
    steps = KB["admissions"]["process_steps"]
    if lang == "ja":
        return (
            "📝 **入学手続きの流れ**\n\n" +
            "\n".join(steps) +
            f"\n\n**受付期間:** {KB['admissions']['timeline']}\n\n"
            f"**面接について:** {KB['admissions']['interview_info']}\n\n"
            f"💡英語力は必要ありません！好奇心と元気があれば大丈夫✨\n\n"
            f"まずはキャンパス見学にお越しください！見学のご予約はいかがですか？"
        )
    return (
        "📝 **Admissions Process**\n\n" +
        "\n".join(steps) +
        f"\n\n**Timeline:** {KB['admissions']['timeline']}\n\n"
        f"**Interview:** {KB['admissions']['interview_info']}\n\n"
        f"💡 No English required! We welcome all language backgrounds 🎉\n\n"
        f"First step: book a tour and see our school in action! Want to schedule one?"
    )

def get_english_support_response(lang):
    if lang == "ja":
        return (
            "🗣️ **英語について**\n\n"
            "英語力は入学に必要ありません！\n\n"
            "• お子さまの英語力ゼロからのスタート大歓迎\n"
            "• バイリンガルの日本人教師が常駐し、日本語でサポート\n"
            "• 英語は歌や遊び、日常のルーティンを通じて自然に身につきます\n"
            "• 保護者様も日本語でコミュニケーションいただけます\n\n"
            "多くのご家庭が英語初心者からスタートしています。ご安心ください 🌸"
        )
    return (
        "🗣️ **English Language Support**\n\n"
        "Your child does NOT need any English to join us!\n\n"
        "• Zero English? Perfect — most of our kids start here\n"
        "• Bilingual Japanese teachers provide full support in Japanese\n"
        "• English is acquired naturally through songs, play, and daily routines\n"
        "• Parents can communicate in Japanese with our staff\n\n"
        "Our Ladybug (2yr) class is designed for absolute beginners. Come as you are! 🌸"
    )

def get_location_response(lang):
    c = KB["contact"]
    n = KB["nearby_info"]
    if lang == "ja":
        return (
            f"📍 **所在地**\n\n"
            f"**{KB['school']['name']}**\n"
            f"〒150-0012 東京都渋谷区広尾1-5-14\n\n"
            f"🚃 **最寄り駅:** {n['nearest_station']}\n"
            f"🚌 **バス:** {n['bus_routes']}\n"
            f"🅿️ {n['parking']}\n\n"
            f"☎️ {c['phone']}\n"
            f"✉️ {c['email']}\n"
            f"🕐 {c['office_hours']}"
        )
    return (
        f"📍 **Location**\n\n"
        f"**{KB['school']['name']}**\n"
        f"1-5-14 Hiroo, Shibuya-ku, Tokyo 150-0012\n\n"
        f"🚃 {n['nearest_station']}\n"
        f"🚌 {n['bus_routes']}\n"
        f"🅿️ {n['parking']}\n\n"
        f"☎️ {c['phone']}\n"
        f"✉️ {c['email']}\n"
        f"🕐 {c['office_hours']}"
    )

def get_schedule_response(lang):
    s = KB["school"]
    if lang == "ja":
        return (
            f"⏰ **スケジュール**\n\n"
            f"**基本時間:** {s['hours']}\n"
            f"**延長保育:** 7:30-9:00 / 14:00-18:00\n\n"
            f"**一日の流れ（例）:**\n"
            f"• 9:00-9:30 Free play / 自由遊び\n"
            f"• 9:30-10:00 Circle time / サークルタイム\n"
            f"• 10:00-10:45 Learning centers / 学習活動\n"
            f"• 10:45-11:30 Outdoor play / 外遊び\n"
            f"• 11:30-12:00 Lunch / 給食\n"
            f"• 12:00-13:30 Nap/Rest / お昼寝\n"
            f"• 13:30-14:00 Story & songs / お話と歌\n\n"
            f"詳しい一日の流れは見学の際にご案内します！"
        )
    return (
            f"⏰ **Daily Schedule**\n\n"
            f"**Core Hours:** {s['hours']}\n"
            f"**Extended Care:** 7:30-9:00 / 14:00-18:00\n\n"
            f"**Sample Daily Flow:**\n"
            f"• 9:00-9:30 Free play\n"
            f"• 9:30-10:00 Circle time (songs, calendar, weather)\n"
            f"• 10:00-10:45 Learning centers (phonics, numeracy, art)\n"
            f"• 10:45-11:30 Outdoor play (park or rooftop)\n"
            f"• 11:30-12:00 Lunch\n"
            f"• 12:00-13:30 Nap/Rest time\n"
            f"• 13:30-14:00 Story, songs, reflection\n\n"
            f"Full schedule details shared during your tour!"
    )

def get_contact_response(lang):
    c = KB["contact"]
    if lang == "ja":
        return (
            f"📞 **お問い合わせ**\n\n"
            f"☎️ {c['phone']}\n"
            f"✉️ {c['email']}\n"
            f"🏢 {c['address']}\n"
            f"🕐 受付時間: {c['office_hours']}\n\n"
            f"📱 Instagram: {c['social']['instagram']}\n\n"
            f"お電話またはメールでお気軽にお問い合わせください！\n"
            f"または見学予約をこちらからどうぞ 📅"
        )
    return (
        f"📞 **Contact Us**\n\n"
        f"☎️ {c['phone']}\n"
        f"✉️ {c['email']}\n"
        f"🏢 {c['address']}\n"
        f"🕐 Office Hours: {c['office_hours']}\n\n"
        f"📱 Instagram: {c['social']['instagram']}\n\n"
        f"Feel free to call or email! Or book a tour right here 📅"
    )

def get_tour_booking_prompt(lang):
    if lang == "ja":
        return (
            "📅 **キャンパス見学予約**\n\n"
            "素晴らしい選択です！見学は平日の9:00-16:00で30分〜1時間程度です。\n"
            "教室の雰囲気を実際に見て、先生とお話しできます。\n\n"
            "以下の情報を教えてください：\n\n"
            "1️⃣ お子さまのお名前\n"
            "2️⃣ お子さまの年齢（生年月日）\n"
            "3️⃣ ご希望の見学日（平日）\n"
            "4️⃣ ご連絡先（メールアドレスまたは電話番号）\n\n"
            "またはお電話でも予約可能です：03-5485-1197 ☎️"
        )
    return (
        "📅 **Book a Campus Tour**\n\n"
        "Great choice! Tours run weekdays 9:00-16:00 and take about 30-60 minutes.\n"
        "You'll see our classrooms, meet the teachers, and feel the atmosphere.\n\n"
        "Please share:\n\n"
        "1️⃣ Your child's name\n"
        "2️⃣ Your child's age / birth date\n"
        "3️⃣ Preferred tour date (weekday)\n"
        "4️⃣ Your contact info (email or phone)\n\n"
        "Or call us directly: 03-5485-1197 ☎️"
    )

def get_japanese_retention_response(lang):
    if lang == "ja":
        return (
            "🇯🇵 **日本語について — よくあるご心配**\n\n"
            "「英語に力を入れると日本語がおろそかになるのでは？」というご質問を多くいただきます。\n\n"
            "答えは：**ご安心ください。**\n\n"
            "• 毎日日本の文化教育（お祝い事、季節の行事、お話）の時間があります\n"
            "• 日本人バイリンガル教師が常駐し、日本語でのサポートを行います\n"
            "• 卒園時には日本の小学校に十分対応できる日本語力を維持します\n"
            "• 当園の卒園生は日本の公立小学校・私立小学校にスムーズに入学しています\n\n"
            "英語と日本語、どちらも大切に育てるプログラムです 🌸"
        )
    return (
        "🇯🇵 **Japanese Language Retention**\n\n"
        "Worried about your child losing Japanese skills?\n\n"
        "**You don't need to be.**\n\n"
        "• We run daily Japanese culture sessions (seasonal events, stories, traditions)\n"
        "• Bilingual Japanese teachers provide full support\n"
        "• Graduates enter Japanese elementary schools fully prepared\n"
        "• Our alumni attend both public and private elementary schools successfully\n\n"
        "We grow BOTH languages — not one at the expense of the other 🌸"
    )

def get_fallback_response(lang):
    if lang == "ja":
        return (
            "お役に立てずすみません！もう少し詳しく教えていただけますか？\n\n"
            "以下のような質問にお答えできます：\n"
            "• 学費・費用について\n"
            "• プログラムのご案内\n"
            "• 入学手続き\n"
            "• キャンパス見学予約\n"
            "• アクセス・所在地\n\n"
            "またはお電話でもご質問をお受けしています：03-5485-1197 📞"
        )
    return (
        "I'd love to help! Could you tell me a bit more about what you're looking for?\n\n"
        "I can answer questions about:\n"
        "• Tuition & fees\n"
        "• Our programs & classes\n"
        "• The admissions process\n"
        "• Booking a campus tour\n"
        "• Location & access\n\n"
        "Or feel free to call us: 03-5485-1197 📞"
    )

# ── Main response dispatcher ──────────────────────────────────────

def get_response(user_message, conversation_history=None):
    """Generate bot response based on intent and language."""
    lang = detect_lang(user_message)
    intent = classify_intent(user_message)
    
    # If the previous message was a tour booking prompt, check if this is a booking submission
    if conversation_history and len(conversation_history) >= 2:
        last_bot = conversation_history[-1].get("bot", "")
        if "キャンパス見学予約" in last_bot or "Book a Campus Tour" in last_bot:
            # Check if user provided enough info for a booking
            if any(c.isdigit() for c in user_message) and ("@" in user_message or "090" in user_message or "080" in user_message or "070" in user_message):
                # Seems like a real booking attempt — save it
                tour_data = {
                    "timestamp": datetime.now().isoformat(),
                    "raw_input": user_message,
                    "language": lang
                }
                save_tour(tour_data)
    
    response_map = {
        "greeting": get_greeting,
        "tuition": get_tuition_response,
        "programs": get_programs_response,
        "admissions": get_admissions_response,
        "english_support": get_english_support_response,
        "location": get_location_response,
        "schedule": get_schedule_response,
        "contact": get_contact_response,
        "tour_booking": get_tour_booking_prompt,
        "japanese_retention": get_japanese_retention_response,
    }
    
    handler = response_map.get(intent, get_fallback_response)
    response = handler(lang)
    
    return response, intent, lang


# ── Flask routes ───────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("chat.html", school_name=KB["school"]["name"])


@app.route("/demo")
def demo_page():
    """Demo / sales page for school administrators to preview the bot."""
    return render_template("demo.html", school=KB["school"])


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "").strip()
    
    if not user_message:
        return jsonify({"response": "Please say something! 😊", "intent": "empty"})
    
    # Get conversation history
    conv = session.get("conversation", [])
    
    bot_response, intent, lang = get_response(user_message, conv)
    
    # Save to session
    conv.append({"user": user_message, "bot": bot_response, "intent": intent, "lang": lang})
    if len(conv) > 50:
        conv = conv[-50:]
    session["conversation"] = conv
    
    # Save lead if intent indicates interest
    if intent in ("tuition", "tour_booking", "admissions", "programs"):
        leads = load_leads()
        # Only save if not already saved from this session
        if not any(l.get("session") == session.get("id", "anon") for l in leads[-10:]):  # dedup
            lead = {
                "session": session.get("id", "anon"),
                "timestamp": datetime.now().isoformat(),
                "message": user_message,
                "intent": intent,
                "language": lang
            }
            save_lead(lead)
    
    return jsonify({
        "response": bot_response,
        "intent": intent,
        "language": lang,
        "suggestions": get_suggestions(intent, lang)
    })


@app.route("/api/leads", methods=["GET"])
def get_leads():
    """Returns captured leads (for school admin to view)."""
    return jsonify(load_leads())


@app.route("/api/tours", methods=["GET"])
def get_tours():
    """Returns tour bookings."""
    return jsonify(load_tours())


@app.route("/api/reset", methods=["POST"])
def reset_conversation():
    session.clear()
    return jsonify({"status": "ok"})


def get_suggestions(intent, lang):
    """Return suggested follow-up questions."""
    all_suggestions = {
        "greeting": {
            "en": ["How much is tuition?", "Can I book a tour?", "What programs do you have?"],
            "ja": ["学費はいくらですか？", "見学できますか？", "どんなクラスがありますか？"]
        },
        "tuition": {
            "en": ["Is there a payment plan?", "Can I book a tour?", "What's included in fees?"],
            "ja": ["分割払いはできますか？", "見学予約したいです", "教材費には何が含まれますか？"]
        },
        "tour_booking": {
            "en": ["Yes, I want to book!", "What time are tours?", "Can I bring my child?"],
            "ja": ["はい、予約したいです", "見学は何時からですか？", "子どもを連れて行けますか？"]
        },
        "programs": {
            "en": ["What's the teacher ratio?", "Do you have a 2-year-old class?", "Can I book a tour?"],
            "ja": ["先生と子どもの比率は？", "2歳児クラスはありますか？", "見学予約したいです"]
        },
        "admissions": {
            "en": ["Can I start mid-year?", "Is there a waitlist?", "Book a tour please"],
            "ja": ["途中入学はできますか？", "空きはありますか？", "見学希望です"]
        },
        "general": {
            "en": ["How much is tuition?", "Book a tour", "What programs do you have?"],
            "ja": ["学費はいくらですか？", "見学予約", "クラスを教えてください"]
        }
    }
    defaults = all_suggestions.get(intent, all_suggestions["general"])
    return defaults.get(lang, defaults.get("en", []))


# ── Admin dashboard (simple lead dashboard) ─────────────────────────

@app.route("/admin")
def admin_dashboard():
    leads = load_leads()
    tours = load_tours()
    return render_template("admin.html", leads=leads, tours=tours, lead_count=len(leads), tour_count=len(tours))


# ── Run ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"""
    ╔══════════════════════════════════════════╗
    ║  🌸 Sakura Kindergarten Admissions Bot   ║
    ║  Human Good AI — School Product Demo     ║
    ╚══════════════════════════════════════════╝
    
    🚀 Running at:
       Chat:      http://localhost:8580
       Demo/Sales:http://localhost:8580/demo
       Admin:     http://localhost:8580/admin
    
    💰 Show this to a private school TODAY.
    """)
    app.run(host="0.0.0.0", port=8580, debug=True)
