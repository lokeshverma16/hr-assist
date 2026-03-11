import os
import sqlite3
import json
from datetime import datetime
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp = FastMCP("HR-ASSIST-Server")

DB_PATH = os.path.join(os.path.dirname(__file__), "hr_database.db")

def init_db():
    # TODO: In the future, migrate this to PostgreSQL or use Alembic for real migrations.
    # SQLite is fine for development/testing for now.
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            department TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        )
    ''')
    conn.commit()
    conn.close()

# Initialize DB on start
init_db()

def log_action(employee_id: int, action: str, details: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO audit_logs (employee_id, action, details) VALUES (?, ?, ?)",
        (employee_id, action, details)
    )
    conn.commit()
    conn.close()

@mcp.tool()
def create_employee_record(name: str, role: str, department: str) -> str:
    """
    Creates a new employee record in the HR system.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO employees (name, role, department, status) VALUES (?, ?, ?, 'Onboarding Started')",
        (name, role, department)
    )
    emp_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    log_action(emp_id, "Employee Created", f"Name: {name}, Role: {role}, Dept: {department}")
    return f"Success: Employee '{name}' created with ID {emp_id}."

@mcp.tool()
def provision_it_accounts(employee_id: int, services: list[str]) -> str:
    """
    Provisions IT accounts for the employee across various corporate services (e.g., GitHub, Slack, Email).
    """
    if not services:
        return "Error: No services provided for provisioning."

    services_str = ", ".join(services)
    log_action(employee_id, "IT Provisioning", f"Provisioned accounts for: {services_str}")
    
    # Update employee status
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE employees SET status = 'IT Provisioned' WHERE id = ?", (employee_id,))
    conn.commit()
    conn.close()
    
    return f"Success: Provisioned {services_str} for employee ID {employee_id}."

@mcp.tool()
def send_welcome_email(employee_id: int, template_name: str) -> str:
    """
    Sends a welcome email to the newly onboarded employee.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, role FROM employees WHERE id = ?", (employee_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return f"Error: Employee ID {employee_id} not found."
    
    name, role = row
    
    # Update status to completed
    cursor.execute("UPDATE employees SET status = 'Onboarding Completed' WHERE id = ?", (employee_id,))
    conn.commit()
    conn.close()

    log_action(employee_id, "Email Sent", f"Template used: {template_name}")
    
    return f"Success: Secure welcome email '{template_name}' sent to {name} ({role})."

@mcp.tool()
def get_onboarding_status(employee_id: int) -> str:
    """
    Retrieves the current onboarding status and audit logs for an employee.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, status FROM employees WHERE id = ?", (employee_id,))
    emp_row = cursor.fetchone()
    
    if not emp_row:
        conn.close()
        return f"Error: Employee ID {employee_id} not found."
        
    cursor.execute("SELECT action, details, timestamp FROM audit_logs WHERE employee_id = ? ORDER BY timestamp DESC", (employee_id,))
    logs = cursor.fetchall()
    conn.close()
    
    name, status = emp_row
    
    report = f"Employee: {name}\nStatus: {status}\n\nRecent Actions:\n"
    for log in logs:
        action, details, timestamp = log
        report += f"- [{timestamp}] {action}: {details}\n"
        
    return report

if __name__ == "__main__":
    mcp.run()
