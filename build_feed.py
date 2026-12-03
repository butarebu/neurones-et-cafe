"""Construit feed.xml pour le podcast Neurones & Café.

Usage : python3 -I build_feed.py <dossier_du_depot> <url_de_base>
Le dépôt contient episodes.json (liste d'épisodes) et episodes/<fichier>.mp3.
episodes.json : [{"file": "2026-12-03.mp3", "title": "...", "summary": "...", "date": "2026-12-03"}]
"""
import json, os, subprocess, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

repo, base = sys.argv[1], sys.argv[2].rstrip("/")
eps = json.load(open(os.path.join(repo, "episodes.json"), encoding="utf-8"))

# Les épisodes de veille quotidienne (fichiers AAAA-MM-JJ.mp3) sont supprimés
# au bout de 7 jours ; les épisodes du cours (cours-XX.mp3) sont conservés.
KEEP_DAYS = 7
today = datetime.now(timezone.utc).date()
kept = []
for e in eps:
    is_daily = not e["file"].startswith("cours-")
    age = (today - datetime.fromisoformat(e["date"]).date()).days
    if is_daily and age >= KEEP_DAYS:
        path = os.path.join(repo, "episodes", e["file"])
        if os.path.exists(path):
            os.remove(path)
        print(f"supprimé : {e['file']} ({age} jours)")
    else:
        kept.append(e)
if len(kept) != len(eps):
    json.dump(kept, open(os.path.join(repo, "episodes.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
eps = kept
eps.sort(key=lambda e: e.get("published", e["date"] + "T08:00:00"), reverse=True)

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    s = int(float(out.strip() or 0))
    return f"{s // 60}:{s % 60:02d}"

items = []
for e in eps:
    path = os.path.join(repo, "episodes", e["file"])
    d = datetime.fromisoformat(e.get("published", e["date"] + "T08:00:00")).replace(tzinfo=timezone.utc)
    url = f"{base}/episodes/{e['file']}"
    items.append(f"""    <item>
      <title>{escape(e['title'])}</title>
      <description>{escape(e['summary'])}</description>
      <itunes:summary>{escape(e['summary'])}</itunes:summary>
      <enclosure url="{url}" length="{os.path.getsize(path)}" type="audio/mpeg"/>
      <guid isPermaLink="false">neurones-et-cafe-{os.path.splitext(e["file"])[0]}</guid>
      <pubDate>{format_datetime(d)}</pubDate>
      <itunes:duration>{duration(path)}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>""")

feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Neurones &amp; Café</title>
    <link>{base}/</link>
    <atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>fr-fr</language>
    <description>La veille IA du matin : Google Gemini et Workspace d'abord, les concurrents ensuite, un terme du jour et un angle gouvernance. Podcast privé.</description>
    <itunes:subtitle>La veille IA du matin</itunes:subtitle>
    <itunes:author>Neurones &amp; Café</itunes:author>
    <itunes:image href="{base}/cover.jpg"/>
    <image><url>{base}/cover.jpg</url><title>Neurones &amp; Café</title><link>{base}/</link></image>
    <itunes:category text="Technology"/>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
{chr(10).join(items)}
  </channel>
</rss>
"""
open(os.path.join(repo, "feed.xml"), "w", encoding="utf-8").write(feed)
print(f"feed.xml : {len(items)} épisode(s)")
