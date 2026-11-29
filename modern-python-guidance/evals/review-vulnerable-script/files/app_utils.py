import hashlib
import os
import pickle
import sqlite3

import requests
import yaml

API_TOKEN = "FAKE-TOKEN-FOR-EVAL-0000"
UPLOADS = "/srv/uploads"


def load_session(blob):
    return pickle.loads(blob)


def load_config(text):
    return yaml.load(text)


def hash_password(pw):
    return hashlib.md5(pw.encode()).hexdigest()


def find_user(conn, name):
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE name = '%s'" % name)
    return cur.fetchall()


def read_upload(filename):
    with open(os.path.join(UPLOADS, filename)) as f:
        return f.read()


def fetch(url):
    return requests.get(url, verify=False).text
