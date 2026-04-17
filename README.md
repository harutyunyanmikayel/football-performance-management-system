Follow the steps below to set up the database and run the application.

Requirements:
- Python 3.x
- PostgreSQL
- psql command-line tool

Setup instructions:  

Step 1. createdb fpms	(creates database)  
Step 2. psql fpms < DDL.sql	(Initializes the database schema)  
Step 3. psql fpms < DML.sql	(Inserts initial data)  
Step 4. psql fpms < DQL.sql	(Runs queries)  
Step 5. python app.py	(Start the application)  
