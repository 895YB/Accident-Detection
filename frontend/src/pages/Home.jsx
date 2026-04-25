import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, ShieldCheck } from 'lucide-react';

export default function Home() {
  return (
    <div className="relative w-full h-[calc(100vh-80px)] flex items-center overflow-hidden">
      {/* Background Image with Overlay */}
      <div className="absolute inset-0 z-0">
        <img 
          src="/hero-bg.png" 
          alt="Smart Car AI Visualization" 
          className="w-full h-full object-cover object-center"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-slate-900/90 via-slate-900/60 to-transparent z-10" />
      </div>

      {/* Hero Content */}
      <div className="relative z-20 max-w-7xl mx-auto px-6 sm:px-12 w-full flex flex-col justify-center h-full">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-500/20 border border-blue-500/30 text-blue-300 mb-6 backdrop-blur-md">
            <ShieldCheck className="w-4 h-4" />
            <span className="text-xs font-bold uppercase tracking-widest">Real-time Traffic Monitoring</span>
          </div>
          
          <h1 className="text-5xl sm:text-6xl md:text-7xl font-black text-white leading-tight mb-6 tracking-tight">
            ACCIDENT DETECTION <br />
            <span className="text-blue-500 xl:text-8xl">AND ALERT SYSTEM</span> <br />
            USING YOLO MODEL
          </h1>
          
          <p className="text-xl sm:text-2xl text-slate-300 font-light mb-10 max-w-2xl border-l-4 border-blue-500 pl-6">
            Smart Detection, Swift Action &ndash; Saving Lives with Every Frame.
          </p>

          <div className="flex flex-wrap items-center gap-4">
            <Link 
              to="/login"
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-8 py-4 rounded-xl font-bold uppercase tracking-wider transition-all shadow-lg shadow-blue-600/30 transform hover:-translate-y-1 active:scale-95 group"
            >
              Access Dashboard
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </Link>
            
            <Link 
              to="/about"
              className="inline-flex items-center gap-2 bg-white/10 hover:bg-white/20 text-white backdrop-blur-md border border-white/20 px-8 py-4 rounded-xl font-bold uppercase tracking-wider transition-all transform hover:-translate-y-1 active:scale-95"
            >
              Learn More
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
