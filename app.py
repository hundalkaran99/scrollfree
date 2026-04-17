import streamlit as st
import anthropic
from supabase import create_client
from tavily import TavilyClient
from datetime import date

anthropic_client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
tavily = TavilyClient(api_key=st.secrets["TAVILY_API_KEY"])

st.set_page_config(page_title="ScrollFree", page_icon="🌿", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #0f1117; }
    .header {
        text-align: center;
        padding: 2rem 0 1rem 0;
        border-bottom: 1px solid #1e2030;
        margin-bottom: 2rem;
    }
    .header h1 {
        color: #ffffff;
        font-size: 1.8rem;
        font-weight: 600;
        letter-spacing: 4px;
        margin: 0;
    }
    .header p {
        color: #4a5180;
        font-size: 0.78rem;
        letter-spacing: 2px;
        margin-top: 0.4rem;
    }
    .card {
        background: #161b2e;
        border: 1px solid #1e2030;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
    }
    .card h3 {
        color: #a78bfa;
        font-size: 0.75rem;
        letter-spacing: 3px;
        text-transform: uppercase;
        margin: 0 0 0.8rem 0;
    }
    .card p {
        color: #c8cad8;
        font-size: 0.95rem;
        line-height: 1.6;
        margin: 0;
    }
    .streak {
        text-align: center;
        padding: 1rem;
        background: #161b2e;
        border: 1px solid #2d3561;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .streak h2 {
        color: #a78bfa;
        font-size: 2rem;
        margin: 0;
    }
    .streak p {
        color: #4a5180;
        font-size: 0.78rem;
        letter-spacing: 2px;
        margin: 0.2rem 0 0 0;
    }
    div.stButton > button {
        background: #1e1b4b;
        color: #a78bfa;
        border: 1px solid #3730a3;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-size: 0.85rem;
        letter-spacing: 1px;
        width: 100%;
    }
    div.stButton > button:hover {
        background: #2d2b6b;
        color: #c4b5fd;
        border-color: #a78bfa;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
    <div class="header">
        <h1>🌿 ScrollFree</h1>
        <p>Break the scroll. Feed your mind.</p>
    </div>
""", unsafe_allow_html=True)

INTERESTS = ["Technology & AI", "Finance & Investing", "Health & Fitness",
             "Science", "Business", "Sports", "World News", "Personal Development"]

def get_user_profile(user_id):
    try:
        result = supabase.table("profiles").select("*").eq("user_id", user_id).execute()
        if result.data:
            return result.data[0]
        return None
    except:
        return None

def save_user_profile(user_id, interests, goal):
    try:
        existing = supabase.table("profiles").select("*").eq("user_id", user_id).execute()
        if existing.data:
            supabase.table("profiles").update({
                "interests": interests,
                "goal": goal
            }).eq("user_id", user_id).execute()
        else:
            supabase.table("profiles").insert({
                "user_id": user_id,
                "interests": interests,
                "goal": goal,
                "streak": 0
            }).execute()
    except:
        pass

def get_news(interests):
    try:
        query = " OR ".join(interests[:3]) + " news today"
        results = tavily.search(query=query, max_results=3)
        news = []
        for r in results["results"]:
            news.append(r["title"] + " — " + r["content"][:150])
        return news
    except:
        return ["Could not load news right now."]

def generate_briefing(interests, goal, news):
    today = date.today().strftime("%A, %B %d, %Y")
    news_text = "\n".join([f"• {n}" for n in news])
    prompt = f"""Today is {today}. Create a warm, motivating morning briefing for someone who:
- Is interested in: {', '.join(interests)}
- Their goal today: {goal}
- Today's top news: {news_text}

Write 3 short sections:
1. A warm greeting and what day it is
2. A 2-sentence news summary relevant to their interests
3. One specific, actionable goal for today based on their interests

Keep it under 150 words total. Be warm and encouraging."""

    response = anthropic_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text

def generate_productive_card(interests):
    prompt = f"""Generate a short, fascinating learning card for someone interested in: {', '.join(interests)}.

Choose ONE of these formats randomly:
- A surprising fact they probably don't know
- A quick 3-step skill tip
- A thought-provoking question with a brief answer
- A mini challenge they can do right now

Keep it under 100 words. Make it genuinely interesting — something they'd want to share with a friend."""

    response = anthropic_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    tab1, tab2 = st.tabs(["Sign In", "Sign Up"])

    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Sign In"):
            try:
                result = supabase.auth.sign_in_with_password({
                    "email": email, "password": password
                })
                st.session_state.user = result.user
                st.rerun()
            except:
                st.error("Invalid email or password.")

    with tab2:
        new_email = st.text_input("Email", key="signup_email")
        new_password = st.text_input("Password", type="password", key="signup_password")
        if st.button("Create Account"):
            try:
                supabase.auth.sign_up({"email": new_email, "password": new_password})
                st.success("Account created! Check your email to verify, then sign in.")
            except:
                st.error("Could not create account.")

else:
    user_id = st.session_state.user.id
    profile = get_user_profile(user_id)

    if profile is None:
        st.markdown("### Welcome! Let's personalize your experience.")
        st.write("What are you interested in?")
        selected = st.multiselect("Pick your interests:", INTERESTS)
        goal = st.selectbox("Your main goal:", [
            "Learn something new every day",
            "Stay informed without the noise",
            "Break my social media habit",
            "Be more productive"
        ])
        if st.button("Get Started"):
            if selected:
                save_user_profile(user_id, selected, goal)
                st.rerun()
            else:
                st.warning("Please pick at least one interest.")

    else:
        interests = profile["interests"]
        goal = profile["goal"]

        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("Sign Out"):
                supabase.auth.sign_out()
                st.session_state.user = None
                st.rerun()

        today_str = date.today().strftime("%B %d")
        st.markdown(f"""
            <div class="streak">
                <h2>🌿</h2>
                <p>TODAY — {today_str.upper()}</p>
            </div>
        """, unsafe_allow_html=True)

        if st.button("✨ Generate My Morning Briefing"):
            with st.spinner("Preparing your briefing..."):
                news = get_news(interests)
                briefing = generate_briefing(interests, goal, news)
                st.session_state.briefing = briefing

        if "briefing" in st.session_state:
            st.markdown(f"""
                <div class="card">
                    <h3>☀️ Morning Briefing</h3>
                    <p>{st.session_state.briefing.replace(chr(10), '<br>')}</p>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        if st.button("🧠 I'm Bored — Give Me Something Productive"):
            with st.spinner("Loading your learning card..."):
                card = generate_productive_card(interests)
                st.session_state.card = card

        if "card" in st.session_state:
            st.markdown(f"""
                <div class="card">
                    <h3>💡 Learning Card</h3>
                    <p>{st.session_state.card.replace(chr(10), '<br>')}</p>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"""
            <div class="card">
                <h3>⚙️ Your Profile</h3>
                <p>Interests: {', '.join(interests)}<br>Goal: {goal}</p>
            </div>
        """, unsafe_allow_html=True)
