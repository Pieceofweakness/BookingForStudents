from django.contrib.auth.hashers import make_password
from django.db import connection

with connection.cursor() as c:
    c.execute(
        "INSERT INTO users (email, password_hash, full_name, role) " "VALUES (%s, %s, %s, 'teacher')",
        ["teacher@example.test", make_password("TeacherPass123"), "Teacher Name"],
    )
print("Teacher created")
