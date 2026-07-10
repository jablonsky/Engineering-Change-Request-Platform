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

The project is currently at the first skeleton stage.

Completed:

- basic Flask project structure created
- virtual environment configured
- required Python packages installed
- Git repository initialised
- first project commit created
- project pushed to GitHub

Current structure:

```text
Engineering-Change-Request-1.0.0/
│
├── app/
│   ├── __init__.py
│   ├── routes.py
│   ├── forms.py
│   ├── models.py
│   └── static/
│       └── css/
│           └── main.css
│
├── config.py
├── requirements.txt
├── run.py
├── .gitignore
└── README.md