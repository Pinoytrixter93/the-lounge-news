"""Post the owner-approved exact LNGE poster only on alternate Tuesdays."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request
import urllib.error
from zoneinfo import ZoneInfo

GUILD = "1484725499845541890"
CHANNEL = "1484725501145911338"
ANCHOR = dt.date(2026, 12, 29)
IMAGE = Path("assets/lnge-server-tag-mushroom.png")
SHA256 = "6a099fe527bd5bb12f7bb9a05ed9e17b33c776781d6b16cf22d1db964dec2c4f"
FILENAME = "The-Lounge-LNGE-Mushroom-Server-Tag.png"
event = os.environ.get("GITHUB_EVENT_NAME", "")
now = dt.datetime.now(ZoneInfo("America/New_York"))
date = now.date()
days = (date - ANCHOR).days
if event == "schedule":
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        print("SKIPPED: reruns do not send.")
        sys.exit(0)
    if days < 0 or days % 14 != 0 or now.hour < 19:
        print("SKIPPED: not an eligible Tuesday evening.")
        sys.exit(0)
elif event != "push":
    sys.exit("Unsupported trigger; no message sent.")

if hashlib.sha256(IMAGE.read_bytes()).hexdigest() != SHA256:
    sys.exit("Poster verification failed; no message sent.")
print("Exact poster SHA256 verified.", flush=True)
token = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
if not token:
    sys.exit("Missing existing bot credential; no message sent.")

def get(path):
    request = urllib.request.Request(
        "https://discord.com/api/v10" + path,
        headers={"Authorization": "Bot " + token, "User-Agent": "TheLoungeNews/1.1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        sys.exit("Discord GET failed: HTTP %d on %s; no message sent." % (exc.code, path))
    except urllib.error.URLError:
        sys.exit("Discord connection failed; no message sent.")

channel = get("/channels/" + CHANNEL)
# The owner-provided #general channel ID is authoritative; Discord names may use emojis.
if str(channel.get("guild_id")) != GUILD:
    sys.exit("Destination guild mismatch; no message sent.")
if str(channel.get("id")) != CHANNEL:
    sys.exit("Destination channel ID mismatch; no message sent.")
if channel.get("type") not in (0,5):
    sys.exit("Destination is not a text or announcement channel; no message sent.")
bot = get("/users/@me")
if not bot.get("bot"):
    sys.exit("Credential is not a bot; no message sent.")
bot_id = str(bot["id"])
member = get("/guilds/" + GUILD + "/members/" + bot_id)
role_ids = set(map(str, member["roles"]))
roles = get("/guilds/" + GUILD + "/roles")
permissions = 0
for role in roles:
    if str(role["id"]) == GUILD or str(role["id"]) in role_ids:
        permissions |= int(role["permissions"])
if not permissions & (1 << 3):
    overwrites = channel.get("permission_overwrites", [])
    def apply(deny, allow):
        global permissions
        permissions = (permissions & ~deny) | allow
    for ow in overwrites:
        if ow["type"] == 0 and str(ow["id"]) == GUILD:
            apply(int(ow["deny"]), int(ow["allow"]))
    deny = allow = 0
    for ow in overwrites:
        if ow["type"] == 0 and str(ow["id"]) in role_ids:
            deny |= int(ow["deny"])
            allow |= int(ow["allow"])
    apply(deny, allow)
    for ow in overwrites:
        if ow["type"] == 1 and str(ow["id"]) == bot_id:
            apply(int(ow["deny"]), int(ow["allow"]))
    for label, bit in (("View Channel", 10), ("Send Messages", 11), ("Attach Files", 15)):
        if not permissions & (1 << bit):
            sys.exit("Existing bot lacks " + label + " in #general; no message sent.")
print("Verified #general, bot identity, View Channel, Send Messages and Attach Files.", flush=True)
if event == "push":
    print("VALIDATION PASSED: no Discord message sent.", flush=True)
    sys.exit(0)

payload = json.dumps({
    "content": "🍄 Represent The Lounge with our LNGE server tag!",
    "allowed_mentions": {"parse": []},
    "nonce": "lnge-" + date.isoformat(),
    "enforce_nonce": True,
})
# Send exactly once. Do not retry an uncertain result.
result = subprocess.run([
    "curl", "-sS", "--max-time", "30", "-o", "/tmp/lnge_response.json",
    "-w", "%{http_code}", "-H", "Authorization: Bot " + token,
    "-F", "payload_json=" + payload,
    "-F", "files[0]=@" + str(IMAGE) + ";filename=" + FILENAME + ";type=image/png",
    "https://discord.com/api/v10/channels/" + CHANNEL + "/messages",
], capture_output=True, text=True)
if result.returncode or not result.stdout.startswith("2"):
    sys.exit("Post not confirmed; no automatic retry. HTTP status: " + result.stdout)
response = json.loads(Path("/tmp/lnge_response.json").read_text())
attachments = response.get("attachments", [])
if (str(response.get("channel_id")) != CHANNEL or not response.get("id") or
    len(attachments) != 1 or attachments[0].get("filename") != FILENAME or
    int(attachments[0].get("size", -1)) != IMAGE.stat().st_size):
    sys.exit("Discord receipt did not match exact attachment; no automatic retry.")
print("LNGE POST DELIVERED: " + date.isoformat() + " message=" + str(response["id"]), flush=True)
