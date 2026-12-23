import os
os.chdir('C:\\Users\\User\\OneDrive\\Desktop\\gk_crm_apk\\backend')
os.environ['DATABASE_URL'] = 'postgresql://neodb_owner:npg_dNxQGK2RgM0u@ep-young-mouse-b54xme96-pooler.c-7.us-east-2.aws.neon.tech/neodb?sslmode=require&channel_binding=require'
os.environ['REDIS_URL'] = 'redis://default:gQAAAAAAASJ3AAIgcDIwMzMwZjcxYTFhNzA0ZTdiYWU1NzA2ZDlkZjJjMTA4ZA@enhanced-muskox-74359.upstash.io:6379'
from app import create_app
app = create_app()
print('OK Backend configured successfully with Neon + Upstash Redis')