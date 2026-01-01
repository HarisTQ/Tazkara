# 🚀 AWS EC2 Cloud Deployment Guide

This document outlines the architecture and deployment process for the tazkara-platform backend, now running securely on AWS EC2.

## 1. Architecture Overview

The application stack is deployed via Docker Compose on a single AWS EC2 instance.

* **Gateway:** **Nginx** acts as the reverse proxy, handling Port 80 redirection and **Port 443 (HTTPS)** termination using Let's Encrypt certificates.
* **Services:** The `backend` application, `postgres` database, and `redis` cache run internally within the Docker network.
* **Authentication:** Supabase is integrated for external data management and used by the backend.

## 2. CI/CD Flow

Deployment is fully automated through **GitHub Actions**.

* **Trigger:** Merging code into the **main** branch triggers the workflow.
* **Process:** The GitHub Action SSHes into the EC2 instance, runs `git pull`, and executes the deployment command using `docker compose -f docker-compose.cloud.yml up -d --remove-orphans`.

## 3. Required Environment Variables and Secrets

### A. Secrets Stored on EC2 Host (`.env.cloud`)

These sensitive keys are required by the application and must **never** be committed to Git:

* `POSTGRES_USER` / `POSTGRES_PASSWORD`: Database credentials.
* `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` / `SUPABASE_ANON_KEY`: Supabase connection details.
* `JWT_SECRET_KEY`: Application signing key.
* *(Plus any other application-specific API keys.)*

### B. Secrets Stored in GitHub

The GitHub Action relies on these repository secrets for SSH connection and deployment:

* `EC2_HOST` (The Public IP Address of the instance)
* `EC2_USER` (e.g., `ubuntu`)
* `EC2_SSH_KEY` (The private key content corresponding to the EC2 instance)

## 4. Manual Redeployment (Troubleshooting)

If the automated deployment fails or if you need to manually troubleshoot, SSH into the EC2 instance (`/opt/app`) and run:

```bash
docker compose -f docker-compose.cloud.yml up -d --build --remove-orphans
