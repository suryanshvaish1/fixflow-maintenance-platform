# FixFlow – Maintenance Management Platform

A maintenance management platform for creating, assigning, tracking, and updating property maintenance work orders.

FixFlow also integrates with Claude through the **Model Context Protocol (MCP)**, allowing users to manage real maintenance requests using natural-language instructions.

## 🚀 Live Application

**Live URL:** https://fixflow-maintenance-platform.onrender.com

**GitHub Repository:** https://github.com/suryanshvaish1/fixflow-maintenance-platform

---

## ✨ Features

- **Admin Login:** Secure login for maintenance administrators.
- **Dashboard:** View and manage all maintenance work orders.
- **Create Work Orders:** Create maintenance requests with property, unit, issue, requester, priority, assignee, and due date.
- **Update Work Orders:** Update status, priority, assignee, and due date.
- **Priority Management:** Low, Medium, High, and Urgent.
- **Status Tracking:** Open, Scheduled, In Progress, Completed, and Cancelled.
- **Public Tracking:** Track maintenance requests using unique tracking links.
- **Claude Integration:** Manage work orders through natural-language instructions.
- **MCP Integration:** Exposes tools to create, list, and update work orders.
- **PostgreSQL Database:** Persistent storage using Neon PostgreSQL.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | Backend framework and REST API |
| PostgreSQL | Database |
| Neon | Cloud PostgreSQL hosting |
| Psycopg 3 | Database connectivity |
| HTML | Frontend structure |
| CSS | Frontend styling |
| Jinja2 | HTML templating |
| MCP Python SDK | Claude integration |
| Claude Desktop | AI assistant |
| Render | Application deployment |

---

## 🏗️ System Architecture

FixFlow uses an MCP-based architecture to connect Claude with the maintenance management application.

### Architecture Block Diagram

```mermaid
flowchart TD

    A[User]

    B[Claude Desktop]

    C[FixFlow MCP Server<br/>Python MCP SDK]

    D[FixFlow Backend<br/>FastAPI]

    E[(PostgreSQL Database<br/>Neon)]

    F[FixFlow Web Dashboard]

    G[Public Tracking Page]

    A -->|Natural Language Request| B

    B <-->|MCP Protocol| C

    C -->|REST API Request| D

    D -->|Database Operations| E

    E -->|Database Response| D

    D -->|API Response| C

    C -->|MCP Tool Result| B

    A -->|Browser Access| F

    F -->|HTTP Requests| D

    D --> G
