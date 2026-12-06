"""Stamps the release version and GitHub repo name into the program before it is built."""
import re
import sys

version, repo = sys.argv[1], sys.argv[2]
path = "MechanicShopManager.py"
text = open(path, encoding="utf-8").read()
text, n1 = re.subn(r'^APP_VERSION = ".*"', 'APP_VERSION = "%s"' % version, text, flags=re.M)
text, n2 = re.subn(r'^GITHUB_REPO = ".*?"', 'GITHUB_REPO = "%s"' % repo, text, flags=re.M)
assert n1 == 1 and n2 == 1, "version/repo lines not found"
open(path, "w", encoding="utf-8").write(text)
print("Stamped version", version, "repo", repo)
