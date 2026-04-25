import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Play, Clock, Info, Camera, LogOut, Download, AlertTriangle, CheckCircle2,
  Video
} from 'lucide-react';

const API_BASE = "http://localhost:8000";

export default function Dashboard({ isAuthenticated, setIsAuthenticated }) {
  const navigate = useNavigate();
  
  const [statusData, setStatusData] = useState({
    status: "Safe",
    camera: "Loading...",
  });
  
  // Dummy fallback cameras if backend doesn't provide them
  const [cameras, setCameras] = useState({
    "CAM_001": "Highway 101 South",
    "CAM_002": "Shinjuku Crossing",
    "CAM_003": "Downtown Intersection",
    "CAM_004": "Industrial Park Zone"
  });
  
  const [incidents, setIncidents] = useState([]);
  const [activeCamId, setActiveCamId] = useState("CAM_001");
  const [isConnected, setIsConnected] = useState(true);
  
  const logContainerRef = useRef(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    const fetchData = async () => {
      try {
        const statusRes = await fetch(`${API_BASE}/status`);
        const statusJson = await statusRes.json();
        setStatusData(statusJson);
        
        const incidentsRes = await fetch(`${API_BASE}/incidents`);
        const incidentsJson = await incidentsRes.json();
        setIncidents(incidentsJson.events || []);
        
        setIsConnected(true);
      } catch (err) {
        setIsConnected(false);
        // Fallback demo data
        if(incidents.length === 0) {
            setIncidents([
              { status: "Accident Detected", timestamp: "12:45:30", camera: "Shinjuku Crossing", source_label: "CAM_001" },
              { status: "Safe", timestamp: "12:44:10", camera: "Shinjuku Crossing", source_label: "CAM_001" },
              { status: "Safe", timestamp: "12:40:05", camera: "Highway 101 South", source_label: "CAM_002" }
            ]);
        }
      }
    };

    const fetchCameras = async () => {
      try {
        const res = await fetch(`${API_BASE}/cameras`);
        if (res.ok) {
          const data = await res.json();
          if (Object.keys(data).length > 0) {
            setCameras(data);
          }
        }
      } catch (err) {}
    };

    fetchCameras();
    fetchData();
    const interval = setInterval(fetchData, 1000);
    return () => clearInterval(interval);
  }, [isAuthenticated, navigate, incidents.length]);

  const switchCamera = async (id) => {
    setActiveCamId(id);
    try {
      await fetch(`${API_BASE}/switch/${id}`, { method: 'POST' });
    } catch (err) {
      console.log("Switching camera to", id);
    }
  };

  const isAlarm = statusData.status === "Accident Detected";

  // Predefined list if the backend returns nothing or specific test list is requested
  const cameraList = ["CAM_001", "CAM_002", "CAM_003", "CAM_004"];

  const getCameraName = (id) => {
    const cam = cameras[id];
    if (!cam) return id;
    return typeof cam === 'object' ? (cam.name || id) : cam;
  };

  return (
    <div className="flex flex-1 flex-col lg:flex-row overflow-hidden p-4 sm:p-6 gap-6 min-h-[calc(100vh-80px)] bg-slate-50">
      
      {/* LEFT: Video Section */}
      <section className="flex-[2] flex flex-col min-h-0 bg-white p-4 sm:p-6 rounded-3xl shadow-sm border border-slate-200">
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-end gap-4 mb-6">
          <div className="shrink-0">
            <div className="flex items-center gap-2 text-blue-600 mb-2">
              <Play className="w-4 h-4 fill-current" />
              <span className="text-xs font-bold uppercase tracking-widest text-slate-500">Live Processed Video Feed</span>
            </div>
            <h2 className="text-3xl font-black text-slate-900 capitalize mb-1">
              {getCameraName(activeCamId)} - LIVE
            </h2>
            <p className="text-sm font-semibold text-slate-500 flex items-center gap-2">
               <Video className="w-4 h-4" /> Source: Live CCTV
            </p>
          </div>
          
          <div className="flex flex-col items-start lg:items-end gap-2 w-full lg:w-auto overflow-hidden">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-widest hidden lg:block">Select Camera</span>
            <div className="flex flex-nowrap overflow-x-auto gap-[10px] w-full pb-2 whitespace-nowrap custom-scrollbar">
               {cameraList.map(id => (
                 <button 
                  key={id}
                  title={`Switch to ${getCameraName(id)}`}
                  onClick={() => switchCamera(id)}
                  className={`flex items-center gap-1.5 px-4 py-2 rounded-full text-[11px] sm:text-xs font-bold uppercase transition-all border shrink-0 ${
                    activeCamId === id 
                    ? 'bg-blue-600 border-blue-500 text-white shadow-md shadow-blue-500/20' 
                    : 'bg-white border-slate-200 text-slate-500 hover:border-blue-200 hover:text-blue-600 hover:bg-slate-50 hover:shadow-sm'
                  }`}
                 >
                   <Camera className="w-3.5 h-3.5" />
                   {getCameraName(id)}
                 </button>
               ))}
            </div>
          </div>
        </div>

        <div className={`relative flex-1 rounded-2xl overflow-hidden bg-slate-900 aspect-video flex border-4 transition-all duration-300 ${isAlarm ? 'border-red-500 shadow-[0_0_30px_rgba(239,68,68,0.3)]' : 'border-slate-800'}`}>
          <img 
            src={`${API_BASE}/video_feed?t=${Date.now()}`} 
            className="w-full h-full object-contain bg-black"
            alt="YOLO Output Feed"
            onError={(e) => {
              // Dummy fallback text if video feed fails
              e.target.src = `https://via.placeholder.com/1280x720/0f172a/3b82f6.png?text=CAMERA+FEED+OFFLINE+-+${activeCamId}`;
            }}
          />
          
          {/* Overlay Status */}
          <div className={`absolute top-4 left-4 sm:top-6 sm:left-6 px-4 py-2 sm:px-6 sm:py-3 rounded-xl flex items-center gap-3 backdrop-blur-md shadow-xl transition-all ${
            isAlarm ? 'bg-red-500/90 text-white animate-pulse border border-red-400' : 'bg-green-500/90 text-white border border-green-400'
          }`}>
            {isAlarm ? <AlertTriangle className="w-5 h-5 sm:w-6 sm:h-6" /> : <CheckCircle2 className="w-5 h-5 sm:w-6 sm:h-6" />}
            <span className="text-sm sm:text-base font-black tracking-widest uppercase">
              STATUS: {isAlarm ? "ACCIDENT DETECTED" : "SAFE"}
            </span>
          </div>

          <div className="absolute bottom-4 right-4 sm:bottom-6 sm:right-6 px-4 py-2 bg-black/70 backdrop-blur-md border border-white/20 rounded-xl shadow-lg">
             <span className="text-[10px] font-bold text-blue-400 uppercase tracking-widest flex items-center gap-2">
               <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></span>
               YOLO + DeepSORT Analysis
             </span>
          </div>
          
          {/* Mock tracking box overlay for visual representation if no real feed */}
          {!isConnected && (
            <div className="absolute top-1/2 left-1/3 transform -translate-x-1/2 -translate-y-1/2 border-2 border-green-500 w-32 h-24 hidden sm:block">
               <div className="bg-green-500 text-white text-[8px] font-bold px-1 absolute -top-4 left-0">CAR 0.89</div>
            </div>
          )}
        </div>
      </section>

      {/* RIGHT: Incident Log Section */}
      <section className="flex-1 flex flex-col min-h-0 bg-white rounded-3xl shadow-sm border border-slate-200">
        <div className="p-6 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-50 rounded-lg text-blue-600">
              <Clock className="w-5 h-5" />
            </div>
            <h3 className="font-black text-slate-900 uppercase tracking-wider text-sm">Incident Log</h3>
          </div>
          <div className="flex items-center gap-2">
             <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500 animate-pulse' : 'bg-slate-300'}`}></span>
             <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">{isConnected ? 'Live Sync' : 'Offline'}</span>
          </div>
        </div>

        <div 
           ref={logContainerRef}
           className="flex-1 overflow-y-auto p-4 space-y-3 custom-scrollbar bg-slate-50/50"
        >
          {incidents.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-slate-400">
              <Info className="w-10 h-10 mb-3 text-slate-300" />
              <p className="text-xs font-bold uppercase tracking-widest">No recordings found</p>
            </div>
          ) : (
            incidents.map((incident, idx) => (
              <div 
                key={idx}
                className={`p-4 rounded-2xl border bg-white shadow-sm flex flex-col transition-all hover:translate-x-1 duration-200 ${
                  incident.status === "Accident Detected" 
                    ? 'border-red-200 border-l-4 border-l-red-500 hover:shadow-red-500/10' 
                    : 'border-slate-200 border-l-4 border-l-slate-400 hover:shadow-slate-500/10'
                }`}
              >
                <div className="flex justify-between items-center mb-2">
                  <span className={`text-[10px] font-black uppercase tracking-wider px-2.5 py-1 rounded-md ${
                    incident.status === "Accident Detected" ? 'bg-red-50 text-red-600' : 'bg-slate-100 text-slate-600'
                  }`}>
                    {incident.status === "Accident Detected" ? "Incident Detected" : "Safe"}
                  </span>
                  <span className="text-xs font-bold text-slate-500 flex items-center gap-1 bg-slate-50 px-2 py-0.5 rounded border border-slate-100">
                    <Clock className="w-3 h-3 text-slate-400" /> {incident?.timestamp?.split?.(' ')?.[1] || incident?.timestamp || 'Unknown Time'}
                  </span>
                </div>
                <div className="flex items-center gap-2 mt-2 pt-2 border-t border-slate-50">
                  <Camera className="w-3.5 h-3.5 text-slate-400" />
                  <h4 className="text-xs font-bold text-slate-600 uppercase tracking-wider">
                    {incident.source_label || incident.camera || activeCamId}
                  </h4>
                </div>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
