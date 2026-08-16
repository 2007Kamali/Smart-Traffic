from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
import qrcode
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///violations.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

QR_FOLDER = 'static/qr_codes'
os.makedirs(QR_FOLDER, exist_ok=True)
app.config['QR_FOLDER'] = QR_FOLDER

class Violation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(db.String(20), nullable=False)
    violation = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    fine_amount = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(10), default='Unpaid')
    qr_path = db.Column(db.String(200))

with app.app_context():
    db.create_all()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        vehicle = request.form['vehicle_number']
        violation = request.form['violation']
        location = request.form['location']
        date = request.form['date']
        fine = request.form['fine_amount']
        
        new_violation = Violation(
            vehicle_number=vehicle, 
            violation=violation, 
            location=location, 
            date=date, 
            fine_amount=fine
        )
        db.session.add(new_violation)
        db.session.commit()
        
        qr_data = f"Vehicle: {vehicle}\nViolation: {violation}\nLocation: {location}\nDate: {date}\nFine: ₹{fine}\nStatus: Unpaid"
        qr = qrcode.make(qr_data)
        qr_filename = f"qr_{new_violation.id}.png"
        qr_path = os.path.join(app.config['QR_FOLDER'], qr_filename)
        qr.save(qr_path)
        
        new_violation.qr_path = qr_path
        db.session.commit()
        return redirect('/')

    violations = Violation.query.all()
    return render_template('index.html', violations=violations)

@app.route('/delete/<int:id>')
def delete(id):
    v = Violation.query.get(id)
    db.session.delete(v)
    db.session.commit()
    return redirect('/')

@app.route('/view/<int:id>')
def view_challan(id):
    v = Violation.query.get(id)
    pay_button = f'<a href="/pay/{v.id}">Mark as Paid</a>' if v.status=='Unpaid' else '<b style="color:green;">Paid</b>'
    return f"""
    <h1>Traffic Challan Bill</h1>
    <p><b>Vehicle Number:</b> {v.vehicle_number}</p>
    <p><b>Violation:</b> {v.violation}</p>
    <p><b>Location:</b> {v.location}</p>
    <p><b>Date:</b> {v.date}</p>
    <p><b>Fine Amount:</b> ₹{v.fine_amount}</p>
    <p><b>Status:</b> {v.status}</p>
    <img src="/{v.qr_path}" width="200"><br>
    {pay_button}<br><br>
    <a href="/">Back to Home</a>
    """

@app.route('/pay/<int:id>')
def pay_fine(id):
    v = Violation.query.get(id)
    v.status = 'Paid'
    db.session.commit()
    return redirect(f"/view/{id}")

if __name__ == '__main__':
    app.run(debug=True)