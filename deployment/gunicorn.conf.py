# Gunicorn settings for the live server.
# Start with:  gunicorn -c deployment/gunicorn.conf.py config.wsgi:application
#
# Why these values: the site went unresponsive when every worker was stuck
# waiting on the rate API. Threads let one worker serve other visitors while a
# request waits, and the timeout kills a stuck worker instead of hanging forever.
import multiprocessing
import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:8000")
workers = int(os.getenv("GUNICORN_WORKERS", min(multiprocessing.cpu_count() * 2 + 1, 5)))
worker_class = "gthread"
threads = int(os.getenv("GUNICORN_THREADS", 4))
timeout = 30
graceful_timeout = 20
keepalive = 5
max_requests = 2000          # recycle workers so memory leaks can't build up
max_requests_jitter = 200
accesslog = "-"
errorlog = "-"
