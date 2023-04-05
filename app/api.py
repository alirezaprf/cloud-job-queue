from flask import Flask, redirect, url_for, request, Response , jsonify
import os
import db
import rmq
import sss

app = Flask(__name__)




@app.route('/upload', methods=['POST'])
def upload():
    email = request.form.get("email")
    inps = request.form.get("inputs")
    lang = request.form.get("language")

    f = request.files['file']
    filename = f.filename
    f.save(filename)


    new_id = db.get_new_upload_id()
    sss.upload_file(filename , object_name=str(new_id))

    print(email ,lang , inps)
    db.add_upload(email, inps, lang)

    os.remove(filename)
    return str(new_id), 200


@app.route('/execute', methods=['POST'])
def execute():
    upload_id = request.form.get("upload_id")
    if db.get_upload_enable(upload_id):
        rmq.send(str(upload_id))
        return "Ok"
    else:
        return "Maskhare kardi ma ro ?"
@app.route('/results', methods=['POST'])
def results():
    email = request.form.get("email")
    resp = db.get_result_for_user(email)

    return jsonify(resp.to_dict())




if __name__ == '__main__':
    app.run(debug=False , port=8080 , )
