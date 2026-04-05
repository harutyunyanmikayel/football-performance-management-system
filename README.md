{\rtf1\ansi\ansicpg1252\cocoartf2822
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 Follow the steps below to set up the database and run the application.\
\
\pard\pardeftab720\partightenfactor0
\cf0 Requirements:\
- Python 3.x\
- PostgreSQL\
- psql command-line tool\
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0
\cf0 \
\pard\pardeftab720\partightenfactor0
\cf0 Setup instructions:\
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0
\cf0 \
Step 1. createdb fpms	(creates database)\
Step 2. psql fpms < DDL.sql	(Initializes the database schema)\
Step 3. psql fpms < DML.sql	(Inserts initial data)\
Step 4. psql fpms < DQL.sql	(Runs queries)\
Step 5. python app.py	(Start the application)}