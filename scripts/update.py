"""Public GitHub metadata collector. No third-party dependencies or code execution."""
import datetime as dt
import json, math, os, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree
from email.utils import format_datetime

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site/data"
DB = DATA / "database.json"
CATEGORIES = {
    "AI": ["ai-agent", "local-ai", "llm"],
    "Gemini API": ["gemini-api", "google-gemini"],
    "Google Apps Script": ["google-apps-script", "appsscript"],
    "Automation": ["workflow-automation", "task-scheduler"],
    "Plant Breeding": ["plant-breeding", "crop-breeding"],
    "Phenotyping": ["plant-phenotyping", "phenotyping"],
    "Genomic Selection": ["genomic-selection", "genomic-prediction", "gwas"],
    "HPC": ["high-performance-computing", "slurm", "hpc"],
    "Data Analysis": ["data-analysis", "statistical-analysis", "data-visualization"],
}
USES = {
    "AI":"ประเมิน AI agent หรือโมเดลสำหรับสรุปข้อมูลและช่วยงานวิจัย",
    "Gemini API":"ทดลองเชื่อม AI กับข้อมูลสาธารณะและระบบอัตโนมัติ",
    "Google Apps Script":"นำแนวคิดไปพัฒนา Google Sheets และระบบจัดการการทดลอง",
    "Automation":"ลดงานซ้ำ เช่น การรวบรวมผลและตรวจสอบข้อมูล",
    "Plant Breeding":"ศึกษาเครื่องมือจัดการ germplasm และการคัดเลือกสายพันธุ์",
    "Phenotyping":"ทดลองประเมินภาพผล ใบ และลักษณะพืชด้วยข้อมูลทดสอบ",
    "Genomic Selection":"ศึกษา workflow สำหรับ SNP, genomic prediction และการคัดเลือก",
    "HPC":"ศึกษาแนวทางประมวลผลขนาดใหญ่และระบบคิว",
    "Data Analysis":"ทดลองวิเคราะห์ผลการทดลองและพัฒนา dashboard",
}
NOW = dt.datetime.now(dt.timezone.utc)
def iso(t): return t.isoformat().replace("+00:00", "Z")
def parse(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
def request(path, params=None):
    url = "https://api.github.com" + path
    if params: url += "?" + urllib.parse.urlencode(params)
    headers = {"Accept":"application/vnd.github+json","User-Agent":"GitHub-Technology-Intelligence","X-GitHub-Api-Version":"2022-11-28"}
    token = os.getenv("GH_TOKEN")
    if token: headers["Authorization"] = "Bearer " + token
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=25) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code == 404: raise
            if exc.code not in (403,429,500,502,503,504) or attempt == 2: raise
            wait = min(60, int(exc.headers.get("Retry-After") or 2**(attempt+1)))
            time.sleep(wait)
        except (OSError, ValueError):
            if attempt == 2: raise
            time.sleep(2**(attempt+1))

def score(repo, categories, is_release):
    # Transparent heuristic, not a quality or security audit.
    stars = max(0, int(repo.get("stargazers_count",0)))
    return min(100, 35 + min(30, round(10*math.log10(stars+1))) +
               (10 if (repo.get("license") or {}).get("spdx_id","NOASSERTION")!="NOASSERTION" else 0) +
               (10 if is_release else 0) + min(15, 5*len(categories)))

def entry(repo, cats, release=None):
    is_rel = release is not None
    stamp = release["published_at"] if is_rel else repo["created_at"]
    return {"id": ("release:"+str(release["id"])) if is_rel else "repo:"+str(repo["id"]),
      "repo":repo["full_name"],"repoId":repo["id"],"owner":repo["owner"]["login"],
      "url":repo["html_url"],"description":(repo.get("description") or "")[:500],
      "eventUrl":release["html_url"] if is_rel else repo["html_url"],
      "title":(release.get("name") or release["tag_name"])[:180] if is_rel else repo["name"],
      "type":"release" if is_rel else "repository","tag":release["tag_name"] if is_rel else None,
      "date":stamp,"createdAt":repo["created_at"],"updatedAt":repo["updated_at"],
      "firstSeen":iso(NOW),"categories":sorted(cats),"stars":repo.get("stargazers_count",0),
      "forks":repo.get("forks_count",0),"language":repo.get("language") or "Unknown",
      "license":(repo.get("license") or {}).get("spdx_id","Unknown"),
      "score":score(repo,cats,is_rel),"useCases":[USES[c] for c in sorted(cats)],
      "releaseNotes":(release.get("body") or "")[:800] if is_rel else "",
      "caution":"คะแนนอิง metadata เท่านั้น ตรวจสอบ README, license, dependencies และโค้ดก่อนใช้จริง"}

def merge_event(events, item):
    old=events.get(item["id"])
    if old:
        old["categories"]=sorted(set(old["categories"]) | set(item["categories"]))
        old["useCases"]=[USES[c] for c in old["categories"]]
        return False
    events[item["id"]]=item
    return True

def write_rss(items, base):
    rss=Element("rss",version="2.0"); channel=SubElement(rss,"channel")
    for k,v in {"title":"GitHub Technology Intelligence","link":base,"description":"New public GitHub repositories and releases"}.items(): SubElement(channel,k).text=v
    for item in items[:100]:
        row=SubElement(channel,"item")
        for k,v in {"title":item["repo"]+" — "+item["title"],"link":item["eventUrl"],"description":item["description"],"pubDate":format_datetime(parse(item["date"]))}.items(): SubElement(row,k).text=v
        SubElement(row,"guid",isPermaLink="false").text=item["id"]
    ElementTree(rss).write(ROOT/"site/rss.xml",encoding="utf-8",xml_declaration=True)

def main():
    DATA.mkdir(parents=True,exist_ok=True)
    db=json.loads(DB.read_text()) if DB.exists() else {"items":[],"log":[]}
    since=max(NOW-dt.timedelta(days=30),parse(db["lastSuccessfulAt"])-dt.timedelta(hours=48)) if db.get("lastSuccessfulAt") else NOW-dt.timedelta(days=7)
    events={x["id"]:x for x in db.get("items",[])}
    candidates={}; errors=[]; added=0; checked=0
    for cat, terms in CATEGORIES.items():
        for term in terms:
            q=f'{term} in:name,description,topics is:public fork:false archived:false pushed:>={since.date()}'
            try:
                result=request("/search/repositories",{"q":q,"sort":"updated","order":"desc","per_page":50})
                if result.get("incomplete_results") or result.get("total_count",0)>50: errors.append(cat+": search capped or incomplete")
                for repo in result.get("items",[]):
                    if repo.get("private") or repo.get("visibility","public")!="public": continue
                    key=repo["id"]
                    if key not in candidates: candidates[key]=(repo,set())
                    candidates[key][1].add(cat)
            except Exception as e:
                errors.append(f"{cat}: search {type(e).__name__}")
            time.sleep(2.2)
    prioritized=sorted(candidates.values(),key=lambda x:x[0]["pushed_at"],reverse=True)
    # New repo events from all search results; releases inspected for up to 180 recent candidates.
    for repo,cats in prioritized:
        if parse(repo["created_at"])>=since:
            added+=merge_event(events,entry(repo,cats))
    if len(prioritized)>180: errors.append("Release scan capped at 180 repositories")
    for repo,cats in prioritized[:180]:
        try:
            releases=request("/repos/"+urllib.parse.quote(repo["full_name"],safe="/")+"/releases",{"per_page":20})
            checked+=1
            if len(releases)==20 and releases[-1].get("published_at") and parse(releases[-1]["published_at"])>=since:
                errors.append(repo["full_name"]+": release scan capped")
            for rel in releases:
                if not rel.get("draft") and rel.get("published_at") and parse(rel["published_at"])>=since:
                    added+=merge_event(events,entry(repo,cats,rel))
        except Exception as e:
            errors.append(f"{repo['full_name']}: releases {type(e).__name__}")
    status="partial" if errors else "success"
    db.update({"schemaVersion":1,"lastAttemptAt":iso(NOW),"status":status,"categories":list(CATEGORIES),
               "items":sorted(events.values(),key=lambda x:x["date"],reverse=True),
               "log":([{"at":iso(NOW),"status":status,"added":added,"candidates":len(candidates),"releasesChecked":checked,"notes":errors[:30]}]+db.get("log",[]))[:100]})
    # Capped coverage is disclosed; advance checkpoint if searches executed and at least some candidates checked.
    actual_errors=[x for x in errors if "capped" not in x]
    if not actual_errors: db["lastSuccessfulAt"]=iso(NOW)
    temp=DB.with_suffix(".tmp"); temp.write_text(json.dumps(db,ensure_ascii=False,indent=2)+"\n"); temp.replace(DB)
    write_rss(db["items"],"https://suksanfongfon.github.io/github-technology-intelligence/")
    print(f"{status}: {added} new events; {len(candidates)} candidates; {checked} release scans; {len(errors)} limitations")
if __name__=="__main__": main()
