import rmq
import db
import sss
import time

def make_job(code , inp , lang):
    return f"code={code}&language={lang}&input={inp}"


def recv(ch, method, properties, body):
        upload_id = int(body.decode())
        print('recv_file : ', upload_id)
        email = db.get_email(upload_id)
        lang , inp = db.get_lang_input(upload_id)
        code = sss.read_file(str(upload_id))
        code = code.decode()
        job = make_job(code , inp , lang)
        job_id = db.get_new_job_id()
        db.add_job(upload_id , job)
        print(job_id , email ,  )
        db.add_result(
            email=email,
            job=job_id,
            output="",
            status="in progress",

        )
        print('done')




print("let's go")
rmq.sub(recv)
