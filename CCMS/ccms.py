from flask import Flask, render_template, request, redirect, url_for,flash, session
import mysql.connector
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key"  

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="user12",
    database="cyber"
)

cursor = db.cursor()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/services')  
def services():
    return render_template('services.html')

@app.route('/about')  
def about():
    return render_template('about.html')


@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if request.method == 'POST':
        name = request.form['name'].strip()
        phone = request.form['phone'].strip()
        date = request.form['date']
        time = request.form['time']
        service = request.form['service']
        computers = request.form['computers']

        # Basic validation
        if not name.replace(" ", "").isalpha() or len(name) < 2:
            flash("Name must be at least 2 characters and contain only letters", "error")
            return redirect(url_for('booking'))

        if not phone.isdigit() or len(phone) != 10 or not phone.startswith(('6', '7', '8', '9')):
            flash("Enter a valid 10-digit phone number starting with 6-9", "error")
            return redirect(url_for('booking'))

        if datetime.strptime(date, "%Y-%m-%d").date() < datetime.today().date():
            flash("Booking date cannot be in the past", "error")
            return redirect(url_for('booking'))

        # Insert into MySQL
        try:
            cursor.execute("""
                INSERT INTO bookings (name, phone, date, time, service, computers)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (name, phone, date, time, service, computers))
            db.commit()
            session['success'] = True  # Store success in session
            return redirect(url_for('booking'))  # Redirect to avoid form resubmission
        except mysql.connector.Error as err:
            db.rollback()
            flash(f"Database Error: {err}", "error")

    success = session.pop('success', False)  # Retrieve and remove success flag
    return render_template('booking.html', success=success)


@app.route('/contact_us', methods=['GET', 'POST'])
def contact_us():
    success = False  

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']
        query = "INSERT INTO feedback (name, email, message) VALUES (%s, %s, %s)"
        values = (name, email, message)
        cursor.execute(query, values)
        db.commit()

        success = True  

    return render_template('contact_us.html', success=success)

@app.route('/adminlogin', methods=['GET', 'POST'])
def adminlogin():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor.execute("SELECT * FROM admins WHERE email=%s AND password=%s", (email, password))
        admin = cursor.fetchone()

        if admin:
            session['admin_logged_in'] = True  # Store session
            session['admin_email'] = email
            flash("Login Successful!", "success")
            return redirect(url_for('dashboard'))  # ✅ Redirect to dashboard
        else:
            flash("Invalid Credentials, Please Try Again.", "danger")

    return render_template('adminlogin.html')  # Show login page if not logged in

@app.route('/managecomputer')
def managecomputer():
    cursor = db.cursor(dictionary=True)  # Use dictionary for easier access
    cursor.execute("SELECT * FROM computers")
    computers = cursor.fetchall()
    cursor.close()
    return render_template('managecomputer.html', computers=computers)

@app.route('/addcomputer', methods=['GET', 'POST'])
def addcomputer():
    if request.method == 'POST':
        name = request.form['name']
        ip_address = request.form['ip_address']
        location = request.form['location']

        cursor = db.cursor()
        try:
            cursor.execute("INSERT INTO computers (name, ip_address, location, is_available) VALUES (%s, %s, %s, TRUE)", 
                           (name, ip_address, location))
            db.commit()
            flash('Computer added successfully!', 'success')
            return redirect(url_for('managecomputer'))
        except Exception as e:
            db.rollback()
            flash(f"Error adding computer: {str(e)}", "danger")
        finally:
            cursor.close()

    return render_template('addcomputer.html')

@app.route('/editcomputer/<int:computer_id>', methods=['GET', 'POST'])
def editcomputer(computer_id):
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM computers WHERE id = %s", (computer_id,))
    computer = cursor.fetchone()

    if not computer:
        flash("Computer not found.", "danger")
        return redirect(url_for('managecomputer'))

    if request.method == 'POST':
        name = request.form['name']
        ip_address = request.form['ip_address']
        location = request.form['location']

        cursor.execute("""
            UPDATE computers SET name = %s, ip_address = %s, location = %s WHERE id = %s
        """, (name, ip_address, location, computer_id))
        db.commit()
        cursor.close()

        flash("Computer updated successfully!", "success")
        return redirect(url_for('managecomputer'))

    cursor.close()
    return render_template('editcomputer.html', computer=computer)


@app.route('/deletecomputer/<int:id>', methods=['POST'])
def deletecomputer(id):
    try:
        cursor = db.cursor()  
        cursor.execute("DELETE FROM computers WHERE id = %s", (id,))
        db.commit()  
        flash('Computer deleted successfully!', 'success')
    except Exception as e:
        db.rollback()  
        flash(f"Error deleting computer: {str(e)}", 'danger')
    finally:
        cursor.close()  # Ensure cursor is closed properly

    return redirect(url_for('managecomputer'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor = db.cursor()  # Use existing MySQL connection
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if user and user[4] == password:  # Check plain text password
            session['user_id'] = user[0]
            flash('Login successful!', 'success')
            return redirect(url_for('booking'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        fname = request.form['fname']
        lname = request.form['lname']
        email = request.form['email']
        password = request.form['pass']

        cursor = db.cursor()  
        try:
            cursor.execute("INSERT INTO users (fname, lname, email, password) VALUES (%s, %s, %s, %s)", 
                           (fname, lname, email, password))  # Save password in plaintext (hash it in production)
            db.commit()
            flash('Registration successful! You can now log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.rollback()  # Rollback in case of error
            flash('An error occurred during registration: {}'.format(str(e)), 'danger')
        finally:
            cursor.close()  # Close the cursor

    return render_template('signup.html')

@app.route('/view_users')
def view_users():
    cursor = db.cursor(dictionary=True)  # ✅ Use dictionary=True to return results as dictionaries
    cursor.execute("SELECT id, fname, lname, email FROM users")
    users = cursor.fetchall()  # Fetch all users
    cursor.close()  # Close the cursor after query execution

    return render_template('view_users.html', users=users)

@app.route('/view_Bookings')
def view_Bookings():
    if 'admin_logged_in' not in session:  # ✅ Ensure admin is logged in
        flash("Unauthorized access! Please log in as an admin.", "error")
        return redirect(url_for('adminlogin'))

    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM bookings ORDER BY date, time")  
    bookings = cursor.fetchall()
    cursor.close()

    return render_template('view_Bookings.html', bookings=bookings)

@app.route('/view_feedback')
def view_feedback():
    cursor = db.cursor(dictionary=True)  
    cursor.execute("SELECT * FROM feedback")
    feedbacks = cursor.fetchall()  
    cursor.close()
    
    return render_template("view_feedback.html", feedbacks=feedbacks)

@app.route('/view_computer')
def view_computer():
    cursor = db.cursor(dictionary=True) 
    cursor.execute("SELECT * FROM computers")
    computers = cursor.fetchall()  
    cursor.close() 

    return render_template('view_computer.html', computers=computers)
    
def get_db_connection():
    """Function to create and return a database connection."""
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="user12",
        database="cyber"
    )
@app.route('/view_status', methods=['GET', 'POST'])
def view_status():
    bookings = None
    error = None
    
    if request.method == 'POST':
        name = request.form.get('name')

        if name:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT id, name, phone, date, time, service, computers, assigned_computer 
                FROM bookings 
                WHERE name = %s
            """
            cursor.execute(query, (name,))
            bookings = cursor.fetchall()

            cursor.close()
            conn.close()

            if not bookings:
                error = "No bookings found for this name."

    return render_template('view_status.html', bookings=bookings, error=error)

@app.route('/assign_computer/<int:booking_id>', methods=['GET', 'POST'])
def assign_computer(booking_id):
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM bookings WHERE id = %s", (booking_id,))
    booking = cursor.fetchone()

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for('view_Bookings'))

    cursor.execute("SELECT * FROM computers WHERE is_available = TRUE")
    computers = cursor.fetchall()

    if request.method == 'POST':
        selected_computer_id = request.form.get('computer_id')

        if not selected_computer_id:
            flash("Please select a computer.", "danger")
        else:
            cursor.execute("SELECT * FROM computers WHERE id = %s", (selected_computer_id,))
            selected_computer = cursor.fetchone()

            if selected_computer:
                try:
                    # Assign computer to the booking
                    cursor.execute("UPDATE bookings SET assigned_computer = %s WHERE id = %s", 
                                   (selected_computer['id'], booking_id))
                    cursor.execute("UPDATE computers SET is_available = FALSE WHERE id = %s", 
                                   (selected_computer['id'],))

                    db.commit()  # Save changes
                    flash(f"Computer {selected_computer['id']} assigned successfully!", "success")

                    return redirect(url_for('view_Bookings'))  # Redirect after assignment

                except Exception as e:
                    db.rollback()
                    flash(f"Error: {str(e)}", "danger")

            else:
                flash("Selected computer not found.", "danger")

    cursor.close()
    return render_template('assign_computer.html', booking=booking, computers=computers)

@app.route('/dashboard')
def dashboard():
    # Ensure the admin is logged in
    if 'admin_logged_in' not in session:
        flash("Unauthorized access! Please log in.", "warning")
        return redirect(url_for('adminlogin'))

    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total_users FROM users")
    total_users = cursor.fetchone()['total_users']

   
    cursor.execute("SELECT COUNT(*) AS total_bookings FROM bookings")
    total_bookings = cursor.fetchone()['total_bookings']

    cursor.execute("SELECT COUNT(*) AS total_computers FROM computers")
    total_computers = cursor.fetchone()['total_computers']

    cursor.execute("SELECT COUNT(*) AS available_computers FROM computers WHERE is_available = TRUE")
    available_computers = cursor.fetchone()['available_computers']

    cursor.execute("SELECT COUNT(*) AS total_feedback FROM feedback")
    total_feedback = cursor.fetchone()['total_feedback']

    cursor.execute("SELECT * FROM bookings ORDER BY date DESC, time DESC LIMIT 5")
    recent_bookings = cursor.fetchall()

    cursor.close()

    return render_template(
        "dashboard.html",
        total_users=total_users,
        total_bookings=total_bookings,
        total_computers=total_computers,
        available_computers=available_computers,
        total_feedback=total_feedback,
        recent_bookings=recent_bookings,
        admin_email=session.get('admin_email')  
    )

@app.route('/delete_feedback/<int:feedback_id>', methods=['POST'])
def delete_feedback(feedback_id):
    try:
        cursor = db.cursor()  # Get a new database cursor
        cursor.execute("DELETE FROM feedback WHERE id = %s", (feedback_id,))
        db.commit()  # Commit the deletion
        cursor.close()  # Close the cursor

        flash("Feedback deleted successfully!", "success")
    except Exception as e:
        db.rollback()  # Rollback if there is an error
        flash(f"Error deleting feedback: {str(e)}", "danger")

    return redirect(url_for('view_feedback'))  # Redirect back to the feedback page

@app.route('/delete_booking/<int:booking_id>', methods=['POST'])
def delete_booking(booking_id):
    cursor = db.cursor()
    cursor.execute("DELETE FROM bookings WHERE id = %s", (booking_id,))
    db.commit()
    cursor.close()
    flash("Booking deleted successfully!", "success")
    return redirect(url_for('view_Bookings'))

@app.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    cursor = db.cursor()

    try:
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        db.commit()
        flash("User deleted successfully!", "success")

    except Exception as e:
        db.rollback()
        flash(f"Error deleting user: {str(e)}", "danger")

    finally:
        cursor.close()

    return redirect(url_for('view_users'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
