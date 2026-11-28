"""Check your email settings:  python send_test_mail.py you@example.com"""
import sys, mailer

if len(sys.argv) < 2:
    sys.exit("Usage: python send_test_mail.py you@example.com")
if not mailer.configured():
    sys.exit("Email is not set up. Copy mail_config.example.json to mail_config.json and fill it in (see README).")
try:
    mailer.send(sys.argv[1], "Job Finder test", "If you can read this, Job Finder can send you email.")
    print("Sent. Check the inbox (and the spam folder) of", sys.argv[1])
except Exception as e:
    sys.exit(f"Could not send: {e}")
