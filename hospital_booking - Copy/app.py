from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL
from flask import request, redirect, session, render_template
import razorpay

from flask import send_file
from reportlab.pdfgen import canvas
import io
from datetime import datetime


app = Flask(__name__)
app.secret_key = "secret123"
# app.secret_key = "hospital_secret_key"


# ---------------- MYSQL CONFIGURATION ----------------

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Password'
app.config['MYSQL_DB'] = 'hospital_db'

mysql = MySQL(app)


# ---------------- RAZORPAY CONFIG ----------------

razorpay_key = "xxxxxxxxxxxxxx"
razorpay_secret = "xxxxxxxxxxxxxxxxxxx"

client = razorpay.Client(auth=(razorpay_key, razorpay_secret))


# ---------------- HOME PAGE ----------------

@app.route('/')
def home():
    return render_template('index.html')


# ---------------- DOCTORS PAGE ----------------

@app.route('/doctors')
def doctors():

     cur = mysql.connection.cursor()

     cur.execute("SELECT * FROM doctor")

     doctors = cur.fetchall()

     cur.close()

     return render_template('doctors.html', doctors=doctors)
#######
# @app.route("/doctor/<int:doctor_id>")
# def doctor_details(doctor_id):

#     cur = mysql.connection.cursor()

#     cur.execute("SELECT * FROM doctor WHERE id=%s", (doctor_id,))

#     doctor = cur.fetchone()

#     cur.close()

#     return render_template("doctor_details.html", doctor=doctor)

# @app.route('/manage_doctors')
# def manage_doctors():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()
#     # Using your specific table name 'doctor' and its columns
#     cur.execute("SELECT id, name, specialization, available_time FROM doctor")
#     doctors_list = cur.fetchall()
#     cur.close()

#     return render_template("manage_doctors.html", doctors=doctors_list)

#######
@app.route('/manage_doctors')
def manage_doctors():
    if 'admin' not in session:
        return redirect('/admin_login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM doctor")   # ✅ updated
    doctors_list = cur.fetchall()
    cur.close()

    return render_template("manage_doctors.html", doctors=doctors_list)





@app.route('/delete_doctor/<int:id>')
def delete_doctor(id):
    if 'admin' not in session:
        return redirect('/admin_login')

    cur = mysql.connection.cursor()
    # Correct table name is 'doctor' as per your mysql output
    cur.execute("DELETE FROM doctor WHERE id = %s", (id,))
    mysql.connection.commit()
    cur.close()

    return redirect('/manage_doctors')


#####
# @app.route('/about')
# def about():
#     return render_template('about.html')    


@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/about/leadership")
def leadership():
    return render_template("leadership.html")

@app.route("/about/awards")
def awards():
    return render_template("awards.html")

@app.route("/about/infrastructure")
def infrastructure():
    return render_template("infrastructure.html")









# ---------------- BOOK APPOINTMENT ----------------

@app.route('/book/<doctor_name>')
def book_appointment(doctor_name):
    return render_template('booking.html', selected_doctor=doctor_name)


# ---------------- SAVE BOOKING ----------------

@app.route('/save_booking', methods=['POST'])
def save_booking():

      full_name = request.form['full_name']
      phone = request.form['phone']
      doctor = request.form['doctor']
      date = request.form['date']
      time = request.form['time']

      fee = 10

      cur = mysql.connection.cursor()

      cur.execute("""
          INSERT INTO appointments 
          (full_name, phone, doctor, appointment_date, appointment_time, fee, payment_status)
          VALUES (%s,%s,%s,%s,%s,%s,%s)
      """, (full_name, phone, doctor, date, time, fee, 'Pending'))

      appointment_id = cur.lastrowid

      mysql.connection.commit()
      cur.close()
      return redirect(f"/payment/{appointment_id}")




####












# ---------------- PAYMENT PAGE ----------------

@app.route('/payment/<int:appointment_id>')
def payment(appointment_id):

    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM appointments WHERE id=%s", (appointment_id,))
    appointment = cur.fetchone()

    cur.close()

    amount = appointment[6] * 100  # convert to paise

    order = client.order.create({
        "amount": amount,
        "currency": "INR",
        "payment_capture": 1
    })

    return render_template(
        "payment.html",
        appointment=appointment,
        order_id=order['id'],
        amount=amount,
        razorpay_key=razorpay_key
    )


# ---------------- PAYMENT SUCCESS ----------------

@app.route('/payment_success/<int:appointment_id>')
def payment_success(appointment_id):

      cur = mysql.connection.cursor()

      cur.execute("""
          UPDATE appointments
          SET payment_status='Paid'
          WHERE id=%s
      """, (appointment_id,))

      mysql.connection.commit()
      cur.close()

    #   return "<script>alert('Payment Successful! Appointment Confirmed'); window.location='/';</script>"
      return render_template("payment_success.html", appointment_id=appointment_id)


# 

# ---------------- DOWNLOAD RECEIPT ----------------

@app.route('/download_receipt/<int:appointment_id>')
def download_receipt(appointment_id):

    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM appointments WHERE id=%s", (appointment_id,))
    appointment = cur.fetchone()

    cur.close()

    # Generate Professional Appointment ID
    year = datetime.now().year
    formatted_id = f"HSP-{year}-{appointment[0]:03d}"

    buffer = io.BytesIO()

    p = canvas.Canvas(buffer)

    # ---------------- HEADER ----------------

    p.setFont("Helvetica-Bold", 18)
    p.drawString(200, 800, "HospitalCare")

    p.setFont("Helvetica", 12)
    p.drawString(170, 780, "Smart Hospital Appointment System")

    p.line(50, 770, 550, 770)

    p.setFont("Helvetica-Bold", 14)
    p.drawString(220, 750, "BOOKING RECEIPT")

    p.line(50, 740, 550, 740)

    # ---------------- APPOINTMENT INFO ----------------

    today = datetime.now().strftime("%d/%m/%Y")

    p.setFont("Helvetica", 11)
    p.drawString(50, 710, f"Appointment ID : {formatted_id}")
    p.drawString(380, 710, f"Issued On : {today}")

    # ---------------- PATIENT DETAILS ----------------

    p.drawString(50, 670, f"Patient Name : {appointment[1]}")
    p.drawString(50, 650, f"Phone Number : {appointment[2]}")
    p.drawString(50, 630, f"Assigned Doctor : {appointment[3]}")

    # ---------------- APPOINTMENT DETAILS ----------------

    p.drawString(50, 590, f"Appointment Date : {appointment[4]}")
    p.drawString(50, 570, f"Appointment Time : {appointment[5]}")
    p.drawString(50, 550, f"Consultation Fee : ₹{appointment[6]}")

    p.drawString(50, 530, "Payment Method : Online")
    p.drawString(50, 510, "Booking Status : Success")

    # ---------------- FOOTER ----------------

    p.line(50, 480, 550, 480)

    p.setFont("Helvetica", 10)
    p.drawString(50, 450, "Thank you for booking with HospitalCare.")
    p.drawString(50, 430, "Please arrive 10 minutes before your appointment.")

    p.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"HospitalCare_Receipt_{appointment_id}.pdf",
        mimetype='application/pdf'
    )






# ---------------- ADMIN LOGIN ----------------

@app.route('/admin_login', methods=['GET','POST'])
def admin_login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()

        cur.execute("SELECT * FROM admin WHERE username=%s AND password=%s",(username,password))

        admin = cur.fetchone()

        cur.close()

        if admin:
            session['admin'] = username
            return redirect('/admin_dashboard')

        else:
            return "<script>alert('Invalid Username or Password'); window.location='/admin_login';</script>"

    return render_template('admin_login.html')


#----------------doctor login#

# @app.route('/doctor_login', methods=['GET', 'POST'])
# def doctor_login():
    
#     if request.method == 'POST':
#         email = request.form['email']
#         password = request.form['password']

#         cur = mysql.connection.cursor()

#         query = "SELECT * FROM doctor WHERE email=%s AND password=%s"
#         cur.execute(query, (email, password))
#         doctor = cur.fetchone()

#         cur.close()

#         if doctor:
#             return """
#             <script>
#             alert('Login Successful');
#             window.location='/doctor_dashboard';
#             </script>
#             """
#         else:
#             return """
#             <script>
#             alert('Invalid Email or Password');
#             window.location='/doctor_login';
#             </script>
#             """

#     session['doctor_id'] = doctor[0]
#     session['doctor_name'] = doctor[1]

#     return redirect('/doctor_dashboard')  


@app.route('/doctor_login', methods=['GET', 'POST'])
def doctor_login():
    
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()

        query = "SELECT * FROM doctor WHERE email=%s AND password=%s"
        cur.execute(query, (email, password))
        doctor = cur.fetchone()

        cur.close()

        if doctor:
            session['doctor_id'] = doctor[0]
            session['doctor_name'] = doctor[1]

            return redirect('/doctor_dashboard')   # ✅ REDIRECT
        else:
            return """
            <script>
            alert('Invalid Email or Password');
            window.location='/doctor_login';
            </script>
            """

    return render_template('doctor_login.html')








# @app.route('/doctor_dashboard')
# def doctor_dashboard():

#     if 'doctor_id' not in session:
#         return redirect('/doctor_login')

#     cur = mysql.connection.cursor()

#     doctor_name = session['doctor_name']

#     # Total appointments of this doctor
#     cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s", (doctor_name,))
#     total = cur.fetchone()[0]

#     # Pending
#     cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s AND payment_status='Pending'", (doctor_name,))
#     pending = cur.fetchone()[0]

#     # Completed
#     cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s AND payment_status='Paid'", (doctor_name,))
#     completed = cur.fetchone()[0]

#     cur.close()

#     return render_template("doctor_dashboard.html",
#                            total_appointments=total,
#                            pending=pending,
#                            completed=completed)


@app.route('/doctor_dashboard')
def doctor_dashboard():

    if 'doctor_id' not in session:
        return redirect('/doctor_login')

    doctor_name = session['doctor_name']

    cur = mysql.connection.cursor()

    # Total
    cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s", (doctor_name,))
    total = cur.fetchone()[0]

    # Pending
    cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s AND status='Pending'", (doctor_name,))
    pending = cur.fetchone()[0]

    # Completed
    cur.execute("SELECT COUNT(*) FROM appointments WHERE doctor=%s AND status='Completed'", (doctor_name,))
    completed = cur.fetchone()[0]

    cur.close()

    return render_template("doctor_dashboard.html",
                           total_appointments=total,
                           pending=pending,
                           completed=completed)


############################
# @app.route('/doctor_appointments')
# def doctor_appointments():

#     if 'doctor_id' not in session:
#         return redirect('/doctor_login')

#     doctor_name = session['doctor_name']

#     cur = mysql.connection.cursor()

#     # ✅ Show only this doctor's appointments
#     cur.execute("SELECT * FROM appointments WHERE doctor=%s", (doctor_name,))
#     appointments = cur.fetchall()
#     cur.close()

#     return render_template("doctor_appointments.html", appointments=appointments)


@app.route('/doctor_appointments')
def doctor_appointments():

    if 'doctor_id' not in session:
        return redirect('/doctor_login')

    doctor_name = session['doctor_name']

    cur = mysql.connection.cursor()

    # ✅ THIS DOCTOR + LATEST FIRST
    cur.execute("""
        SELECT * FROM appointments 
        WHERE doctor=%s 
        ORDER BY id DESC
    """, (doctor_name,))

    appointments = cur.fetchall()
    cur.close()

    return render_template("doctor_appointments.html", appointments=appointments)








@app.route('/update_status/<int:id>')
def update_status(id):

    if 'doctor_id' not in session:
        return redirect('/doctor_login')

    cur = mysql.connection.cursor()

    # ✅ Update doctor status (NOT payment)
    cur.execute("UPDATE appointments SET status='Completed' WHERE id=%s", (id,))
    mysql.connection.commit()

    cur.close()

    return redirect('/doctor_appointments')





@app.route('/mark_completed/<int:id>')
def mark_completed(id):

    if 'doctor_id' not in session:
        return redirect('/doctor_login')

    cur = mysql.connection.cursor()

    # ✅ Update status to Paid (Completed)
    cur.execute("UPDATE appointments SET payment_status='Paid' WHERE id=%s", (id,))
    mysql.connection.commit()

    cur.close()

    return redirect('/doctor_appointments')








@app.route('/doctor_logout')
def doctor_logout():
    session.clear()
    return redirect('/')









# ---------------- ADMIN DASHBOARD ----------------

# @app.route('/admin_dashboard')
# def admin_dashboard():

#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()

#     cur.execute("SELECT * FROM appointments")

#     appointments = cur.fetchall()

#     cur.close()

#     return render_template("admin_dashboard.html", appointments=appointments)

# ---------------- ADMIN DASHBOARD ----------------

# @app.route('/admin_dashboard')
# def admin_dashboard():

#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()

#     cur.execute("SELECT * FROM appointments WHERE payment_status='Paid'")

#     appointments = cur.fetchall()

#     cur.close()

#     # return render_template("admin_dashboard.html", appointments=appointments)
#     return render_template("admin_dashboard.html", paid_appointments=paid_appointments)  

# @app.route('/admin_dashboard')
# def admin_dashboard():

#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()

#     # Count only paid appointments
#     cur.execute("SELECT COUNT(*) FROM appointments WHERE payment_status='Paid'")
#     paid_appointments = cur.fetchone()[0]

#     ######
#     cur.execute("SELECT * FROM appointments WHERE payment_status='Paid'")
#     appointments = cur.fetchall()

#     cur.close()

#     return render_template("admin_dashboard.html", paid_appointments=paid_appointments,appointments=appointments)

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    # 1. Count Total Doctors from your 'doctor' table
    cur.execute("SELECT COUNT(*) FROM doctor")
    total_doctors = cur.fetchone()[0]

    # 2. Count Paid Appointments
    cur.execute("SELECT COUNT(*) FROM appointments WHERE payment_status='Paid'")
    paid_appointments = cur.fetchone()[0]

    # 3. Fetch all Paid Appointments for the table display (if you still want them there)
    cur.execute("SELECT * FROM appointments WHERE payment_status='Paid'")
    appointments = cur.fetchall()

    # 4. Count Total Unique Patients (based on phone number or name)
    cur.execute("SELECT COUNT(DISTINCT phone) FROM appointments")
    total_patients = cur.fetchone()[0]

    cur.close()

    # Pass all variables to the template
    return render_template("admin_dashboard.html", 
                           total_doctors=total_doctors, 
                           paid_appointments=paid_appointments, 
                           total_patients=total_patients,
                           appointments=appointments)





####

# @app.route('/admin_appointments')
# def admin_appointments():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()
#     # Fetch all paid appointments to display in the table
#     cur.execute("SELECT * FROM appointments WHERE payment_status='Paid'")
#     appointments = cur.fetchall()
#     cur.close()

#     return render_template("appointments.html", appointments=appointments)

###############

# @app.route('/admin_appointments')
# def admin_appointments():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()

#     # ✅ Get ALL appointments (important)
#     # cur.execute("SELECT * FROM appointments")
#     appointments = cur.fetchall()

#     cur.close()

#     return render_template("appointments.html", appointments=appointments)

# @app.route('/admin_appointments')
# def admin_appointments():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     cur = mysql.connection.cursor()

#     # ✅ ONLY PAID APPOINTMENTS
#     cur.execute("SELECT * FROM appointments WHERE payment_status='Paid'")
#     appointments = cur.fetchall()

#     cur.close()

#     return render_template("appointments.html", appointments=appointments)

@app.route('/admin_appointments')
def admin_appointments():
    if 'admin' not in session:
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    # ✅ ONLY PAID + LATEST FIRST
    cur.execute("""
        SELECT * FROM appointments 
        WHERE payment_status='Paid' 
        ORDER BY id DESC
    """)

    appointments = cur.fetchall()
    cur.close()

    return render_template("appointments.html", appointments=appointments)








###############

@app.route('/delete_appointment/<int:id>')
def delete_appointment(id):
    if 'admin' not in session:
        return redirect('/admin_login')

    cur = mysql.connection.cursor()
    # Execute the delete query based on the ID
    cur.execute("DELETE FROM appointments WHERE id = %s", (id,))
    mysql.connection.commit() # Don't forget to commit changes!
    cur.close()

    return redirect('/admin_appointments')

#################

# @app.route('/add_doctor', methods=['POST'])
# def add_doctor():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     # Collect data from form
#     name = request.form.get('name')
#     specialization = request.form.get('specialization')
#     available_time = request.form.get('available_time')

#     if name and specialization and available_time:
#         cur = mysql.connection.cursor()
#         # Using your exact table name 'doctor'
#         query = "INSERT INTO doctor (name, specialization, available_time) VALUES (%s, %s, %s)"
#         cur.execute(query, (name, specialization, available_time))
#         mysql.connection.commit()
#         cur.close()

#     return redirect('/manage_doctors')





# @app.route('/add_doctor', methods=['POST'])
# def add_doctor():
#     if 'admin' not in session:
#         return redirect('/admin_login')

#     # Collect data from form
#     name = request.form.get('name')
#     specialization = request.form.get('specialization')
#     experience = request.form.get('experience')   # ✅ new
#     email = request.form.get('email')             # ✅ new
#     password = request.form.get('password')       # ✅ new
#     available_time = request.form.get('available_time')

#     if name and specialization and available_time and email and password:
#         cur = mysql.connection.cursor()

#         query = """
#         INSERT INTO doctor 
#         (name, specialization, available_time, experience, email, password) 
#         VALUES (%s, %s, %s, %s, %s, %s)
#         """

#         cur.execute(query, (name, specialization, available_time, experience, email, password))
#         mysql.connection.commit()
#         cur.close()

#     return redirect('/manage_doctors')


###########

@app.route('/add_doctor', methods=['POST'])
def add_doctor():
    if 'admin' not in session:
        return redirect('/admin_login')

    # Collect data from form
    name = request.form.get('name')
    specialization = request.form.get('specialization')
    experience = request.form.get('experience')
    email = request.form.get('email')
    password = request.form.get('password')
    available_time = request.form.get('available_time')

    # ✅ NEW FIELDS
    rating = request.form.get('rating')
    tag_line = request.form.get('tag_line')

    if name and specialization and available_time and email and password:
        cur = mysql.connection.cursor()

        query = """
        INSERT INTO doctor 
        (name, specialization, available_time, experience, email, password, rating, tag_line) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        cur.execute(query, (
            name, 
            specialization, 
            available_time, 
            experience, 
            email, 
            password,
            rating,
            tag_line
        ))

        mysql.connection.commit()
        cur.close()

    return redirect('/manage_doctors')




# ---------------- LOGOUT ----------------

@app.route('/logout')
def logout():

    session.pop('admin', None)

    return redirect('/')


# ---------------- RUN APP ----------------

if __name__ == '__main__':
    app.run(debug=True)