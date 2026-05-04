import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { Car, LogOut, User } from 'lucide-react';

export default function Navbar({ isAuthenticated, handleLogout }) {
  const navigate = useNavigate();

  const onLogoutClick = () => {
    handleLogout();
    navigate('/login', { state: { loggedOut: true } });
  };

  return (
    <header className="glass-header h-16 sm:h-20 px-4 sm:px-8 flex items-center justify-between z-50 sticky top-0">
      <div className="flex items-center gap-3">
        <div className="p-2 bg-blue-600 rounded-lg text-white shadow-lg shadow-blue-500/30">
          <Car className="w-6 h-6" />
        </div>
        <div className="hidden sm:block">
          <h1 className="text-xl font-bold tracking-tight text-slate-900 m-0 leading-none">
             Accident Detection
          </h1>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-widest">
               and Alert System using YOLO
            </span>
            <span className="flex items-center gap-1 bg-slate-100 px-1.5 py-0.5 rounded-full border border-slate-200">
               <span className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse"></span>
               <span className="text-[8px] font-bold text-slate-500 uppercase tracking-wider">System Live</span>
            </span>
          </div>
        </div>
      </div>

      <nav className="flex items-center gap-2 sm:gap-6">
        <NavLink 
          to="/" 
          end
          className={({ isActive }) => 
            `px-4 py-2 text-sm font-bold uppercase tracking-wider rounded-lg transition-all ${
              isActive 
                ? 'text-blue-600 bg-blue-50' 
                : 'text-slate-600 hover:text-blue-600 hover:bg-slate-100'
            }`
          }
        >
          Home
        </NavLink>
        
        <NavLink 
          to="/about" 
          className={({ isActive }) => 
            `px-4 py-2 text-sm font-bold uppercase tracking-wider rounded-lg transition-all ${
              isActive 
                ? 'text-blue-600 bg-blue-50' 
                : 'text-slate-600 hover:text-blue-600 hover:bg-slate-100'
            }`
          }
        >
          About
        </NavLink>

        {!isAuthenticated ? (
          <NavLink 
            to="/login" 
            className={({ isActive }) => 
              `px-6 py-2.5 text-sm font-bold uppercase tracking-wider rounded-xl transition-all shadow-md active:scale-95 ${
                isActive 
                  ? 'bg-blue-700 text-white shadow-blue-600/30' 
                  : 'bg-blue-600 hover:bg-blue-700 text-white shadow-blue-500/20'
              }`
            }
          >
            Login
          </NavLink>
        ) : (
          <div className="flex items-center gap-4 border-l border-slate-200 pl-4 ml-2">
            <div className="hidden md:flex flex-col items-end">
              <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Security Officer</span>
              <span className="text-sm font-bold text-slate-800 flex items-center gap-1">
                <User className="w-3 h-3 text-blue-500" /> K.karthik reddy
              </span>
            </div>
            
            <button 
              onClick={onLogoutClick}
              className="flex items-center gap-2 px-4 py-2 bg-slate-100 hover:bg-red-50 text-slate-600 hover:text-red-600 rounded-xl font-bold uppercase tracking-wider transition-colors text-sm shadow-sm border border-slate-200/50 hover:border-red-200"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        )}
      </nav>
    </header>
  );
}
