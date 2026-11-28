"""Focused tests for database integrity, concurrency, pagination and safe migrations."""
import base64
import glob
import io
import json
import os
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
TEMP = tempfile.TemporaryDirectory()
os.chdir(TEMP.name)
os.environ["JOBFINDER_TEST_SQLITE"] = "1"
os.environ["FLASK_SECRET_KEY"] = "test-only-secret-key"

import db
db.DB = os.path.join(TEMP.name, "jobs.db")
import app


class DatabaseIntegrityTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        os.chdir(ROOT)
        TEMP.cleanup()

    def create_user(self, email):
        return db.create_user(email, "password123", email.split("@")[0])

    def test_foreign_keys_and_account_cascade(self):
        user_id = self.create_user("cascade@example.com")
        db.put(user_id, "location", "Dhaka")
        db.save_cv(user_id, "cv.pdf", b"%PDF-test", "test")
        db.reset_create(user_id, "hash", int(time.time()) + 600, int(time.time()))
        with db.conn() as c:
            c.execute("""INSERT INTO jobs(user_id,source,title,url,status)
                         VALUES(?,?,?,?,?)""",
                      (user_id, "test", "Job", "https://example.test/1", "saved"))
            self.assertEqual(c.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            c.execute("DELETE FROM users WHERE id=?", (user_id,))
            for table in ("profiles", "user_settings", "cvs", "password_resets", "jobs"):
                self.assertEqual(c.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=?", (user_id,)).fetchone()[0], 0)
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_password_reset_attempts_are_atomic_and_one_time(self):
        user_id = self.create_user("reset@example.com")
        now = int(time.time())
        db.reset_create(user_id, "expected-hash", now + 600, now)
        barrier = threading.Barrier(20)
        results = []

        def attempt():
            barrier.wait()
            results.append(db.complete_password_reset(user_id, "wrong-hash", "new-password", now))

        threads = [threading.Thread(target=attempt) for _ in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(results.count("invalid"), 5)
        self.assertEqual(results.count("locked"), 15)
        with db.conn() as c:
            self.assertEqual(c.execute("SELECT attempts FROM password_resets WHERE user_id=?", (user_id,)).fetchone()[0], 5)

        user_id = self.create_user("reset-once@example.com")
        db.reset_create(user_id, "expected-hash", now + 600, now)
        successes = []
        barrier = threading.Barrier(8)

        def complete():
            barrier.wait()
            successes.append(db.complete_password_reset(user_id, "expected-hash", "new-password", now))

        threads = [threading.Thread(target=complete) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(successes.count("ok"), 1)
        self.assertFalse(db.check_password(db.user_by_id(user_id), "password123"))
        self.assertTrue(db.check_password(db.user_by_id(user_id), "new-password"))

    def test_paginated_jobs_are_scoped_filtered_and_parameterized(self):
        user_id = self.create_user("pagination@example.com")
        other_id = self.create_user("other@example.com")
        with db.conn() as c:
            c.executemany("""INSERT INTO jobs(user_id,source,title,company,location,url,score,status)
                             VALUES(?,?,?,?,?,?,?,?)""",
                          [(user_id, "test", f"Marketing job {i}", "Company", "Dhaka",
                            f"https://example.test/{i}", i % 101, "new") for i in range(1005)])
            c.execute("""INSERT INTO jobs(user_id,source,title,company,location,url,score,status)
                         VALUES(?,?,?,?,?,?,?,?)""",
                      (other_id, "test", "Private job", "Company", "Dhaka", "https://example.test/private", 99, "new"))
        client = app.app.test_client()
        self.assertEqual(client.post("/api/auth/login", json={"email": "pagination@example.com",
                                                               "password": "password123"}).status_code, 200)

        first = client.get("/api/jobs?status=new&limit=100&offset=0").get_json()
        second = client.get("/api/jobs?status=new&limit=100&offset=100").get_json()
        third = client.get("/api/jobs?status=new&limit=100&offset=1000").get_json()
        self.assertEqual((first["total"], len(first["jobs"]), first["has_more"]), (1005, 100, True))
        self.assertEqual((len(second["jobs"]), second["has_more"]), (100, True))
        self.assertEqual((len(third["jobs"]), third["has_more"]), (5, False))
        self.assertTrue({row["id"] for row in first["jobs"]}.isdisjoint(
            {row["id"] for row in second["jobs"]} | {row["id"] for row in third["jobs"]}))
        injected = client.get("/api/jobs?status=new&limit=100&q=" + quote("' OR 1=1 --")).get_json()
        self.assertEqual(injected["total"], 0)
        self.assertEqual(client.get("/api/jobs?status=new%27%20OR%201%3D1--").status_code, 400)
        self.assertEqual(client.get("/api/jobs?status=new&limit=1000").status_code, 400)
        self.assertEqual(client.get("/api/jobs?status=new&limit=100&offset=0&source=test").get_json()["total"], 1005)
        with db.conn() as c:
            plan = " ".join(str(tuple(row)) for row in c.execute(
                "EXPLAIN QUERY PLAN SELECT * FROM jobs WHERE user_id=? AND status=? AND score>=? "
                "ORDER BY score DESC,found_at DESC,id DESC LIMIT ? OFFSET ?",
                (user_id, "new", 0, 100, 0)))
            self.assertIn("ix_jobs_user_status_score", plan)

    def test_unknown_settings_are_rejected(self):
        with self.assertRaises(KeyError):
            db.get(1, "email")
        with self.assertRaises(KeyError):
            db.put(1, "email", "attacker-controlled")

    def test_postgres_sql_adapter_preserves_parameterization_and_record_access(self):
        class FakeConnection:
            def __init__(self):
                self.statement = None
                self.params = None

            def execute(self, statement, params):
                self.statement, self.params = statement, params
                return "cursor"

        fake = FakeConnection()
        adapter = db.PostgresConnection(fake)
        adapter.execute("UPDATE jobs SET applied_at=datetime('now','localtime') WHERE id=?",
                        (10,))
        self.assertIn("to_char(CURRENT_TIMESTAMP", fake.statement)
        self.assertIn("WHERE id=%s", fake.statement)
        self.assertEqual(fake.params, (10,))
        adapter.execute("SELECT id FROM users WHERE email=:email", {"email": "person@example.com"})
        self.assertEqual(fake.statement, "SELECT id FROM users WHERE email=%(email)s")
        self.assertEqual(fake.params, {"email": "person@example.com"})
        record = db.Record((("id", 7), ("email", "person@example.com")))
        self.assertEqual((record["id"], record[0]), (7, 7))

    def test_postgres_row_factory_handles_statements_without_result_columns(self):
        class Column:
            def __init__(self, name):
                self.name = name

        class Cursor:
            description = None

        cursor = Cursor()
        make_record = db._record_factory(cursor)
        cursor.description = (Column("id"), Column("email"))
        row = make_record((12, "person@example.com"))
        self.assertEqual(row["id"], 12)
        self.assertEqual(row[0], 12)
        self.assertEqual(row["email"], "person@example.com")

    def test_health_and_avatar_data_use_database(self):
        user_id = self.create_user("avatar@example.com")
        client = app.app.test_client()
        self.assertEqual(client.get("/health").status_code, 200)
        self.assertEqual(client.post("/api/auth/login", json={"email": "avatar@example.com",
                                                               "password": "password123"}).status_code, 200)
        image = b"\xff\xd8\xffvalid-test-image"
        response = client.post("/api/profile/avatar", data={
            "avatar": (io.BytesIO(image), "profile.jpg")
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.avatar_file(user_id), image)
        fetched = client.get("/api/profile/avatar")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.data, image)
        self.assertEqual(client.post("/api/profile/avatar/remove").status_code, 200)
        self.assertIsNone(db.avatar_file(user_id))

    def test_constraints_reject_orphans_duplicates_and_invalid_values(self):
        user_id = self.create_user("constraints@example.com")
        with db.conn() as c:
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO user_settings(user_id,k,v) VALUES(?,?,?)",
                          (999999, "location", "nowhere"))
            c.execute("""INSERT INTO jobs(user_id,source,title,url,status)
                         VALUES(?,?,?,?,?)""",
                      (user_id, "test", "Job", "https://example.test/unique", "new"))
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("""INSERT INTO jobs(user_id,source,title,url,status)
                             VALUES(?,?,?,?,?)""",
                          (user_id, "test", "Duplicate", "https://example.test/unique", "new"))
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("""INSERT INTO jobs(user_id,source,title,url,status)
                             VALUES(?,?,?,?,?)""",
                          (user_id, "test", "Invalid status", "https://example.test/invalid", "pending"))
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO cvs(user_id,filename,size) VALUES(?,?,?)",
                          (user_id, "invalid.pdf", -1))
        with self.assertRaises(sqlite3.IntegrityError):
            db.create_user("CONSTRAINTS@example.com", "password123", "Duplicate")

    def test_orphaned_legacy_rows_are_backed_up_archived_and_constrained(self):
        old_db = os.path.join(TEMP.name, "legacy.db")
        c = sqlite3.connect(old_db)
        c.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE COLLATE NOCASE NOT NULL,
                pw_hash TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,last_login TEXT);
            CREATE TABLE profiles(user_id INTEGER PRIMARY KEY,full_name TEXT DEFAULT '',phone TEXT DEFAULT '',
                location TEXT DEFAULT '',headline TEXT DEFAULT '',summary TEXT DEFAULT '',education TEXT DEFAULT '',
                experience TEXT DEFAULT '',linkedin TEXT DEFAULT '',github TEXT DEFAULT '',website TEXT DEFAULT '',
                updated_at TEXT,avatar TEXT DEFAULT '',avatar_v TEXT DEFAULT '');
            CREATE TABLE user_settings(user_id INTEGER,k TEXT,v TEXT,PRIMARY KEY(user_id,k));
            CREATE TABLE settings(k TEXT PRIMARY KEY,v TEXT);
            CREATE TABLE cvs(user_id INTEGER PRIMARY KEY,filename TEXT,data BLOB,text TEXT DEFAULT '',
                size INTEGER DEFAULT 0,uploaded_at TEXT);
            CREATE TABLE password_resets(id INTEGER PRIMARY KEY,user_id INTEGER,code_hash TEXT,expires_at INTEGER,
                attempts INTEGER DEFAULT 0,created_at INTEGER);
            CREATE TABLE jobs(id INTEGER PRIMARY KEY,user_id INTEGER,source TEXT,title TEXT,company TEXT,
                location TEXT,deadline TEXT,posted TEXT DEFAULT '',url TEXT,snippet TEXT,score INTEGER DEFAULT 0,
                status TEXT DEFAULT 'new',applied_at TEXT,found_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id,url));
            CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);
            INSERT INTO users(id,email,pw_hash) VALUES(1,'owner@example.com','hash');
            INSERT INTO profiles(user_id,full_name) VALUES(1,'Owner');
            INSERT INTO profiles(user_id,full_name) VALUES(99,'Unlinked profile');
            INSERT INTO user_settings(user_id,k,v) VALUES(1,'location','"Dhaka"');
            INSERT INTO user_settings(user_id,k,v) VALUES(99,'location','"Unknown"');
            INSERT INTO cvs(user_id,filename,data,size) VALUES(99,'orphan.pdf',X'255044462D',5);
            INSERT INTO password_resets(id,user_id,code_hash,expires_at,attempts,created_at)
                VALUES(1,99,'hash',9999999999,0,1);
            INSERT INTO jobs(id,user_id,source,title,url,status) VALUES(1,1,'test','Owned','https://owned','saved');
            INSERT INTO jobs(id,user_id,source,title,url,status) VALUES(2,99,'test','Unlinked','https://orphan','saved');
            INSERT INTO meta(k,v) VALUES('legacy_titles_cleared','1');
        """)
        c.close()
        previous_db = db.DB
        try:
            db.DB = old_db
            db.init()
            with db.conn() as migrated:
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM orphaned_rows").fetchone()[0], 5)
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM profiles").fetchone()[0], 1)
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM user_settings").fetchone()[0], 1)
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM jobs").fetchone()[0], 1)
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM cvs").fetchone()[0], 0)
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM password_resets").fetchone()[0], 0)
                self.assertEqual(migrated.execute("PRAGMA foreign_key_check").fetchall(), [])
                payload = json.loads(migrated.execute(
                    "SELECT payload FROM orphaned_rows WHERE source_table='cvs'").fetchone()[0])
                self.assertEqual(payload["data"], {"__bytes_base64__": base64.b64encode(b"%PDF-").decode("ascii")})
            self.assertTrue(glob.glob(old_db + ".pre-integrity-*.bak"))
            db.init()
            with db.conn() as migrated:
                self.assertEqual(migrated.execute("SELECT COUNT(*) FROM orphaned_rows").fetchone()[0], 5)
        finally:
            db.DB = previous_db


if __name__ == "__main__":
    unittest.main(verbosity=2)
