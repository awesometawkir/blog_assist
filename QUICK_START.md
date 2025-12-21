# 🚀 TrendSurfer v2.0 - Quick Start Guide

## ⚡ Start Server (3 Simple Steps)

### **Step 1: Start Django Server**
```cmd
cd "D:\project\blog agent"
python manage.py runserver 0.0.0.0:8012
```

### **Step 2: Open Dashboard**
Visit: **http://192.168.10.2:8012** or **http://localhost:8012**

### **Step 3: Configure API (First Time Only)**
1. Click on "AI Configuration" panel
2. Model Name: `anthropic/claude-3-sonnet`
3. API Key: Your OpenRouter key (starts with `sk-or-`)
4. Click "Validate & Save Key"

---

## 🤖 Manual Agent Triggers

### **From Dashboard - Click These Buttons:**

| Agent | Button Location | What It Does |
|-------|----------------|--------------|
| 🌊 TrendSurfer | Trends tab → "Scrape Now" | Fetches latest trends |
| 🚑 Rescue | Rescue tab → "Scan for Abandonware" | Finds incomplete tutorials |
| 🎯 Hunter | Hunter tab → "Scan StackOverflow" | Finds unsolved problems |
| 🇧🇩 Dominator | Dominator tab → "Scan Local Market" | BD market keywords |
| 🧠 Niche | Niche tab → "Run Global Intelligence Cycle" | Strategic opportunities |

---

## ⏰ Automated Scheduling (Optional)

### **Enable Auto-Scans at 10 PM Daily**

**Terminal 1 - Django Server**:
```cmd
python manage.py runserver 0.0.0.0:8012
```

**Terminal 2 - Celery Worker**:
```cmd
celery -A TrendSurfer worker -l info --pool=solo
```

**Terminal 3 - Celery Beat Scheduler**:
```cmd
celery -A TrendSurfer beat -l info
```

---

## 📊 What You'll See

### **Statistics Dashboard (Top)**
- **8 Stat Cards**: Live counts for all agents
- **Agent Status Bar**: Shows all 8 agents online
- **Real-time Clock**: Asia/Dhaka timezone

### **8 Tabs Available**
1. **🌊 Trend Surfer** - Social media monitoring
2. **🚑 Tutorial Rescue** - Incomplete tutorial finder
3. **🎯 Solution Hunter** - StackOverflow problems
4. **🇧🇩 Market Dominator** - Bangladesh opportunities
5. **🏗️ Skyscraper** - Beat competitor content
6. **♻️ Maintenance** - Content refresh agent
7. **💥 Failure Lab** - Turn failures into content
8. **🧠 Strategic Intel** - Niche discovery (Tier 1-3)

---

## 🎯 First 5 Minutes Checklist

- [ ] Server running on port 8012 ✅
- [ ] Dashboard loads successfully ✅
- [ ] Statistics showing on top ✅
- [ ] Add OpenRouter API key
- [ ] Add 2-3 monitoring sources (Reddit/HN)
- [ ] Click "Scrape Now" to test
- [ ] Review discovered trends
- [ ] Check each agent tab

---

## 🔥 Quick Actions

### **Generate Content Right Now:**

1. **Find a Trend**:
   - Go to "Trend Surfer" tab
   - Click "Scrape Now"
   - Look for high scores (7+)

2. **Rescue a Tutorial**:
   - Go to "Tutorial Rescue" tab
   - Click "Scan for Abandonware"
   - Click "Rescue Series" on any result

3. **Solve a Problem**:
   - Go to "Solution Hunter" tab
   - Click "Scan StackOverflow"
   - Click "Start Lab" on high-priority items

4. **Dominate BD Market**:
   - Go to "Market Dominator" tab
   - Click "Scan Local Market"
   - Click "Generate (English+Bengali)"

---

## 🎨 UI Features to Try

### **Interactive Elements:**
- Hover over stat cards (they lift up!)
- Click agent tabs (smooth transitions)
- Dark mode toggle (footer)
- Real-time clock (navigation bar)
- Toast notifications (when actions complete)

### **Keyboard Shortcuts:**
- No page reloads needed (AJAX)
- Smooth scroll
- Auto-dismiss notifications (5 seconds)

---

## 📱 Access From Other Devices

Since server is on `0.0.0.0:8012` and IP `192.168.10.2` is whitelisted:

**From Phone/Tablet on Same Network:**
```
http://192.168.10.2:8012
```

**From This PC:**
```
http://localhost:8012
http://127.0.0.1:8012
http://192.168.10.2:8012
```

---

## ⚙️ Configuration Quick Ref

### **Add Monitoring Sources:**

**Reddit (Recommended)**:
- `networking`
- `sysadmin`
- `homelab`
- `django`
- `devops`
- `python`

**HackerNews**: Auto-configured

**Twitter/X**: Tech influencer handles

---

## 🐛 Common Issues

### **"No module named 'celery'"**
```cmd
pip install -r requirements.txt
```

### **"Port 8012 already in use"**
```cmd
# Use different port
python manage.py runserver 0.0.0.0:8013
```

### **"No trends appearing"**
1. Add monitoring sources first
2. Click "Scrape Now"
3. Wait 10-20 seconds
4. Refresh page

---

## 💡 Today's Quick Win

**5-Minute Content Discovery**:

1. Start server ✅
2. Add API key ✅
3. Add source: `networking` (Reddit) ✅
4. Click "Scrape Now" ✅
5. Pick trend with score ≥ 7 ✅
6. Write article! 📝

---

## 🎯 Tonight at 10 PM

All 6 agents will run automatically:
- ✅ 22:00 - TrendSurfer scans
- ✅ 22:05 - Tutorial Rescue scans
- ✅ 22:10 - Solution Hunter scans
- ✅ 22:15 - Market Dominator scans
- ✅ 22:20 - Content Refresh audits
- ✅ 22:25 - Strategic Niche explores

**Wake up tomorrow to fresh opportunities!**

---

## 📞 Need Help?

- Check `DEPLOYMENT_GUIDE.md` for full docs
- All errors show in dashboard
- Toast notifications guide you
- Statistics update in real-time

---

**🚀 You're All Set! Happy Hunting!**

**Dashboard**: http://192.168.10.2:8012
**Scheduled**: Daily 10:00 PM (UTC+6)
**Status**: ✅ All Systems Operational
