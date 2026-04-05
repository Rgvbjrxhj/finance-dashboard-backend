# Finance Dashboard Backend

## 📌 Overview

This project is a backend system for managing financial records with role-based access control and dashboard analytics.

It allows users to manage income and expenses, view summaries, and access data based on their role.

---

## 🚀 Features

* User and Role Management (Admin, Analyst, Viewer)
* Financial Records CRUD Operations
* Record Filtering (date, category, type)
* Dashboard Summary APIs (totals, trends, analytics)
* Role-Based Access Control
* Input Validation and Error Handling
* Data Persistence using SQLite
* Soft Delete Functionality

---

## 🛠 Tech Stack

* Python
* Django
* Django REST Framework
* SQLite

---

## 🔐 Roles & Permissions

| Role    | Permissions                 |
| ------- | --------------------------- |
| Viewer  | Read-only access            |
| Analyst | Read + analytics            |
| Admin   | Full CRUD + user management |

---

## 📊 API Endpoints (Sample)

### Records

* GET /api/records/
* POST /api/records/
* PUT /api/records/{id}/
* DELETE /api/records/{id}/

### Dashboard

* GET /api/dashboard/summary/
* GET /api/dashboard/trends/

---

## ⚙️ Setup Instructions

```bash
git clone https://github.com/your-username/finance-dashboard-backend.git
cd finance-dashboard-backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

---

## 🧪 Testing

Use Postman to test APIs.

---

## ⚠️ Limitations

* Not deployed (runs locally)
* Basic authentication (can be extended to JWT)

---

## 📌 Conclusion

This project demonstrates strong backend design, API structuring, and role-based access control as per the assignment requirements.
