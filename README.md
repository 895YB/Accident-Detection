# 🚦 Real-Time Accident Detection & Traffic Monitoring

This project is a full-stack, enterprise-grade application designed to monitor live traffic feeds and detect accidents in real-time using YOLOv8 computer vision combined with DeepSORT object tracking. When an anomaly is detected, the system triggers active visual alerts on the dashboard and sends immediate email notifications with detailed incident evidence.

## ✨ Key Features
- **YOLOv8 + DeepSORT Pipeline**: Highly accurate vehicle detection, classification, and persistent multi-object tracking.
- **Motion & Collision Heuristics**: Advanced logic to validate true positive accidents based on sudden stops and bounding box overlaps.
- **Premium Multi-Page Dashboard**: Built with React Router, featuring a Home Hero section, About page, Authentication portal, and the main Security Dashboard.
- **Real-Time Security Feed**: 16:9 video container analyzing footage with dynamic status overlays (SAFE vs ACCIDENT DETECTED).
- **Multi-Camera Support**: Switch seamlessly between different live operational zones (e.g., Highway 101, Shinjuku Crossing) directly from the UI.
- **Incident Intelligence Log**: A scrollable history log tracking time-stamped incident triggers and camera context dynamically synced with the backend.
- **Automated SMTP Alerts**: Email handlers safely integrated securely via `.env` files to ping stakeholders upon incident validation.

## 🛠️ Tech Stack

- **Backend**: Python, FastAPI, OpenCV, YOLOv8 (Ultralytics), DeepSORT, Streamlink
- **Frontend**: React, Vite, React Router DOM, TailwindCSS (for styling), Lucide-React (icons)
- **AI/ML**: YOLOv8 (Vehicle detection & classification)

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
   pip install fastapi uvicorn ultralytics opencv-python streamlink python-dotenv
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

The system uses a `.env` file for secure credential management. Create a file named `.env` in the project root with the following variables:

```env
SMTP_USER=mannem.varshith1205@gmail.com
SMTP_PASS=lozq sjyu ibwh pzta
```

The backend is configured to automatically load these values on startup using `python-dotenv`. If no credentials are found, the system will fall back to **MOCK mode** to prevent crashes.

## 📁 Project Structure

### Backend Engine
- `backend/server.py`: Main FastAPI entry point handling the MJPEG streaming and API routes.
- `backend/accident_logic.py`: Core heuristic engine for detecting stationary vehicles and checking temporal collision thresholds.
- `backend/email_sender.py`: SMTP integration for processing and sending incident reports.
- `yolov8n.pt`: Pre-trained YOLOv8 model weights automatically loaded by Ultralytics.

### Frontend Application
- `frontend/src/App.jsx`: Main routing file governing access to all application views.
- `frontend/src/pages/Dashboard.jsx`: Primary security view with active camera selection, live video feed HUD, and the Incident Intelligence log.
- `frontend/src/pages/Home.jsx`: Cinematic Hero section with access gateways.
- `frontend/src/pages/Login.jsx`: Secure gateway interface to guard access to the `Dashboard`.
- `frontend/src/components/Navbar.jsx`: Dynamic navigation relying on connection and authentication state.

---

## 🛡️ Operational Status Indicators
- **SAFE**: Monitoring traffic normally. Video borders represent a regular state (dark/green).
- **ACCIDENT DETECTED**: Active anomaly detected; alerts triggered. UI pulses in red alert colors to immediately draw Operator attention.
