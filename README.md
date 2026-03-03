# Assessment Recommendation Engine

## Overview
This project implements a content-based recommendation engine that suggests relevant SHL assessments based on job role descriptions or skill inputs.

The system uses:
- TF-IDF vectorization
- Cosine similarity
- Flask REST API
- Simple web-based UI

---

## Architecture

User Input → TF-IDF Vectorization → Cosine Similarity → Top N Assessments → JSON Response

---

## Features
- Content-based recommendation system
- REST API endpoint (`/recommend`)
- Web UI for easy interaction
- Modular and extensible design

---

## Tech Stack
- Python
- Pandas
- Scikit-learn
- Flask

---

## How to Run

1. Clone repository
2. Create virtual environment: