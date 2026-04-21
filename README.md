# 🚦 Real-Time Accident Detection & Traffic Monitoring

This project is a full-stack application designed to monitor live traffic feeds (via YouTube) and detect accidents in real-time using YOLOv8 computer vision. When an anomaly is detected, the system triggers active visual alerts on the dashboard and sends email notifications with a captured snapshot of the incident.

## 🛠️ Tech Stack

- **Backend**: Python, FastAPI, OpenCV, YOLOv8 (Ultralytics), Streamlink
- **Frontend**: React, Vite, TailwindCSS (for styling), Lucide-React (icons)
- **AI/ML**: YOLOv8 (Vehicle tracking & Collision heuristics)

---

## 🚀 How to Run

Follow these steps to get the system up and running on your local machine.

### Prerequisites
- **Python 3.10+**
- **Node.js & npm**
- **Virtual Environment** (recommended)

### 1. Setup the Backend

1. Navigate to the project root:
   ```bash
   cd "Accident Detection"
   ```

2. Activate the virtual environment:
   - **Windows**:
     ```powershell
     .\venv\Scripts\activate
     ```
   - **Linux/macOS**:
     ```bash
     source venv/bin/activate
     ```

3. Install requirements (if not already done):
   ```bash
   pip install fastapi uvicorn ultralytics opencv-python streamlink
   ```

4. Start the FastAPI server:
   ```bash
   python backend/server.py
   ```
   *The backend will be available at [http://localhost:8000](http://localhost:8000).*

### 2. Setup the Frontend

1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```
   *The website will be available at [http://localhost:5173](http://localhost:5173).*

---

## 📬 Email Alerts Configuration

The system now uses a `.env` file for secure credential management. Create a file named `.env` in the project root with the following variables:

```env
SMTP_USER=mannem.varshith1205@gmail.com
SMTP_PASS=lozq sjyu ibwh pzta
```

The backend is configured to automatically load these values on startup using `python-dotenv`. If no credentials are found, the system will fall back to **MOCK mode**.

## 📁 Project Structure

- `backend/server.py`: Main FastAPI entry point with MJPEG streaming.
- `backend/accident_logic.py`: Heuristic engine for detecting stationary vehicles and collisions.
- `backend/email_sender.py`: SMTP integration for incident reports.
- `frontend/src/App.jsx`: Main dashboard UI consuming the video feed.
- `yolov8n.pt`: Pre-trained YOLOv8 model weights.

---

## 🛡️ System Status
- **SAFE**: Monitoring traffic normally.
- **ACCIDENT DETECTED**: Active anomaly detected; alerts triggered.
