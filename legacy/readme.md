\# Attention Guard 🧠



Attention Guard is a Windows-based machine learning system that detects

attention drift and doomscrolling behavior in real time using system-level

signals.



Unlike typical productivity tools, this project focuses on behavioral

patterns rather than blocking apps or enforcing timers.



\## What it does

\- Monitors active application usage

\- Tracks keyboard, mouse, and scroll behavior

\- Detects rapid context switching and attention instability

\- Trains a machine learning model on user behavior

\- Intervenes with real-time notifications during doomscrolling



\## Tech Stack

\- Python

\- Windows APIs (pywin32)

\- pandas, scikit-learn

\- Logistic Regression

\- pynput (keyboard \& mouse tracking)



\## How it works

1\. Collects behavioral data locally

2\. Engineers features such as dwell time and switch frequency

3\. Trains a classifier to predict attention state

4\. Runs a live loop that detects and intervenes on attention drift



\## Why this project

This project was built to explore applied machine learning,

feature engineering, and real-time systems — learning by building

rather than using pre-made datasets.



\## Privacy

All data is collected locally.

No cloud storage. No external tracking.



\## Future Work

\- Larger datasets and richer labels

\- Sequence models (LSTM)

\- Mobile integration (phone doomscroll detection)

\- GUI application





