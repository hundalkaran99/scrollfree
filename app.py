import streamlit as st
import anthropic
from supabase import create_client
from tavily import TavilyClient
from datetime import date

anthropic_client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
tavily = TavilyClient(api_key=st.secrets["TAVILY_API_KEY"])

st.set_page_config(page_title="ScrollFree", page_icon="🌿", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');

.stApp {
    background-color: #f5f5f7;
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 1100px;
    padding: 2rem 2rem;
}

.hero {
    background: white;
    border-radius: 20px;
    padding: 3rem;
    margin-bottom: 1.5rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.hero-left h1 {
    font-size: 2.4rem;
    font-weight: 600;
    color: #1d1d1f;
    margin: 0;
    line-height: 1.2;
}

.hero-left p {
    color: #6e6e73;
    font-size: 1rem;
    margin: 0.5rem 0 0 0;
}

.hero-date {
    text-align: right;
    color: #6e6e73;
    font-size: 0.9rem;
}

.hero-date span {
    display: block;
    font-size: 2rem;
    font-weight: 600;
    color: #1d1d1f;
}

.grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    margin-bottom: 1.5rem;
}

.card {
    background: white;
    border-radius: 20px;
    padding: 2rem;
    height: 100%;
}

.card-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #6e6e73;
    margin-bottom: 1rem;
}

.card-title {
    font-size: 1.3rem;
    font-weight: 600;
    color: #1d1d1f;
    margin-bottom: 0.5rem;
}

.card-body {
    font-size: 0.95rem;
    color: #3d3d3f;
    line-height: 1.7;
}

.card-green { background: #e8f5e9; }
.card-blue { background: #e3f2fd; }
.card-purple { background: #f3e5f5; }
.card-orange { background: #fff3e0; }

.tag {
    display: inline-block;
    background: #f5f5f7;
    color: #1d1d1f;
    font-size: 0.75rem;
    font-weight: 500;
    padding: 0.3rem 0.8rem;
    border-radius: 20px;
    margin: 0.2rem;
}

.tag-green { background: #c8e6c9; color: #1b5e20; }
.tag-blue { background: #bbdefb; color: #0d47a1; }

.full-card {
    background: white;
    border-radius: 20px;
    padding: 2rem;
    margin-bottom: 1.5rem;
}

div.stButton > button {
    background: #1d1d1f;
    color: white;
    border: none;
    border-radius: 12px;
    padding: 0.7rem 2rem;
    font-size: 0.9rem;
    font-weight: 500;
    letter-spacing: 0.3px;
    width: 100%;
}

div.stButton > button:hover {
    background: #3d3d3f;
    color: white;
}

.stTextInput input, .stSelectbox div {
    border-radius: 12px !important;
    border: 1px solid #d2d2d7 !important;
    font-family: 'Inter', sans-serif !important;
}

.auth-container {
    max-width: 420px;
    margin: 4rem auto;
    background: white;
    border-radius: 24px;
    padding: 3rem;
}

.auth-title {
    font-size: 1.8rem;
    font-weight: 600;
    color: #1d1d1f;
    margin-bottom: 0.5rem;
}

.auth-sub {
    color: #6e6e73;
    font-size: 0.9rem;
    margin-bottom: 2rem;
}

.signout-btn > button {
    background: transparent !important;
    color: #6e6e73 !important;
    border: 1px solid #d2d2d7 !important;
    width: auto !important;
    padding: 0.3rem 1rem !important;
    font-size: 0.8rem !important;
}
</style>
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
        interests_str = ", ".join(interests)
        existing = supabase.table("profiles").select("*").eq("user_id", user_id).execute()
        if existing.data:
            supabase.table("profiles").update({
                "interests": interests_str, "goal": goal
            }).eq("user_id", user_id).execute()
        else:
            supabase.table("profiles").insert({
                "user_id": user_id, "interests": interests_str,
                "goal": goal, "streak": 0
            }).execute()
    except:
        pass

def get_news(interests):
    try:
        results = tavily.search(query=interests + " news today", max_results=3)
        return [r["title"] + " — " + r["content"][:120] for r in results["results"]]
    except:
        return ["Could not load news right now."]

def generate_briefing(interests, goal, news):
    today = date.today().strftime("%A, %B %d, %Y")
    news_text = "\n".join([f"• {n}" for n in news])
    response = anthropic_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        messages=[{"role": "user", "content": f"""Today is {today}. Write a short warm morning briefing for someone interested in {interests} whose goal is: {goal}.

News today: {news_text}

Write exactly 3 short paragraphs:
1. Warm greeting (1 sentence)
2. One relevant news insight (2 sentences)  
3. One specific action for today (2 sentences)

No headers. No bullet points. Just flowing, warm text under 130 words."""}]
    )
    return response.content[0].text

def generate_card(interests):
    response = anthropic_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=200,
        messages=[{"role": "user", "content": f"""Create a fascinating micro-lesson for someone interested in: {interests}.

Pick ONE random format:
- Surprising fact + why it matters
- 3-step practical tip
- Mini challenge with instructions
- Thought-provoking insight

Under 80 words. No title. Start directly with the content. Make it something they'd genuinely want to share."""}]
    )
    return response.content[0].text

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.markdown("""
        <div class="auth-container">
            <div class="auth-title">🌿 ScrollFree</div>
            <div class="auth-sub">Break the scroll. Feed your mind.</div>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["Sign In", "Sign Up"])
        with tab1:
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            if st.button("Sign In", key="signin_btn"):
                try:
                    result = supabase.auth.sign_in_with_password({"email": email, "password": password})
                    st.session_state.user = result.user
                    st.rerun()
                except:
                    st.error("Invalid email or password.")
        with tab2:
            new_email = st.text_input("Email", key="signup_email")
            new_password = st.text_input("Password", type="password", key="signup_password")
            if st.button("Create Account", key="signup_btn"):
                try:
                    supabase.auth.sign_up({"email": new_email, "password": new_password})
                    st.success("Account created! Sign in now.")
                except:
                    st.error("Could not create account.")

else:
    user_id = st.session_state.user.id
    profile = get_user_profile(user_id)

    if profile is None:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("""
                <div style='text-align:center; padding: 2rem 0 1rem 0;'>
                    <div style='font-size:2rem'>🌿</div>
                    <div style='font-size:1.5rem; font-weight:600; color:#1d1d1f;'>Personalize ScrollFree</div>
                    <div style='color:#6e6e73; margin-top:0.3rem;'>Tell us what you care about</div>
                </div>
            """, unsafe_allow_html=True)
            selected = st.multiselect("Your interests", INTERESTS)
            goal = st.selectbox("Your main goal", [
                "Learn something new every day",
                "Stay informed without the noise",
                "Break my social media habit",
                "Be more productive"
            ])
            if st.button("Get Started →"):
                if selected:
                    save_user_profile(user_id, selected, goal)
                    st.rerun()
                else:
                    st.warning("Pick at least one interest.")

    else:
        interests = profile["interests"]
        goal = profile["goal"]
        today = date.today()
        day_name = today.strftime("%A")
        date_str = today.strftime("%B %d")

        # Header
        col1, col2 = st.columns([5, 1])
        with col1:
            st.markdown(f"""
                <div class="hero">
                    <div class="hero-left">
                        <h1>Good morning. 🌿</h1>
                        <p>Ready to make {day_name} count?</p>
                    </div>
                    <div class="hero-date">
                        <span>{today.day}</span>
                        {today.strftime("%B %Y")}
                    </div>
                </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown('<div class="signout-btn">', unsafe_allow_html=True)
            if st.button("Sign out"):
                supabase.auth.sign_out()
                st.session_state.user = None
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        # Interest tags
        tags = "".join([f'<span class="tag tag-green">{i}</span>' for i in interests.split(", ")])
        st.markdown(f'<div style="margin-bottom:1.5rem">{tags}</div>', unsafe_allow_html=True)

        # Action buttons
        col1, col2 = st.columns(2)
        with col1:
            briefing_clicked = st.button("✨ Generate Morning Briefing")
        with col2:
            card_clicked = st.button("🧠 Give Me Something Productive")

        # Briefing
        if briefing_clicked:
            with st.spinner(""):
                news = get_news(interests)
                briefing = generate_briefing(interests, goal, news)
                st.session_state.briefing = briefing

        if "briefing" in st.session_state:
            st.markdown(f"""
                <div class="full-card">
                    <div class="card-label">☀️ Your Morning Briefing</div>
                    <div class="card-body">{st.session_state.briefing.replace(chr(10), '<br><br>')}</div>
                </div>
            """, unsafe_allow_html=True)

        # Learning card
        if card_clicked:
            with st.spinner(""):
                card = generate_card(interests)
                st.session_state.card = card

        if "card" in st.session_state:
            st.markdown(f"""
                <div class="full-card card-green">
                    <div class="card-label">💡 Learning Card</div>
                    <div class="card-body">{st.session_state.card.replace(chr(10), '<br><br>')}</div>
                </div>
            """, unsafe_allow_html=True)

        # Profile card
        st.markdown(f"""
            <div class="grid">
                <div class="card card-blue">
                    <div class="card-label">🎯 Your Goal</div>
                    <div class="card-title">{goal}</div>
                    <div class="card-body">Keep showing up every day.</div>
                </div>
                <div class="card card-purple">
                    <div class="card-label">📊 Your Focus Areas</div>
                    <div class="card-title">{len(interests.split(", "))} interests selected</div>
                    <div class="card-body">{interests}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
