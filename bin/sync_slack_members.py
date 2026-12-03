#!/usr/bin/env python3
"""Add the members of a Slack channel to the crown map access list (Firestore members/).

Reads the channel's members and their emails with a Slack user token that has
channels:read (or groups:read), users:read and users:read.email, skips bots,
deactivated accounts and addresses whose domain is already in domains/, and
prints what it would add. With --write it creates members/<email> for each,
using Application Default Credentials for the Firebase project
(gcloud auth application-default login). Existing members are left as they are.
Emails are never written to the repo or printed in full.

    SLACK_TOKEN=xoxp-... uv run --with google-cloud-firestore bin/sync_slack_members.py C0AUAN7M0P3 [--write]
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

PROJECT = "bci-dashboard-48345"


def slack(method, token, **params):
    req = urllib.request.Request(f"https://slack.com/api/{method}?{urllib.parse.urlencode(params)}",
                                 headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if not body.get("ok"):
        sys.exit(f"Slack {method}: {body.get('error')} (needed scopes: {body.get('needed', '-')})")
    return body


def channel_emails(channel, token):
    ids, cursor = set(), ""
    while True:
        b = slack("conversations.members", token, channel=channel, limit=1000, cursor=cursor)
        ids |= set(b["members"])
        cursor = b.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    emails, cursor = set(), ""
    while True:
        b = slack("users.list", token, limit=1000, cursor=cursor)
        for u in b["members"]:
            email = u.get("profile", {}).get("email")
            if u["id"] in ids and email and not (u.get("is_bot") or u.get("deleted")):
                emails.add(email.strip().lower())
        cursor = b.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    return emails


def mask(email):
    name, _, domain = email.partition("@")
    return f"{name[:2]}***@{domain}"


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("channel", help="Slack channel id, e.g. C0AUAN7M0P3")
    p.add_argument("--write", action="store_true", help="create the members/ documents (default: dry run)")
    a = p.parse_args()
    token = os.environ.get("SLACK_TOKEN") or sys.exit("Set SLACK_TOKEN to a Slack user token.")
    from google.cloud import firestore

    db = firestore.Client(project=PROJECT)
    domains = {d.id for d in db.collection("domains").stream()}
    members = {d.id for d in db.collection("members").stream()}
    new = sorted(e for e in channel_emails(a.channel, token) if e.split("@")[1] not in domains and e not in members)
    for e in new:
        print(("add " if a.write else "would add ") + mask(e))
        if a.write:
            db.collection("members").document(e).set({"source": "slack", "at": firestore.SERVER_TIMESTAMP})
    print(f"{len(new)} new, {'written' if a.write else 'dry run, pass --write to add'}")


if __name__ == "__main__":
    main()
