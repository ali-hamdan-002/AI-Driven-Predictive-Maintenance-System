# Project Kirby

This project uses Django and requires a Python virtual environment for isolation.

## Prerequisites

* Python 3.8+ installed on your system
* Git (to clone and update the repository)

---

## First-Time Setup

These steps should be performed **only once** when you first clone the repository.

1. **Clone the repository**

   ```bash
git clone [https://github.com/ali-hamdan-002/AI-Driven-Predictive-Maintenance-System.git]
   cd Predictive_Maintenance
   ```

2. **Create the virtual environment**

   ```bash
   python -m venv env
   ```

3. **Install dependencies**

   ```bash
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```
4. **Create your `.env` file**

   Copy the `.env.example` template to a new `.env` file:

   ```bash
   cp .env.example .env     # macOS/Linux
   copy .env.example .env   # Windows CMD
   ```
---

## Working on the Project (Every Time)

After the first-time setup, use these steps each time you start working or pull updates from Git.

1. **Update the codebase**

   ```bash
   cd kirby         # if not already in the project root
   git pull origin main
   ```

2. **Activate the environment**

   * **Windows (PowerShell)**

     ```powershell
     .\\env\\Scripts\\Activate.ps1
     ```
   * **Windows (CMD)**

     ```cmd
     .\\env\\Scripts\\activate.bat
     ```
   * **macOS/Linux**

     ```bash
     source env/bin/activate
     ```

3. **Install new dependencies (if updated)**

   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Run database migrations**

   ```bash
   cd src
   py manage.py migrate
   ```

5. **Start the development server**

   ```bash
   py manage.py runserver
   ```

6. **Open in your browser**
   Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/) to see the running site.

---

## Additional Commands

* **Create superuser (admin)**:

  ```bash
  python manage.py createsuperuser
  ```

* **Run tests**:

  ```bash
  python manage.py test
  ```

---

## Project Structure

* **`diagrams/`**: store visual documentation such as:

  * **ERD (Entity Relationship Diagram)**

  * **Use Case diagrams**

  * **Requirements diagrams**


* **`postman/`**: hold your Postman workspace exports and collections:
pip install -r requirements.txt
  * Exported JSON files for collections, environments, and tests
  * A **link** or a **README** describing how to import the workspace into Postman

---

Now you're ready to start developing! Happy coding.
