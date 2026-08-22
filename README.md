# Engineering Change Request Platform

A Flask-based web application for managing Engineering Change Requests for network and OT infrastructure.

The goal of this project is to build a simple, understandable, and professional change governance platform that helps record:

- what change is requested
- why the change is needed
- who requested it
- who approved it
- what the risk is
- what the rollback plan is
- what evidence exists before and after the change

This project is being built from scratch as a learning and portfolio project. The code is intentionally kept clear and simple so each part can be understood, explained, and improved step by step.

---

## Project Purpose

Many engineering and network environments still rely on emails, spreadsheets, shared folders, Visio drawings, and informal knowledge to track technical changes.

This application aims to provide a structured system for engineering change control, especially for environments such as:

- manufacturing networks
- OT networks
- industrial automation systems
- enterprise network infrastructure
- lab and test environments
- cybersecurity and compliance-focused engineering teams

The project is not intended to be a full monitoring system, SIEM, or enterprise network management platform.  
The first target is a focused Engineering Change Request workflow.

---

## Current Status

The project has moved beyond the first skeleton stage and is now a working governance MVP for Engineering Change Requests.

Completed in the current version:

- Flask application structure with database models, forms, routes, and templates
- user registration and login
- role-based access control for:
  - `user`
  - `manager`
  - `admin`
  - `super_user`
- authenticated user dashboard
- Engineering Change Request creation and editing
- ECR priority tracking: low, medium, high, and critical
- evidence and attachment uploads linked to ECR records
- ECR detail page with status, priority, attachments, discussion, and history
- reviewer workflow for admin and super user accounts
- controlled ECR status lifecycle:
  - draft
  - submitted
  - under review
  - approved
  - rejected
  - implemented
  - verification pending
  - closed
- comments and audit log records for ECR traceability
- super user role management page
- manager reporting access with a read-only reports page
- graphical reporting summary showing:
  - total ECRs
  - open ECRs
  - closed ECRs
  - uploaded evidence files
  - average time to close ECRs
  - ECRs grouped by status
  - ECRs grouped by priority
  - recent ECR activity

This version focuses on controlled change governance, evidence handling, workflow visibility, and simple management reporting.

Current structure:

```text
Engineering-Change-Request-Platform1.0.0/
│
├── app/
│   ├── __init__.py
│   ├── routes.py
│   ├── forms.py
│   ├── models.py
│   ├── static/
│   │   └── css/
│   │       └── main.css
│   └── templates/
│       ├── base.html
│       ├── dashboard.html
│       ├── ecr_detail.html
│       ├── review_queue.html
│       ├── reports.html
│       └── manage_users.html
│
├── migrations/
├── upload/
├── config.py
├── requirements.txt
├── run.py
├── .gitignore
└── README.md