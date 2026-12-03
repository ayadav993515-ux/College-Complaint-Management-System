# College Complaint Management System (CCMS)

A web-based College Complaint Management System designed to help students submit complaints online and allow college administrators to manage, assign, and track complaints efficiently.

## 1. Project Overview

The College Complaint Management System (CCMS) provides a centralized platform where students can register complaints related to academic and non-academic issues. Administrators can review complaints, assign them to the concerned departments, and monitor their resolution status.

## 2. Objectives

- Provide an online complaint submission facility.
- Reduce manual complaint management.
- Improve communication between students and administration.
- Track complaint status and resolution.
- Maintain complaint records digitally.

## 3. Main Modules

### Student Module
- Student registration and login.
- Submit new complaints.
- View submitted complaints.
- Track complaint status.

### Admin Module
- Admin login.
- View all submitted complaints.
- Assign complaints to concerned departments.
- Update complaint status.
- Manage complaint records.

### Department Module
- View assigned complaints.
- Update progress.
- Add resolution remarks.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database |
| HTML | Webpage structure |
| CSS | Styling |
| JavaScript | Frontend interaction |
| Git & GitHub | Version control |

## 5. Project Structure

```text
CCMS/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── .gitignore
├── models/
├── routes/
├── templates/
│   ├── auth/
│   ├── student/
│   └── admin/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── instance/
```

## 6. Installation and Setup

1. Clone the repository:

```bash
git clone https://github.com/ayadav993515-ux/College-Complaint-Management-System.git
```

2. Navigate to the project directory:

```bash
cd College-Complaint-Management-System
```

3. Create a virtual environment:

```bash
python3 -m venv venv
```

4. Activate the virtual environment:

```bash
source venv/bin/activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Configure the MySQL database and environment variables.

7. Run the application:

```bash
python app.py
```

Open your browser and visit:

`http://127.0.0.1:5000/`

## 7. Project Status

Currently under development. Features and modules will be added progressively.

## 8. Future Enhancements

- Email notifications.
- Complaint priority management.
- Dashboard analytics.
- Complaint feedback and rating.
- Report generation.

## 9. Author

**Alok Yadav**

GitHub: [ayadav993515-ux](https://github.com/ayadav993515-ux)

---

*College Complaint Management System – Making complaint management easier, faster, and more transparent.*