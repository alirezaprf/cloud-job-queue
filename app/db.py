import psycopg2
import pandas as pd


import os
conn = psycopg2.connect(os.environ["DATABASE_URL"])

query_sql = 'SELECT VERSION()'

cur = conn.cursor()
cur.execute(query_sql)
cur.fetchone()[0]


def ex(q):
    cur.execute(q)
    conn.commit()


def create_uploads():
    q = '''
    CREATE TABLE uploads(
        id SERIAL PRIMARY KEY,
        email varchar(50),
        inputs varchar(1000) ,
        language varchar(10) ,
        enable boolean
    )
    '''
    cur.execute(q)
    conn.commit()


def create_jobs():
    q = '''
    CREATE TABLE jobs(
        id SERIAL PRIMARY KEY,
        upload INT,
        job varchar(1000) ,
        status varchar(10) ,
        CONSTRAINT fk_upload
          FOREIGN KEY(upload)
	          REFERENCES uploads(id)
    )
    '''
    cur.execute(q)
    conn.commit()


def create_results():
    q = '''
    CREATE TABLE results(
        id SERIAL PRIMARY KEY,
        email varchar(100),
        job INT,
        output varchar(1000) ,
        status varchar(100) ,
        excecution_date timestamp,
        CONSTRAINT fk_job
          FOREIGN KEY(job)
	          REFERENCES jobs(id)

    );
    '''
    cur.execute(q)
    conn.commit()


def rollback():
    conn.rollback()


def create_tables():
    create_uploads()
    create_jobs()
    create_results()


def get_undone_jobs():
    q = """
    SELECT * FROM jobs WHERE status = 'none'
    """
    cur.execute(q)
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=colnames)


def get_email(upload_id):
    q = f"""
    SELECT email FROM uploads WHERE id = {upload_id}
    """
    cur.execute(q)
    return cur.fetchone()[0]


def execute_fail(upload_id):
    q = f"""
    UPDATE uploads SET enable = false WHERE id = {upload_id}
    """
    cur.execute(q)
    conn.commit()


def job_executed(job_id , output):
    q = f"""
    UPDATE jobs SET status = 'executed' WHERE id = {job_id}
    """
    ex(q)

    q = f"""
    UPDATE results SET status = 'done' ,excecution_date = CURRENT_TIMESTAMP , output = '{output}'  WHERE job = {job_id}
    """
    ex(q)



def get_upload_enable(upload_id):
    q = f"""
    SELECT enable FROM uploads WHERE id = {upload_id}
    """
    ex(q)
    return bool(cur.fetchone()[0])


def get_lang_input(upload_id):
    q = f"""
    SELECT language , inputs FROM uploads WHERE id = {upload_id}
    """
    ex(q)
    return cur.fetchone()


def add_job(upload_id, job):
    q = f"""
    INSERT INTO jobs(upload,job,status) VALUES (%s , %s , %s );
    """
    cur.execute(q, (upload_id, job, 'none'))
    conn.commit()

def add_result(email,job,output,status):
    q = f"""
    INSERT INTO results(email,job,output,status,excecution_date) VALUES (%s , %s , %s ,%s , CURRENT_TIMESTAMP );
    """
    cur.execute(q, (email,job,output,status))
    conn.commit()


def get_new_upload_id():
    q = f"""
    SELECT id from uploads ORDER BY id DESC;
    """
    ex(q)
    last = cur.fetchone()
    if last is not None:
        return last[0] + 1
    return 0


def get_new_job_id():
    q = f"""
    SELECT id from jobs ORDER BY id DESC;
    """
    ex(q)
    last = cur.fetchone()
    if last is not None:
        return last[0] + 1
    return 0

def add_upload(email, inps, lang):
    q = f"""
    INSERT INTO uploads(email,inputs,language , enable) VALUES ('{email}' , {inps} , '{lang}' , true );
    """
    ex(q)


def get(tb_name):
    ex(f"select * from {tb_name}")
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall() , columns=colnames)


def get_result_for_user(email):
    cur.execute(f"select * from results where email = %s " , (email , ))
    colnames = [desc[0] for desc in cur.description]
    return pd.DataFrame(cur.fetchall() , columns=colnames)
