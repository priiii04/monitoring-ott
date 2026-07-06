# OTT Competitor Intelligence Dashboard

Free, live tracking of competitor search trends, YouTube activity, news mentions, and Reddit buzz — built for ZEE5-style OTT competitive monitoring (Netflix, Prime Video, JioHotstar, SonyLIV, Sun NXT, or any competitors you name).

## What it pulls (all free)
| Tab | Source | API key needed? |
|---|---|---|
| Search Trends | Google Trends (via `pytrends`) | No |
| YouTube Activity | YouTube Data API v3 | Yes (free) |
| News Mentions | Google News RSS | No |
| Reddit Buzz | Reddit API (via `praw`) | Yes (free) |

## 1. Run it locally first (2 minutes)
```bash
pip install -r requirements.txt
streamlit run app.py
```
It opens at `http://localhost:8501`. Google Trends and News tabs work immediately with no setup.

## 2. Get the two free API keys (optional but recommended)

**YouTube Data API key** (~2 min)
1. Go to console.cloud.google.com → create a project (free)
2. Enable "YouTube Data API v3"
3. Credentials → Create Credentials → API Key
4. Free tier: 10,000 units/day (each channel lookup here costs ~100 units, so ~50-100 competitor checks/day)

**Reddit API credentials** (~1 min)
1. Go to reddit.com/prefs/apps → "create app"
2. Choose type: **script**
3. Copy the client ID (under the app name) and secret

Paste both into the app's sidebar — they're not stored anywhere, just used for that session.

## 3. Deploy it for free (so you get a shareable link, like your sentiment tool)
1. Push this folder to a GitHub repo (can be private)
2. Go to share.streamlit.io → sign in with GitHub → "New app"
3. Point it at your repo, main file `app.py`
4. Deploy — you'll get a public URL in ~2 minutes

## Notes & limits
- Google Trends compares a max of 5 terms at once — the app auto-trims to the first 5 you list.
- Data is cached 30-60 minutes to stay within free rate limits — refresh the page after that window for new numbers.
- Instagram/Twitter competitor profile data isn't included since there's no free official API for pulling *other accounts'* stats — YouTube + Reddit + News + Trends cover the free-tier ground instead.
- Edit the competitor list anytime from the sidebar — no code changes needed.
