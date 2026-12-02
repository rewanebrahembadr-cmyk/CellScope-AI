"""Configure a linked Vercel project without changing its production branch."""

import argparse
import json
import os
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

SETTINGS = {
    "framework": "nextjs",
    "rootDirectory": "platform/web",
    "sourceFilesOutsideRootDirectory": True,
    "installCommand": "npm ci",
    "buildCommand": "npm run build",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.apply:
        print(json.dumps(SETTINGS, indent=2))
        return
    token, project = os.getenv("VERCEL_TOKEN"), os.getenv("VERCEL_PROJECT_ID")
    if not token or not project:
        parser.error("Set VERCEL_TOKEN and VERCEL_PROJECT_ID through the private environment.")
    team = os.getenv("VERCEL_TEAM_ID")
    url = f"https://api.vercel.com/v9/projects/{quote(project, safe='')}"
    if team:
        url += "?" + urlencode({"teamId": team})
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        before = json.load(response)
    with urlopen(Request(url, headers=headers, data=json.dumps(SETTINGS).encode(), method="PATCH"),
                 timeout=20) as response:
        after = json.load(response)
    if any(after.get(key) != value for key, value in SETTINGS.items()):
        raise SystemExit("Vercel did not confirm every requested project setting.")
    if (before.get("link") or {}).get("productionBranch") != (after.get("link") or {}).get("productionBranch"):
        raise SystemExit("The project's production branch changed during configuration.")
    print("Confirmed Vercel settings for a Preview deployment. Production branch was preserved.")


if __name__ == "__main__":
    main()
