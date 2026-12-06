import csv
import subprocess
import sys

# 1. Auto-detect the repository to prevent 404 errors
try:
    REPO = subprocess.check_output(["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"], text=True).strip()
    print(f"✅ Connected to repository: {REPO}")
except subprocess.CalledProcessError:
    print("❌ Error: You are not in a GitHub repository folder, or you haven't run 'gh auth login'.")
    sys.exit(1)

# 2. Ensure Issues are enabled (Disabling Issues also disables the Milestones API)
print("Enabling Issues on the repository...")
subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{REPO}", "-f", "has_issues=true"], capture_output=True)

CSV_FILE = "qanun-var-issues.csv"
MILESTONES = {
    "G1-Day2": "Gate 1 - Day 2: KB & Skeleton",
    "G2-Day4": "Gate 2 - Day 4: F1 End-to-End",
    "G3-Day7": "Gate 3 - Day 7: All Features",
    "G4-Day9": "Gate 4 - Day 9: Evaluation",
    "G5-Day10": "Gate 5 - Day 10: Delivery"
}

# 3. Create Milestones
print("\nCreating Milestones...")
for key, title in MILESTONES.items():
    cmd = ["gh", "api", f"repos/{REPO}/milestones", "-X", "POST", "-f", f"title={title}"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ Created milestone: {title}")
    elif "already_exists" in result.stderr or "Validation Failed" in result.stderr:
        print(f"ℹ️ Milestone already exists: {title}")
    else:
        print(f"❌ Failed milestone {title} | {result.stderr}")

# 4. Create Issues
print("\nCreating Issues from CSV...")
with open(CSV_FILE, mode='r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        title = row.get('title', '').strip()
        if not title: continue
        
        body = row.get('body', '').strip()
        assignee = row.get('assignee', '').strip()
        labels = row.get('labels', '').strip()
        milestone = row.get('milestone', '').strip()

        cmd = ["gh", "issue", "create", "--repo", REPO, "--title", title, "--body", body]

        if labels:
            for lbl in labels.split(','):
                cmd.extend(["--label", lbl.strip()])

        if milestone in MILESTONES:
            cmd.extend(["--milestone", MILESTONES[milestone]])

        if assignee:
            if "@" in assignee:
                try:
                    user_json = subprocess.check_output(["gh", "api", f"search/users?q={assignee}+in:email", "--jq", ".items[0].login"], text=True).strip()
                    if user_json: cmd.extend(["--assignee", user_json])
                except Exception:
                    pass
            else:
                cmd.extend(["--assignee", assignee])

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Created issue: {title}")
        else:
            print(f"❌ Failed issue: {title} | Error: {result.stderr.strip()}")