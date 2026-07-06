"""
OTT Competitor Intelligence Dashboard
Pulls free data from Google Trends, YouTube, Google News RSS, and Reddit
to track competitor activity, search trends, and audience buzz.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import feedparser
from datetime import datetime

st.set_page_config(page_title="OTT Competitor Intelligence", layout="wide", page_icon="📊")

st.title("📊 OTT Competitor Intelligence Dashboard")
st.caption("Free, live data on search trends, YouTube activity, news mentions, and Reddit buzz.")

# ---------------- Sidebar config ----------------
st.sidebar.header("⚙️ Settings")

default_competitors = "Netflix India, Prime Video India, JioHotstar, SonyLIV, Sun NXT"
competitors_input = st.sidebar.text_area(
    "Competitors (comma-separated)", default_competitors, height=80
)
competitor_list = [c.strip() for c in competitors_input.split(",") if c.strip()]

st.sidebar.markdown("---")
st.sidebar.subheader("Optional API Keys")
st.sidebar.caption("Both are free. Instructions in the README.")
youtube_api_key = st.sidebar.text_input("YouTube Data API Key", type="password")
reddit_client_id = st.sidebar.text_input("Reddit Client ID", type="password")
reddit_client_secret = st.sidebar.text_input("Reddit Client Secret", type="password")

if len(competitor_list) > 5:
    st.sidebar.warning("Google Trends only compares up to 5 terms at once — using the first 5.")

# ---------------- Cached fetchers ----------------
@st.cache_data(ttl=3600, show_spinner=False)
def get_trends(terms):
    from pytrends.request import TrendReq
    pytrends = TrendReq(hl="en-IN", tz=330)
    pytrends.build_payload(terms[:5], timeframe="today 3-m", geo="IN")
    df = pytrends.interest_over_time()
    if not df.empty and "isPartial" in df.columns:
        df = df.drop(columns=["isPartial"])
    return df


@st.cache_data(ttl=3600, show_spinner=False)
def get_youtube_stats(terms, api_key):
    from googleapiclient.discovery import build
    youtube = build("youtube", "v3", developerKey=api_key)
    rows = []
    for term in terms:
        try:
            search_resp = youtube.search().list(
                q=term, part="snippet", type="channel", maxResults=1
            ).execute()
            if not search_resp["items"]:
                continue
            channel_id = search_resp["items"][0]["snippet"]["channelId"]
            stats = youtube.channels().list(part="statistics", id=channel_id).execute()
            s = stats["items"][0]["statistics"]
            rows.append({
                "Competitor": term,
                "Subscribers": int(s.get("subscriberCount", 0)),
                "Total Views": int(s.get("viewCount", 0)),
                "Videos": int(s.get("videoCount", 0)),
            })
        except Exception as e:
            rows.append({"Competitor": term, "Subscribers": None, "Total Views": None, "Videos": None, "Error": str(e)})
    return pd.DataFrame(rows)


@st.cache_data(ttl=1800, show_spinner=False)
def get_news(terms, per_term=6):
    all_items = []
    for term in terms:
        query = term.replace(" ", "+")
        url = f"https://news.google.com/rss/search?q={query}+OTT&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(url)
        for entry in feed.entries[:per_term]:
            all_items.append({
                "Competitor": term,
                "Title": entry.get("title", ""),
                "Published": entry.get("published", ""),
                "Link": entry.get("link", ""),
            })
    return pd.DataFrame(all_items)


@st.cache_data(ttl=1800, show_spinner=False)
def get_reddit_mentions(terms, client_id, client_secret):
    import praw
    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent="ott-competitor-dashboard by u/prithankara",
    )
    rows = []
    for term in terms:
        try:
            count = sum(1 for _ in reddit.subreddit("all").search(term, time_filter="week", limit=100))
            rows.append({"Competitor": term, "Mentions (7d)": count})
        except Exception as e:
            rows.append({"Competitor": term, "Mentions (7d)": None, "Error": str(e)})
    return pd.DataFrame(rows)


# ---------------- Tabs ----------------
tab1, tab2, tab3, tab4 = st.tabs(["🔍 Search Trends", "▶️ YouTube Activity", "📰 News Mentions", "💬 Reddit Buzz"])

with tab1:
    st.subheader("Google Trends — Search Interest (India, last 3 months)")
    if competitor_list:
        try:
            with st.spinner("Fetching trends..."):
                trends_df = get_trends(competitor_list)
            if trends_df.empty:
                st.info("No trend data returned — try fewer or more common terms.")
            else:
                fig = px.line(trends_df, x=trends_df.index, y=trends_df.columns,
                               labels={"value": "Search Interest", "date": "Date", "variable": "Competitor"})
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(trends_df.tail(10))
        except Exception as e:
            st.error(f"Google Trends fetch failed: {e}. It sometimes rate-limits — wait a minute and retry.")
    else:
        st.info("Add competitors in the sidebar to get started.")

with tab2:
    st.subheader("YouTube — Channel Activity")
    if not youtube_api_key:
        st.info(
            "Add a free YouTube Data API key in the sidebar to enable this tab. "
            "Get one from console.cloud.google.com (free tier: 10,000 units/day, "
            "each search/stats call costs ~100 units)."
        )
    else:
        with st.spinner("Fetching YouTube stats..."):
            yt_df = get_youtube_stats(competitor_list, youtube_api_key)
        if not yt_df.empty:
            st.dataframe(yt_df)
            if "Subscribers" in yt_df.columns and yt_df["Subscribers"].notna().any():
                fig2 = px.bar(yt_df.dropna(subset=["Subscribers"]), x="Competitor", y="Subscribers")
                st.plotly_chart(fig2, use_container_width=True)

with tab3:
    st.subheader("News Mentions (Google News RSS — free, no key needed)")
    with st.spinner("Fetching news..."):
        news_df = get_news(competitor_list)
    if news_df.empty:
        st.info("No recent news found.")
    else:
        for comp in competitor_list:
            sub = news_df[news_df["Competitor"] == comp]
            if sub.empty:
                continue
            st.markdown(f"**{comp}**")
            for _, row in sub.iterrows():
                st.markdown(f"- [{row['Title']}]({row['Link']})  \n  <span style='color:gray;font-size:0.85em'>{row['Published']}</span>", unsafe_allow_html=True)

with tab4:
    st.subheader("Reddit Discussion Volume (last 7 days)")
    if not reddit_client_id or not reddit_client_secret:
        st.info(
            "Add free Reddit API credentials in the sidebar to enable this tab. "
            "Create an app at reddit.com/prefs/apps (choose 'script' type) — instant and free."
        )
    else:
        with st.spinner("Fetching Reddit mentions..."):
            reddit_df = get_reddit_mentions(competitor_list, reddit_client_id, reddit_client_secret)
        if not reddit_df.empty:
            st.dataframe(reddit_df)
            if "Mentions (7d)" in reddit_df.columns and reddit_df["Mentions (7d)"].notna().any():
                fig3 = px.bar(reddit_df.dropna(subset=["Mentions (7d)"]), x="Competitor", y="Mentions (7d)")
                st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")
st.caption(f"Last refreshed: {datetime.now().strftime('%d %b %Y, %I:%M %p')} · Data cached for 30-60 min to respect free rate limits.")
