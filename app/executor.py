import schedule
import time
import db
from datetime import datetime as dt
import requests

def codex(job):
    raise RuntimeError("External execution removed from this snapshot")

def email(*args):
    raise RuntimeError("Mail delivery removed from this snapshot")

def result(response , upload_id , job_id):
    error = response['error']
    user_email = db.get_email(upload_id)

    if len(error):
        email(user_email ,'galamba - error' , error)
        db.execute_fail(upload_id)
        print("error dashata")
    else:
        output = response["output"]
        email(user_email  , 'galamba - ok', output)






def job():
    print(dt.now())
    print(' ==> ')
    jobs = db.get_undone_jobs()
    if len(jobs):
        print(f'Doing {len(jobs)} jobs')
        for i in jobs.itertuples():
            _ , _id , upload , job , status = i
            response = codex(job)
            result(response , upload , job)
            output = response["output"]
            db.job_executed(_id , output)
            print('done')


    else:
        print('No Job')











job()
