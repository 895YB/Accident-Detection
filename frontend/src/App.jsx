import React, { useState, useEffect, useRef } from 'react';
import { 
  ShieldAlert, ShieldCheck, Camera, Activity, 
  AlertTriangle, Clock, MapPin, Play, 
  Radio, Settings, Video, Info, LogOut,
  User, Lock, Trash2, Filter, Download,
  CheckCircle2
} from 'lucide-react';
import './index.css';

const API_BASE = "http://localhost:8000";

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loginForm, setLoginForm] = useState({ email: 'admin@guardian.ai', password: '' });
  const [loginError, setLoginError] = useState('');
  
  const [statusData, setStatusData] = useState({
    status: "Safe",
    camera: "Loading...",
    mode: "LIVE",
    coords: "0.0, 0.0"
  });
  const [cameras, setCameras] = useState({});
  const [incidents, setIncidents] = useState([]);
  const [filter, setFilter] = useState('all'); // 'all' or 'alerts'
  const [activeCamId, setActiveCamId] = useState("CAM_002");
  const [isConnected, setIsConnected] = useState(true);
  
  const logContainerRef = useRef(null);

  // Auth Handler
  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(loginForm)
      });
      if (res.ok) {
        setIsAuthenticated(true);
        setLoginError('');
      } else {
        const err = await res.json();
        setLoginError(err.message || 'Login failed');
      }
    } catch (err) {
      setLoginError('Server unreachable');
    }
  };

  const handleLogout = async () => {
    try {
      await fetch(`${API_BASE}/logout`, { method: 'POST' });
    } catch (err) {
      console.error("Logout signaling failed", err);
    }
    setIsAuthenticated(false);
  };

  // Polling for status and incidents
  useEffect(() => {
    if (!isAuthenticated) return;

    const fetchData = async () => {
      try {
        // Status
        const statusRes = await fetch(`${API_BASE}/status`);
        const statusJson = await statusRes.json();
        setStatusData(statusJson);
        
        // Incidents
        const incidentsRes = await fetch(`${API_BASE}/incidents`);
        const incidentsJson = await incidentsRes.json();
        setIncidents(incidentsJson.events || []);
        
        setIsConnected(true);
      } catch (err) {
        setIsConnected(false);
      }
    };

    const fetchCameras = async () => {
      try {
        const res = await fetch(`${API_BASE}/cameras`);
        const data = await res.json();
        setCameras(data);
      } catch (err) {}
    };

    fetchCameras();
    fetchData();
    const interval = setInterval(fetchData, 1000);
    return () => clearInterval(interval);
  }, [isAuthenticated]);

  const switchCamera = async (id) => {
    try {
      await fetch(`${API_BASE}/switch/${id}`, { method: 'POST' });
      setActiveCamId(id);
    } catch (err) {
      console.error("Switch failed", err);
    }
  };

  const clearHistory = async () => {
    try {
      await fetch(`${API_BASE}/clear_incidents`, { method: 'POST' });
      setIncidents([]);
    } catch (err) {
      console.error("Clear failed", err);
    }
  };

  const isAlarm = statusData.status === "Accident Detected";
  const filteredIncidents = filter === 'alerts' 
    ? incidents.filter(i => i.status === "Accident Detected")
    : incidents;

  if (!isAuthenticated) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-dark-900 px-4">
        <div className="glass-card w-full max-w-md p-8 sm:p-10 border-emerald-500/10">
          <div className="flex flex-col items-center mb-10">
            <div className="p-4 bg-emerald-500/10 rounded-2xl mb-4 text-emerald-500">
              <ShieldCheck className="w-12 h-12" />
            </div>
            <h1 className="text-3xl font-black text-white tracking-tight">Guardian<span className="text-emerald-500">AI</span></h1>
            <p className="text-slate-400 text-sm font-semibold tracking-wider uppercase mt-2">Security Console Access</p>
          </div>

          <form onSubmit={handleLogin} className="space-y-6">
            <div>
              <label className="block text-[10px] font-black uppercase text-slate-500 tracking-widest mb-2 pl-1">Authorized Email</label>
              <div className="relative">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input 
                  type="email" 
                  value={loginForm.email}
                  onChange={(e) => setLoginForm({...loginForm, email: e.target.value})}
                  className="w-full bg-dark-800 border border-slate-800 rounded-xl py-4 pl-12 pr-4 text-sm text-white focus:outline-none focus:border-emerald-500 transition-all"
                  placeholder="admin@guardian.ai"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-[10px] font-black uppercase text-slate-500 tracking-widest mb-2 pl-1">Access Key</label>
              <div className="relative">
                <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input 
                  type="password" 
                  value={loginForm.password}
                  onChange={(e) => setLoginForm({...loginForm, password: e.target.value})}
                  className="w-full bg-dark-800 border border-slate-800 rounded-xl py-4 pl-12 pr-4 text-sm text-white focus:outline-none focus:border-emerald-500 transition-all"
                  placeholder="••••••••"
                  required
                />
              </div>
            </div>

            {loginError && <p className="text-red-500 text-xs font-bold text-center animate-shake">{loginError}</p>}

            <button 
              type="submit"
              className="w-full bg-emerald-500 hover:bg-emerald-600 text-white font-black py-4 rounded-xl shadow-lg shadow-emerald-500/20 transition-all transform hover:-translate-y-0.5 active:scale-95"
            >
              INITIALIZE SESSION
            </button>
            <p className="text-[10px] text-center text-slate-600 font-bold uppercase tracking-tighter">
              Default credentials: admin@guardian.ai | admin123
            </p>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen max-h-screen">
      {/* Premium Header */}
      <header className="glass-header h-16 px-8 flex items-center justify-between z-20 sticky top-0">
        <div className="flex items-center gap-4">
          <div className={`p-2 rounded-lg ${isAlarm ? 'bg-red-500/20 text-red-500' : 'bg-emerald-500/20 text-emerald-500'}`}>
            <Activity className={`w-6 h-6 ${isAlarm ? 'animate-pulse' : ''}`} />
          </div>
          <div>
            <h1 className="text-xl font-black tracking-tight text-white m-0">Guardian<span className="text-emerald-500">AI</span></h1>
          </div>
          <div className="ml-6 px-3 py-1 bg-dark-800 border border-slate-800 rounded-full flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]' : 'bg-red-500'}`} />
            <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">{isConnected ? 'System Live' : 'Offline'}</span>
          </div>
        </div>

        <div className="flex items-center gap-6">
          <div className="text-right hidden sm:block">
            <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest leading-none">Security Officer</p>
            <p className="text-sm font-bold text-slate-200">Varshith M.</p>
          </div>
          <button 
            onClick={handleLogout}
            className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors bg-slate-800/40 p-2 rounded-lg hover:bg-slate-800"
          >
            <LogOut className="w-5 h-5" />
            <span className="text-xs font-bold uppercase tracking-tighter pr-1 hidden md:block">Logout</span>
          </button>
        </div>
      </header>

      {/* Main Content Areas */}
      <div className="flex flex-1 flex-col lg:flex-row overflow-hidden p-6 gap-6">
        
        {/* LEFT: Video Console */}
        <section className="flex-[2] flex flex-col min-h-0">
          <div className="flex justify-between items-end mb-4">
            <div>
              <div className="flex items-center gap-2 text-emerald-500 mb-1">
                <Play className="w-3 h-3 fill-current" />
                <span className="text-[10px] font-black uppercase tracking-widest">Active Surveillance Feed</span>
              </div>
              <h2 className="text-2xl font-black text-white capitalize">{statusData.camera}</h2>
            </div>
            <div className="flex gap-2">
               {Object.keys(cameras).map(id => (
                 <button 
                  key={id}
                  onClick={() => switchCamera(id)}
                  className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase transition-all border ${
                    activeCamId === id 
                    ? 'bg-emerald-500 border-emerald-400 text-white shadow-lg shadow-emerald-500/10' 
                    : 'bg-dark-800 border-slate-800 text-slate-500 hover:border-slate-700 hover:text-slate-300'
                  }`}
                 >
                   {id}
                 </button>
               ))}
            </div>
          </div>

          <div className={`relative flex-1 rounded-3xl overflow-hidden glass-card border-none bg-black group aspect-video ${isAlarm ? 'video-glow-alert' : ''}`}>
            <img 
              src={`${API_BASE}/video_feed?t=${Date.now()}`} 
              className="w-full h-full object-contain"
              alt="Feed"
            />
            
            {/* Visual HUD */}
            <div className={`absolute top-6 left-6 px-5 py-2.5 rounded-2xl flex items-center gap-3 backdrop-blur-md border ${
              isAlarm ? 'bg-red-500/20 border-red-500/50 text-red-500' : 'bg-black/60 border-emerald-500/30 text-emerald-500'
            }`}>
              <div className={`status-indicator ${isAlarm ? 'status-alert' : 'status-safe'}`} />
              <span className="text-sm font-black tracking-[0.2em] uppercase">{statusData.status}</span>
            </div>

            <div className="absolute bottom-6 right-6 px-4 py-2 bg-black/60 backdrop-blur-md border border-white/5 rounded-xl">
               <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest drop-shadow-lg">
                 YOLOv8 + DeepSORT Analytics Mode
               </span>
            </div>
          </div>
        </section>

        {/* RIGHT: Incident Intelligence Log */}
        <section className="flex-1 flex flex-col min-h-0 bg-dark-800/40 rounded-3xl border border-white/5">
          <div className="p-6 border-b border-white/5 flex items-center justify-between bg-dark-800/60 rounded-t-3xl">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-emerald-500/10 rounded-lg text-emerald-500">
                <Clock className="w-5 h-5" />
              </div>
              <h3 className="font-black text-white uppercase tracking-wider text-sm">Security logs</h3>
            </div>
            <div className="flex items-center gap-2">
               <button 
                onClick={() => setFilter(filter === 'all' ? 'alerts' : 'all')}
                className={`p-2 rounded-lg border transition-all ${filter === 'alerts' ? 'bg-red-500/10 border-red-500/30 text-red-500' : 'bg-slate-800 border-slate-700 text-slate-400'}`}
                title="Filter Alerts"
               >
                 <Filter className="w-4 h-4" />
               </button>
               <button 
                onClick={clearHistory}
                className="p-2 bg-slate-800 border border-slate-700 rounded-lg text-slate-400 hover:text-red-400 hover:border-red-500/30 transition-all"
                title="Clear Logs"
               >
                 <Trash2 className="w-4 h-4" />
               </button>
            </div>
          </div>

          <div 
             ref={logContainerRef}
             className="flex-1 overflow-y-auto p-4 space-y-3 custom-scrollbar"
          >
            {filteredIncidents.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full text-slate-600 opacity-50">
                <Info className="w-12 h-12 mb-3" />
                <p className="text-xs font-bold uppercase tracking-widest">No recordings found</p>
              </div>
            ) : (
              filteredIncidents.map((incident, idx) => (
                <div 
                  key={idx}
                  className={`p-4 rounded-2xl border transition-all hover:translate-x-1 ${
                    incident.status === "Accident Detected" 
                      ? 'bg-red-500/5 border-red-500/20 shadow-[0_0_20px_rgba(239,68,68,0.05)]' 
                      : 'bg-slate-900/40 border-slate-800/60'
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className={`text-[10px] font-black uppercase tracking-[0.15em] px-2 py-0.5 rounded-md ${
                      incident.status === "Accident Detected" ? 'bg-red-500/20 text-red-400' : 'bg-emerald-500/20 text-emerald-400'
                    }`}>
                      {incident.status}
                    </span>
                    <span className="text-[10px] font-bold text-slate-500">{incident.timestamp.split(' ')[1]}</span>
                  </div>
                  <h4 className="text-xs font-bold text-slate-200 mb-1 leading-tight">{incident.camera}</h4>
                  <div className="flex items-center gap-3 mt-3 pt-3 border-t border-white/5">
                    <div className="flex items-center gap-1.5">
                      <Camera className="w-3 h-3 text-slate-500" />
                      <span className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter truncate max-w-[80px]">
                        {incident.source_label}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Settings className="w-3 h-3 text-slate-500" />
                      <span className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter">
                        IDs: {incident.pair}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="p-4 bg-dark-800/60 border-t border-white/5 rounded-b-3xl">
            <button className="w-full flex items-center justify-center gap-2 py-3 bg-slate-800/50 hover:bg-emerald-500 hover:text-white border border-slate-700/50 rounded-xl text-slate-400 transition-all group">
              <Download className="w-4 h-4 group-hover:scale-110 transition-transform" />
              <span className="text-xs font-black uppercase tracking-widest">Generate Analysis Report</span>
            </button>
          </div>
        </section>
      </div>

      <footer className="h-10 px-8 flex items-center justify-between border-t border-white/5 bg-dark-900/80">
        <p className="text-[10px] font-black text-slate-600 uppercase tracking-widest">© 2026 Guardian Traffic Intelligence</p>
        <div className="flex gap-4">
          <span className="text-[10px] font-bold text-emerald-500/40 uppercase">Encrypted Connection Valid</span>
          <span className="text-[10px] font-bold text-slate-600 uppercase">System Build v4.2.0-Thinking</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
