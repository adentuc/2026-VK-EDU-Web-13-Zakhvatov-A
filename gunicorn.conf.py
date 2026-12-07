import os

bind = os.environ.get('GUNICORN_BIND', '127.0.0.1:8000')
workers = 2
wsgi_app = 'application.wsgi:application'
accesslog = None
errorlog = '-'
control_socket_disable = True
